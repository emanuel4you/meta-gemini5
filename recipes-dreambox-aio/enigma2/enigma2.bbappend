FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "cf90c2b8d41b5a1dcae946be22e0f4096ed69691"
PR:append = "-dreamaio22"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
