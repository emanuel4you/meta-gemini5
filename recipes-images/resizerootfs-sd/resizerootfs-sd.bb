SUMMARY = "Resize SD card rootfs partition on first boot"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"

PV = "1.0"
PR = "r0"

RDEPENDS:${PN} = "e2fsprogs-resize2fs parted"

SRC_URI = "file://resizerootfs-sd"
S = "${UNPACKDIR}"

inherit allarch update-rc.d

INITSCRIPT_NAME = "resizerootfs-sd"
INITSCRIPT_PARAMS = "start 7 S ."

do_install() {
    install -d ${D}${sysconfdir}/init.d
    install -m 0755 ${S}/resizerootfs-sd ${D}${sysconfdir}/init.d/resizerootfs-sd
}
