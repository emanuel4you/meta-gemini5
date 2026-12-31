FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "d5cc1132230800740cfa439e2e46dbf78e31ed2f"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio52"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
SRC_URI:remove = "file://swig-4.3.patch"
