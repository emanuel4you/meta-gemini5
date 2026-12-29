FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "61254cc4c299c1d0ec342c364cfe0c7a1fe3f162"
PR:append = "-dreamaio22"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
