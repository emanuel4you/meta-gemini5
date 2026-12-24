LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "Gemini Quickbutton"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "geminiqbutton"
PO = "/enigma2/python/Plugins/GP5/"

RDEPENDS:${PN} += "geminilocale geminicomm"

SRC_URI = " \
    file://src \
"
S = "${UNPACKDIR}/src"

inherit allarch autotools-brokensep

do_compile:prepend() {
    echo "gVersion = '${PV}-${PR}'" > ${S}/gVersion.py
}

do_install:append() {
    rm -rf ${D}${libdir}${PO}${PN}/setup.py
    install -d ${D}${sysconfdir}/enigma2
    install -m 0644 ${S}/qbuttonconfig.json ${D}${sysconfdir}/enigma2/qbuttonconfig.json
    install -m 0644 ${S}/qbuttonfunction.json ${D}${sysconfdir}/enigma2/qbuttonfunction.json
}

CONFFILES:${PN} = "${sysconfdir}/enigma2/qbuttonconfig.json ${sysconfdir}/enigma2/qbuttonfunction.json"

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

FILES:${PN} += "${libdir}/enigma2 ${datadir}/enigma2 ${datadir}/meta ${sysconfdir}"
