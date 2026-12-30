SUMMARY = "Dreambox Play (S905X3) WiFi/BT Firmware & IR Remote Keymaps"
LICENSE = "CLOSED"

COMPATIBLE_MACHINE = "^(dreamplay)$"

SRC_URI = " \
    file://firmware \
    file://ir_remote_cfg \
"

S = "${UNPACKDIR}"

do_install() {
    install -d ${D}${nonarch_base_libdir}/firmware
    cp -a ${S}/firmware/* ${D}${nonarch_base_libdir}/firmware/

    install -d ${D}${sysconfdir}/amremote
    cp -a ${S}/ir_remote_cfg/* ${D}${sysconfdir}/amremote/
    chown -hR root:root ${D}
}

FILES:${PN} = "${nonarch_base_libdir}/firmware ${sysconfdir}/amremote"
INSANE_SKIP:${PN} = "arch already-stripped"
