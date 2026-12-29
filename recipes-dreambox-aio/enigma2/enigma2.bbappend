FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "41ac1b29009eb9917f0937fa3074c7c7a572a92f"
PR:append = "-dreamaio22"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
