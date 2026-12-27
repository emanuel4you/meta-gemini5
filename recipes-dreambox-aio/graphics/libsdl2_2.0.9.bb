SUMMARY = "Simple DirectMedia Layer (Dreambox Mali-G52 fbdev/GLESv2 edition)"
HOMEPAGE = "https://github.com"
SECTION = "libs"
LICENSE = "Zlib & BSD-2-Clause"
LIC_FILES_CHKSUM = "file://COPYING.txt;md5=02ee26814dd044bd7838ae24e05b880f"

PROVIDES = "virtual/libsdl2"
DEPENDS = "virtual/egl virtual/libgles2 alsa-lib libusb1"

BRANCH = "dreambox-2.0.9"
SRC_URI = "git://github.com/opendreambox/SDL-mirror.git;protocol=https;branch=${BRANCH}"
SRCREV = "d30bd48659316277b42b58e728d5ea574923047c"

inherit autotools-brokensep binconfig-disabled pkgconfig

BINCONFIG = "${bindir}/sdl2-config"

EXTRA_OECONF = " \
    --disable-oss --disable-esd --disable-arts --disable-diskaudio \
    --disable-nas --disable-esd-shared --disable-pulseaudio \
    --disable-video-dummy --disable-video-rpi --disable-video-x11 \
    --disable-video-wayland --disable-video-opengl \
    --enable-video-opengles --enable-video-dreambox \
    --enable-alsa --enable-pthreads --disable-rpath \
"

LDFLAGS += "-lEGL -lGLESv2"
CFLAGS += "-Wno-error=incompatible-pointer-types"

do_configure() {
    oe_runconf
}

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio)$"
