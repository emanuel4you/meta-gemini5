FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "53f77cf33168240311580dbeb5fa5340f31aa2d3"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio83"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
