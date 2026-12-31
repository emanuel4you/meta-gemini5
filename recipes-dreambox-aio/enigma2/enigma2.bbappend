FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "41f78d6f7f647ba14fe4f28e56ff814e458cef81"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio61"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
