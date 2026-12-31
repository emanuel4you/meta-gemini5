FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "8094829a8c35df48068258b7bc08a09e3fffd497"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio62"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
