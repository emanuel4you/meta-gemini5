FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "83a5f43f8b1db20f3cf13c5090d7d5273ac9a01f"
PV = "7.6.0+git${SRCPV}"
PR:append = "-dreamaio54"

DEPENDS:append = " meson-mali libsdl2 ffmpeg"
LIBS:append = " -lavutil"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
SRC_URI:remove = "file://swig-4.3.patch"
