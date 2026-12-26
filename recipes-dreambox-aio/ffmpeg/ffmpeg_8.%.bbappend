FILESEXTRAPATHS:prepend:dreamaio := "${THISDIR}/files:"

SRC_URI:append:dreamaio = " file://amldec.c"

do_configure:prepend:dreamaio() {
    cp -f ${UNPACKDIR}/amldec.c ${S}/libavcodec/amldec.c

    grep -q "amldec.o" ${S}/libavcodec/Makefile || \
        echo "OBJS-\$(CONFIG_H264_AML_DECODER) += amldec.o" >> ${S}/libavcodec/Makefile

    for dec in h264_aml hevc_aml vp9_aml mpeg2_aml mpeg4_aml vc1_aml; do
        grep -q "ff_${dec}_decoder" ${S}/libavcodec/allcodecs.c || \
            sed -i "/ff_h264_decoder;/a extern const FFCodec ff_${dec}_decoder;" ${S}/libavcodec/allcodecs.c
    done
}

EXTRA_OECONF:append:dreamaio = " --enable-decoder=h264_aml --enable-decoder=hevc_aml --enable-decoder=vp9_aml --enable-decoder=mpeg2_aml --enable-decoder=mpeg4_aml --enable-decoder=vc1_aml"

PACKAGECONFIG[sdl2] = "--enable-sdl2,--disable-sdl2,libsdl2"
PACKAGECONFIG:append:dreamaio = " sdl2"
