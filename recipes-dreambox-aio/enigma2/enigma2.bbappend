FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "c2c967170b4e7876883627055f9cb3cc47300bba"
PR:append = "-dreamaio10"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
