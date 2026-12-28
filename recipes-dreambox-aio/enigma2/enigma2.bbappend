FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "bc7ca26bc15b548213182e679d0282118b2f87df"
PR:append = "-dreamaio18"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
