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

inherit cmake lib_package binconfig-disabled pkgconfig

BINCONFIG = "${bindir}/sdl2-config"

EXTRA_OECMAKE = " \
    -DSDL_OSS=OFF -DSDL_ESD=OFF -DSDL_ARTS=OFF -DSDL_DISKAUDIO=OFF \
    -DSDL_NAS=OFF -DSDL_ESD_SHARED=OFF -DSDL_PULSEAUDIO=OFF \
    -DSDL_DUMMYVIDEO=OFF -DSDL_RPI=OFF -DSDL_X11=OFF -DSDL_WAYLAND=OFF \
    -DSDL_OPENGL=OFF -DSDL_OPENGLES=ON -DSDL_MALI=ON \
    -DSDL_ALSA=ON -DSDL_PTHREADS=ON -DSDL_RPATH=OFF -DSDL_SNDIO=OFF \
    -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
"

LDFLAGS += "-lEGL -lGLESv2"
CFLAGS += "-Wno-error=incompatible-pointer-types -Wno-error=implicit-function-declaration"

do_configure:prepend() {
    sed -i '/#include <stropts.h>/d' ${S}/src/video/mali-fbdev/SDL_malivideo.h
    if ! grep -q "SDL_VIDEO_DRIVER_DREAMBOX" ${S}/CMakeLists.txt; then
        python3 -c '
p = "${S}/CMakeLists.txt"
txt = open(p).read()
anchor = "file(GLOB MALI_SOURCES ${SDL2_SOURCE_DIR}/src/video/mali-fbdev/*.c)"
add = anchor + "\n    file(GLOB DREAMBOX_SOURCES ${SDL2_SOURCE_DIR}/src/video/dreambox/*.c)\n    set(SOURCE_FILES ${SOURCE_FILES} ${DREAMBOX_SOURCES})\n    set(SDL_VIDEO_DRIVER_DREAMBOX 1)"
assert anchor in txt
open(p, "w").write(txt.replace(anchor, add, 1))
'
    fi
}

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio)$"
