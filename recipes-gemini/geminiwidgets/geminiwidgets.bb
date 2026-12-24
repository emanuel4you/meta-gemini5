LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "Settings for the widgets, the Infobar and much more"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "geminiwidgets"
PO = "/enigma2/python/Plugins/GP5/"

RDEPENDS:${PN} += "geminilocale geminicomm mjpegtools"
RCONFLICTS:${PN} = "geminispinner"

SRC_URI = " \
    file://geminispinner.py \
    file://geminispinner.service \
    file://src \
"
S = "${UNPACKDIR}/src"

inherit allarch autotools-brokensep update-rc.d

INITSCRIPT_NAME = "geminispinner"
INITSCRIPT_PARAMS = "defaults 90"

FILES:${PN} += "${libdir}/enigma2 ${sysconfdir}/init.d ${bindir}"

do_compile:prepend() {
    echo "gVersion = '${PV}-${PR}'" > ${S}/gVersion.py
}

do_install:append() {
    rm -rf ${D}${libdir}${PO}${PN}/setup.py
    cp -R ${S}/jsonhelp ${D}${libdir}${PO}${PN}/jsonhelp

    install -d ${D}${bindir}
    install -m 0755 ${S}/../geminispinner.py ${D}${bindir}/geminispinner.py

    install -d ${D}${sysconfdir}/init.d
    cat << 'INIT' > ${D}${sysconfdir}/init.d/geminispinner
#!/bin/sh
case "$1" in
    start)
        start-stop-daemon -S -b -x /usr/bin/geminispinner.py
        ;;
    stop)
        start-stop-daemon -K -x /usr/bin/geminispinner.py
        ;;
    restart)
        $0 stop
        $0 start
        ;;
esac
exit 0
INIT
    chmod 0755 ${D}${sysconfdir}/init.d/geminispinner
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

pkg_postinst:${PN}() {
#!/bin/sh
echo "main" > "$D/var/.newgeminiplugin"
}
