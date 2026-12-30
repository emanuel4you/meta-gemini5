FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "5519a677a8b36ad86db4cad1b6fa90e1c7edb197"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio48"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
SRC_URI:remove = "file://swig-4.3.patch"
