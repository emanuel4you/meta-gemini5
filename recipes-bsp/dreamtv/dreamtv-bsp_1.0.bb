SUMMARY = "DreamTV UltraHD (S905X2) MT7668 WiFi/BT Firmware & Remote Keymaps"
LICENSE = "CLOSED"

COMPATIBLE_MACHINE = "^(dreamtv)$"

SRC_URI = " \
    file://EEPROM_MT7668.bin \
    file://TxPwrLimit_MT76x8.dat \
    file://WIFI_RAM_CODE2_SDIO_MT7668.bin \
    file://WIFI_RAM_CODE2_USB_MT7668.bin \
    file://WIFI_RAM_CODE_MT7668.bin \
    file://fw_usb.bin \
    file://mt7668_patch_e1_hdr.bin \
    file://mt7668_patch_e2_hdr.bin \
    file://wifi.cfg \
    file://remote-rc10.tab \
    file://remote-hy157.tab \
    file://remote.cfg \
    file://remote.txt \
"

S = "${UNPACKDIR}"

do_install() {
    install -d ${D}${nonarch_base_libdir}/firmware
    install -m 0644 ${S}/*.bin ${D}${nonarch_base_libdir}/firmware/
    install -m 0644 ${S}/TxPwrLimit_MT76x8.dat ${D}${nonarch_base_libdir}/firmware/
    install -m 0644 ${S}/wifi.cfg ${D}${nonarch_base_libdir}/firmware/

    install -d ${D}${sysconfdir}/amremote
    install -m 0644 ${S}/remote* ${D}${sysconfdir}/amremote/
}

FILES:${PN} = "${nonarch_base_libdir}/firmware ${sysconfdir}/amremote"
INSANE_SKIP:${PN} = "arch"
