FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "${AUTOREV}"
PR:append = "-dreamaio4"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
