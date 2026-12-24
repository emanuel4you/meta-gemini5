LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "Plugin for Video-Streams and Audio-Streams"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "gemininetcast"
PO = "/enigma2/python/Plugins/GP5/"

RDEPENDS:${PN} += "geminilocale geminicomm python3-requests python3-dateutil"
RRECOMMENDS:${PN} = "gstreamer1.0-plugins-base-opus gstreamer1.0-plugins-bad-opus gstreamer1.0-plugins-good-rtsp"

SRC_URI = " \
    file://netcastepg_blue.json \
    file://netcastepg_stirr.json \
    file://netcastepg_switzerland.json \
    file://netcastserver_xstream.json \
    file://src \
"
S = "${UNPACKDIR}/src"

inherit allarch autotools-brokensep

do_compile:prepend() {
    echo "gVersion = '${PV}-${PR}'" > ${S}/gVersion.py
}

do_install:append() {
    rm -rf ${D}${libdir}${PO}${PN}/setup.py
    cp -R ${S}/jsonhelp ${D}${libdir}${PO}${PN}/jsonhelp
    install -d ${D}${sysconfdir}/enigma2/
    install -m 0644 ${S}/netcastepg_gemini.json ${D}${sysconfdir}/enigma2/netcastepg_gemini.json
    install -m 0644 ${S}/netcastserver_gemini.json ${D}${sysconfdir}/enigma2/netcastserver_gemini.json
}

CONFFILES:${PN} = "${sysconfdir}/enigma2/netcastepg_gemini.json ${sysconfdir}/enigma2/netcastserver_gemini.json"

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
echo "Main" > "$D/var/.newgeminiplugin"
}

FILES:${PN} += "${libdir}/enigma2 ${datadir}/enigma2 ${datadir}/meta ${sysconfdir}"
