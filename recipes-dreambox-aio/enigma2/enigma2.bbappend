FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "fa3743dfef0668a1b1716bbadb73905cd63e060e"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio55"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
SRC_URI:remove = "file://swig-4.3.patch"
