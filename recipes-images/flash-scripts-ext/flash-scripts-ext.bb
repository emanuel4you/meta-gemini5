SUMMARY = "Command-line tools to flash and recover your Dreambox from external SD/USB Image"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"

PE = "1"
PV = "99.0"
PR = "r0"

RREPLACES:${PN} = "flash-scripts"
RPROVIDES:${PN} = "flash-scripts"
RCONFLICTS:${PN} = "flash-scripts"

PACKAGE_ARCH = "${MACHINE_ARCH}"

RDEPENDS:${PN} = " \
    coreutils-realpath \
    curl \
    util-linux-sfdisk \
    mkbootimg \
    u-boot-mkimage \
"

SRC_URI = " \
    file://AUTHORS \
    file://COPYING \
    file://ChangeLog \
    file://Makefile.am \
    file://NEWS \
    file://README \
    file://configure.ac \
    file://sbin \
"
S = "${UNPACKDIR}"

inherit autotools-brokensep

FILES:${PN} += "${sbindir}/"

do_install:append() {
    install -d ${D}${sbindir}
    ln -snf writespi ${D}${sbindir}/readspi
}
