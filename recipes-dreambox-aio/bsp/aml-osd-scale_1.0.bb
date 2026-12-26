SUMMARY = "Sync Amlogic OSD window_axis with active HDMI output resolution"
require conf/license/license-gplv2.inc

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio)$"
PACKAGE_ARCH = "${MACHINE_ARCH}"

SRC_URI = "file://aml-osd-scale.sh"
S = "${UNPACKDIR}"

inherit update-rc.d
INITSCRIPT_NAME = "aml-osd-scale"
INITSCRIPT_PARAMS = "defaults 09"

do_install() {
    install -d ${D}${sysconfdir}/init.d
    install -m 0755 ${S}/aml-osd-scale.sh ${D}${sysconfdir}/init.d/aml-osd-scale
}

FILES:${PN} = "${sysconfdir}/init.d/aml-osd-scale"
