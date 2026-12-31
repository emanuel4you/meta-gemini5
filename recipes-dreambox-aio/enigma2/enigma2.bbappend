FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "cb721b4efb83b56df5421f5e497ec2be5c9826d9"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio56"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
SRC_URI:remove = "file://swig-4.3.patch"
