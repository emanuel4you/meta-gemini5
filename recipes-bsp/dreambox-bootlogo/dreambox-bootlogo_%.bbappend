FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

PR:append = ".gp5"

SRC_URI += "file://bootlogo.bmp"

do_install:append() {
    install -d ${D}/boot
    install -m 0644 ${UNPACKDIR}/bootlogo.bmp ${D}/boot/bootlogo.bmp
}
