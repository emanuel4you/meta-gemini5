FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI = "git://github.com"
SRCREV = "${AUTOREV}"
PV = "7.6.0+git${SRCPV}"

DEPENDS:append = " meson-mali"
RRECOMMENDS:${PN}:append = " kernel-module-mali"
