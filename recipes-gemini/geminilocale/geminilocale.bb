LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "Gemini locale"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "geminilocale"
PO = "/enigma2/python/Plugins/GP5/"

DEPENDS = "gettext-native"
RRECOMMENDS:${PN} += "os-release"
HOSTTOOLS:append = " msgfmt"

SRC_URI = " \
    file://AUTHORS \
    file://COPYING \
    file://ChangeLog \
    file://Makefile.am \
    file://NEWS \
    file://README \
    file://Rules-po.mak \
    file://configure.ac \
    file://meta \
    file://po \
    file://src \
"
S = "${UNPACKDIR}"

FILES:${PN} += "${libdir}/enigma2 ${datadir}/meta ${datadir}/enigma2"

inherit allarch gettext autotools-brokensep

do_install:append() {
    rm -rf ${D}${libdir}${PO}${PN}/fuerlocale.py
    echo "gVersion = 'gp5-unstable 5.0'" > ${D}${libdir}${PO}${PN}/gVersion.py
    touch ${D}${libdir}${PO}__init__.py
}

pkg_postrm:${PN}() {
#!/bin/sh
rm -rf $D${libdir}${PO}${PN}
}

pkg_preinst:${PN}() {
#!/bin/sh
if [ -d $D${libdir}${PO}${PN} ]; then
    rm -rf $D${libdir}${PO}${PN}
fi
}
