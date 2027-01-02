FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "3653689598d71e3f5bd4cb2a8b72cd1b6c2a7049"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio72"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
