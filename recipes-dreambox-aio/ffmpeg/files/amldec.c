/*
 * Amlogic Meson64 AIO Hardware Video Decoder (amstream + ionvideo V4L2 capture)
 * Supports H.264, HEVC, VP9, MPEG-1/2, MPEG-4 and VC-1 on Dreambox ONE/TWO AIO
 */

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>
#include <linux/videodev2.h>

#include "avcodec.h"
#include "bsf.h"
#include "codec_internal.h"
#include "decode.h"
#include "internal.h"
#include "libavutil/imgutils.h"
#include "libavutil/mem.h"
#include "libavutil/opt.h"

#define _A_M 'S'
#define AMSTREAM_IOC_VFORMAT    _IOW((_A_M), 0x04, int)
#define AMSTREAM_IOC_SYSINFO    _IOW((_A_M), 0x0a, int)
#define AMSTREAM_IOC_TSTAMP     _IOW((_A_M), 0x0e, int)
#define AMSTREAM_IOC_PORT_INIT  _IO((_A_M), 0x11)
#define AMSTREAM_IOC_CLEAR_VBUF _IO((_A_M), 0x80)

enum aml_vformat_e {
    AML_VFORMAT_MPEG12 = 0,
    AML_VFORMAT_MPEG4  = 1,
    AML_VFORMAT_H264   = 2,
    AML_VFORMAT_VC1    = 6,
    AML_VFORMAT_HEVC   = 11,
    AML_VFORMAT_VP9    = 14,
};

enum aml_video_dec_type {
    AML_DEC_UNKNOWN = 0,
    AML_DEC_MPEG4_5 = 3,
    AML_DEC_H264    = 4,
    AML_DEC_MP4     = 6,
    AML_DEC_WVC1    = 11,
};

struct aml_dec_sysinfo {
    unsigned int format;
    unsigned int width;
    unsigned int height;
    unsigned int rate;
    unsigned int extra;
    unsigned int status;
    unsigned int ratio;
    void *param;
    unsigned long long ratio64;
};

#define AML_NUM_BUFS 6

typedef struct AMLBuffer {
    void *start;
    size_t length;
} AMLBuffer;

typedef struct AMLDecContext {
    AVClass *av_class;
    int am_fd;
    int v4l_fd;
    int vformat;
    int width;
    int height;
    int vfm_switched;
    int streaming;
    int draining;
    AMLBuffer bufs[AML_NUM_BUFS];
    unsigned int n_bufs;
    AVBSFContext *bsf;
} AMLDecContext;

static void aml_write_sysfs(const char *path, const char *val)
{
    int fd = open(path, O_WRONLY);
    if (fd >= 0) {
        ssize_t r = write(fd, val, strlen(val));
        (void)r;
        close(fd);
    }
}

static void aml_set_vfm_ionvideo(AMLDecContext *s, int enable)
{
    if (enable && !s->vfm_switched) {
        aml_write_sysfs("/sys/class/vfm/map", "rm default");
        aml_write_sysfs("/sys/class/vfm/map", "add default decoder ionvideo");
        s->vfm_switched = 1;
    } else if (!enable && s->vfm_switched) {
        aml_write_sysfs("/sys/class/vfm/map", "rm default");
        aml_write_sysfs("/sys/class/vfm/map", "add default decoder amvideo");
        s->vfm_switched = 0;
    }
}

static int aml_init_v4l_capture(AVCodecContext *avctx)
{
    AMLDecContext *s = avctx->priv_data;
    struct v4l2_format fmt;
    struct v4l2_requestbuffers req;
    enum v4l2_buf_type type = V4L2_BUF_TYPE_VIDEO_CAPTURE;

    s->v4l_fd = open("/dev/video13", O_RDWR | O_NONBLOCK);
    if (s->v4l_fd < 0) {
        av_log(avctx, AV_LOG_ERROR, "Failed to open /dev/video13 (ionvideo): %s\n", strerror(errno));
        return AVERROR(errno);
    }

    memset(&fmt, 0, sizeof(fmt));
    fmt.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    fmt.fmt.pix.width = s->width > 0 ? s->width : 1920;
    fmt.fmt.pix.height = s->height > 0 ? s->height : 1080;
    fmt.fmt.pix.pixelformat = V4L2_PIX_FMT_NV21;
    fmt.fmt.pix.field = V4L2_FIELD_NONE;
    if (ioctl(s->v4l_fd, VIDIOC_S_FMT, &fmt) < 0) {
        av_log(avctx, AV_LOG_ERROR, "VIDIOC_S_FMT failed: %s\n", strerror(errno));
        return AVERROR(errno);
    }
    s->width = fmt.fmt.pix.width;
    s->height = fmt.fmt.pix.height;

    memset(&req, 0, sizeof(req));
    req.count = AML_NUM_BUFS;
    req.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    req.memory = V4L2_MEMORY_MMAP;
    if (ioctl(s->v4l_fd, VIDIOC_REQBUFS, &req) < 0 || req.count < 2) {
        av_log(avctx, AV_LOG_ERROR, "VIDIOC_REQBUFS failed\n");
        return AVERROR(EIO);
    }
    s->n_bufs = req.count > AML_NUM_BUFS ? AML_NUM_BUFS : req.count;

    for (unsigned int i = 0; i < s->n_bufs; i++) {
        struct v4l2_buffer buf;
        memset(&buf, 0, sizeof(buf));
        buf.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
        buf.memory = V4L2_MEMORY_MMAP;
        buf.index = i;
        if (ioctl(s->v4l_fd, VIDIOC_QUERYBUF, &buf) < 0)
            return AVERROR(errno);
        s->bufs[i].length = buf.length;
        s->bufs[i].start = mmap(NULL, buf.length, PROT_READ | PROT_WRITE, MAP_SHARED, s->v4l_fd, buf.m.offset);
        if (s->bufs[i].start == MAP_FAILED)
            return AVERROR(errno);
        if (ioctl(s->v4l_fd, VIDIOC_QBUF, &buf) < 0)
            return AVERROR(errno);
    }

    if (ioctl(s->v4l_fd, VIDIOC_STREAMON, &type) < 0) {
        av_log(avctx, AV_LOG_ERROR, "VIDIOC_STREAMON failed: %s\n", strerror(errno));
        return AVERROR(errno);
    }
    s->streaming = 1;
    return 0;
}

static av_cold int aml_decode_init(AVCodecContext *avctx)
{
    AMLDecContext *s = avctx->priv_data;
    struct aml_dec_sysinfo sysinfo;
    const char *dev = "/dev/amstream_vbuf";
    const char *bsf_name = NULL;
    int ret;

    s->am_fd = -1;
    s->v4l_fd = -1;
    s->width = avctx->width > 0 ? avctx->width : 1920;
    s->height = avctx->height > 0 ? avctx->height : 1080;

    memset(&sysinfo, 0, sizeof(sysinfo));
    sysinfo.width = s->width;
    sysinfo.height = s->height;
    if (avctx->framerate.num > 0 && avctx->framerate.den > 0)
        sysinfo.rate = (unsigned int)(96000ULL * avctx->framerate.den / avctx->framerate.num);
    else
        sysinfo.rate = 96000 / 25;

    switch (avctx->codec_id) {
    case AV_CODEC_ID_H264:
        s->vformat = AML_VFORMAT_H264;
        sysinfo.format = AML_DEC_H264;
        if (avctx->extradata_size > 0 && avctx->extradata[0] == 1)
            bsf_name = "h264_mp4toannexb";
        break;
    case AV_CODEC_ID_HEVC:
        s->vformat = AML_VFORMAT_HEVC;
        dev = "/dev/amstream_hevc";
        if (avctx->extradata_size > 0 && avctx->extradata[0] == 1)
            bsf_name = "hevc_mp4toannexb";
        break;
    case AV_CODEC_ID_VP9:
        s->vformat = AML_VFORMAT_VP9;
        dev = "/dev/amstream_hevc";
        break;
    case AV_CODEC_ID_MPEG1VIDEO:
    case AV_CODEC_ID_MPEG2VIDEO:
        s->vformat = AML_VFORMAT_MPEG12;
        break;
    case AV_CODEC_ID_MPEG4:
        s->vformat = AML_VFORMAT_MPEG4;
        sysinfo.format = AML_DEC_MPEG4_5;
        break;
    case AV_CODEC_ID_VC1:
    case AV_CODEC_ID_WMV3:
        s->vformat = AML_VFORMAT_VC1;
        sysinfo.format = AML_DEC_WVC1;
        break;
    default:
        return AVERROR(EINVAL);
    }

    if (bsf_name) {
        const AVBitStreamFilter *filter = av_bsf_get_by_name(bsf_name);
        if (!filter)
            return AVERROR_BSF_NOT_FOUND;
        if ((ret = av_bsf_alloc(filter, &s->bsf)) < 0)
            return ret;
        if ((ret = avcodec_parameters_from_context(s->bsf->par_in, avctx)) < 0)
            return ret;
        if ((ret = av_bsf_init(s->bsf)) < 0)
            return ret;
    }

    aml_set_vfm_ionvideo(s, 1);

    s->am_fd = open(dev, O_RDWR);
    if (s->am_fd < 0) {
        av_log(avctx, AV_LOG_ERROR, "Failed to open %s: %s\n", dev, strerror(errno));
        aml_set_vfm_ionvideo(s, 0);
        return AVERROR(errno);
    }

    if (ioctl(s->am_fd, AMSTREAM_IOC_VFORMAT, s->vformat) < 0 ||
        ioctl(s->am_fd, AMSTREAM_IOC_SYSINFO, (unsigned long)&sysinfo) < 0 ||
        ioctl(s->am_fd, AMSTREAM_IOC_PORT_INIT, 0) < 0) {
        av_log(avctx, AV_LOG_ERROR, "AMSTREAM init ioctl failed: %s\n", strerror(errno));
        close(s->am_fd);
        s->am_fd = -1;
        aml_set_vfm_ionvideo(s, 0);
        return AVERROR(EIO);
    }

    if (!s->bsf && avctx->extradata_size > 0) {
        ssize_t w = write(s->am_fd, avctx->extradata, avctx->extradata_size);
        (void)w;
    }

    if ((ret = aml_init_v4l_capture(avctx)) < 0) {
        close(s->am_fd);
        s->am_fd = -1;
        aml_set_vfm_ionvideo(s, 0);
        return ret;
    }

    avctx->pix_fmt = AV_PIX_FMT_NV21;
    return 0;
}

static int aml_write_packet_data(int fd, const uint8_t *data, int size, int64_t pts)
{
    int written = 0;
    if (pts != AV_NOPTS_VALUE) {
        unsigned int pts90 = (unsigned int)(pts & 0xffffffffULL);
        ioctl(fd, AMSTREAM_IOC_TSTAMP, pts90);
    }
    while (written < size) {
        ssize_t n = write(fd, data + written, size - written);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            if (errno == EAGAIN) {
                usleep(2000);
                continue;
            }
            return AVERROR(errno);
        }
        written += (int)n;
    }
    return 0;
}

static int aml_receive_frame(AVCodecContext *avctx, AVFrame *frame)
{
    AMLDecContext *s = avctx->priv_data;
    AVPacket *pkt = avctx->internal->in_pkt;
    struct v4l2_buffer vbuf;
    struct pollfd pfd;
    int ret;

    if (!pkt->data && !pkt->size && !s->draining) {
        ret = ff_decode_get_packet(avctx, pkt);
        if (ret == AVERROR_EOF) {
            s->draining = 1;
        } else if (ret < 0 && ret != AVERROR(EAGAIN)) {
            return ret;
        }
    }

    if (pkt->size > 0) {
        if (s->bsf) {
            if ((ret = av_bsf_send_packet(s->bsf, pkt)) < 0) {
                av_packet_unref(pkt);
                return ret;
            }
            while ((ret = av_bsf_receive_packet(s->bsf, pkt)) == 0) {
                int wret = aml_write_packet_data(s->am_fd, pkt->data, pkt->size, pkt->pts);
                av_packet_unref(pkt);
                if (wret < 0)
                    return wret;
            }
            av_packet_unref(pkt);
        } else {
            ret = aml_write_packet_data(s->am_fd, pkt->data, pkt->size, pkt->pts);
            av_packet_unref(pkt);
            if (ret < 0)
                return ret;
        }
    }

    memset(&pfd, 0, sizeof(pfd));
    pfd.fd = s->v4l_fd;
    pfd.events = POLLIN;
    ret = poll(&pfd, 1, s->draining ? 100 : 15);
    if (ret <= 0)
        return s->draining ? AVERROR_EOF : AVERROR(EAGAIN);

    memset(&vbuf, 0, sizeof(vbuf));
    vbuf.type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
    vbuf.memory = V4L2_MEMORY_MMAP;
    if (ioctl(s->v4l_fd, VIDIOC_DQBUF, &vbuf) < 0)
        return errno == EAGAIN ? AVERROR(EAGAIN) : AVERROR(errno);

    avctx->width = s->width;
    avctx->height = s->height;
    avctx->pix_fmt = AV_PIX_FMT_NV21;
    if ((ret = ff_get_buffer(avctx, frame, 0)) < 0) {
        ioctl(s->v4l_fd, VIDIOC_QBUF, &vbuf);
        return ret;
    }

    {
        const uint8_t *src = (const uint8_t *)s->bufs[vbuf.index].start;
        int y_stride = s->width;
        for (int y = 0; y < s->height; y++)
            memcpy(frame->data[0] + y * frame->linesize[0], src + y * y_stride, s->width);
        const uint8_t *src_uv = src + (size_t)s->width * s->height;
        for (int y = 0; y < s->height / 2; y++)
            memcpy(frame->data[1] + y * frame->linesize[1], src_uv + y * y_stride, s->width);
    }

    frame->pts = (int64_t)vbuf.timestamp.tv_sec * 90000LL + (int64_t)vbuf.timestamp.tv_usec * 90LL / 1000LL;
    ioctl(s->v4l_fd, VIDIOC_QBUF, &vbuf);
    return 0;
}

static void aml_decode_flush(AVCodecContext *avctx)
{
    AMLDecContext *s = avctx->priv_data;
    s->draining = 0;
    if (s->bsf)
        av_bsf_flush(s->bsf);
    if (s->am_fd >= 0)
        ioctl(s->am_fd, AMSTREAM_IOC_CLEAR_VBUF, 0);
}

static av_cold int aml_decode_close(AVCodecContext *avctx)
{
    AMLDecContext *s = avctx->priv_data;
    if (s->v4l_fd >= 0) {
        if (s->streaming) {
            enum v4l2_buf_type type = V4L2_BUF_TYPE_VIDEO_CAPTURE;
            ioctl(s->v4l_fd, VIDIOC_STREAMOFF, &type);
        }
        for (unsigned int i = 0; i < s->n_bufs; i++) {
            if (s->bufs[i].start && s->bufs[i].start != MAP_FAILED)
                munmap(s->bufs[i].start, s->bufs[i].length);
        }
        close(s->v4l_fd);
    }
    if (s->am_fd >= 0)
        close(s->am_fd);
    av_bsf_free(&s->bsf);
    aml_set_vfm_ionvideo(s, 0);
    return 0;
}

#define AML_DEC_CLASS(NAME) \
    static const AVClass aml_##NAME##_class = { \
        .class_name = #NAME "_aml", \
        .item_name  = av_default_item_name, \
        .version    = LIBAVUTIL_VERSION_INT, \
    };

#define DECLARE_AML_DECODER(NAME, LONGNAME, ID, BSF) \
    AML_DEC_CLASS(NAME) \
    const FFCodec ff_##NAME##_aml_decoder = { \
        .p.name           = #NAME "_aml", \
        CODEC_LONG_NAME(LONGNAME), \
        .p.type           = AVMEDIA_TYPE_VIDEO, \
        .p.id             = ID, \
        .p.capabilities   = AV_CODEC_CAP_DELAY | AV_CODEC_CAP_AVOID_PROBING | AV_CODEC_CAP_HARDWARE, \
        .priv_data_size   = sizeof(AMLDecContext), \
        .p.priv_class     = &aml_##NAME##_class, \
        .init             = aml_decode_init, \
        FF_CODEC_RECEIVE_FRAME_CB(aml_receive_frame), \
        .close            = aml_decode_close, \
        .flush            = aml_decode_flush, \
        .bsfs             = BSF, \
        .caps_internal    = FF_CODEC_CAP_NOT_INIT_THREADSAFE | FF_CODEC_CAP_SETS_PKT_DTS, \
    };

DECLARE_AML_DECODER(h264,  "Amlogic AIO H.264 / AVC HW decoder",  AV_CODEC_ID_H264,       NULL)
DECLARE_AML_DECODER(hevc,  "Amlogic AIO H.265 / HEVC HW decoder", AV_CODEC_ID_HEVC,       NULL)
DECLARE_AML_DECODER(vp9,   "Amlogic AIO VP9 HW decoder",          AV_CODEC_ID_VP9,        NULL)
DECLARE_AML_DECODER(mpeg2, "Amlogic AIO MPEG-2 HW decoder",       AV_CODEC_ID_MPEG2VIDEO, NULL)
DECLARE_AML_DECODER(mpeg4, "Amlogic AIO MPEG-4 HW decoder",       AV_CODEC_ID_MPEG4,      NULL)
DECLARE_AML_DECODER(vc1,   "Amlogic AIO VC-1 HW decoder",         AV_CODEC_ID_VC1,        NULL)
