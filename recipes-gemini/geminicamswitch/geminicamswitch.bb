LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "Gemini Camd Manager"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "geminicamswitch"
PO = "/enigma2/python/Plugins/GP5/"

RDEPENDS:${PN} += "geminilocale geminicomm"

SRC_URI = " \
    file://camd_ci.json \
    file://camd_dccamd.json \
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
    echo '{"name": "Common Interface (CI)", "binary": "none"}' > ${D}${sysconfdir}/enigma2/camd_ci.json
}

CONFFILES:${PN} = "${sysconfdir}/enigma2/camd_ci.json"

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

pkg_postinst:${PN}() {
#!/bin/sh
echo "main" > "$D/var/.newgeminiplugin"
}

FILES:${PN} += "${libdir}/enigma2 ${datadir}/enigma2 ${datadir}/meta ${sysconfdir}"
