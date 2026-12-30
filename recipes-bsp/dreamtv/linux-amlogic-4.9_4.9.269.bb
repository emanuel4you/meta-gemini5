SUMMARY = "Amlogic Vendor Kernel 4.9 for DreamTV UltraHD (S905X2) & Dreambox Play (S905X3)"
LICENSE = "GPL-2.0-only"

inherit kernel machine_kernel_pr

PROVIDES = "virtual/kernel"
COMPATIBLE_MACHINE = "^(dreamtv|dreamplay)$"

SRC_URI = " \
    git://github.com/oe-alliance-kernels/linux-dreambox-meson64.git;protocol=https;branch=4.9.269 \
 \
    file://dreamtv.dtb \
"
SRCREV = "${AUTOREV}"
PV = "4.9.269+git"

S = "${UNPACKDIR}/${BB_GIT_DEFAULT_DESTSUFFIX}"
B = "${WORKDIR}/build"

KERNEL_IMAGETYPE = "Image.gz"
KERNEL_DEVICETREE:dreamtv = ""
KERNEL_DEVICETREE:dreamplay = "amlogic/sm1_s905x3_4g_1gbit.dtb"

export KCFLAGS = "-Wno-error -Wno-error=incompatible-pointer-types -Wno-attribute-alias"

do_configure:prepend() {
    oe_runmake -C ${S} O=${B} ARCH=arm64 meson64_defconfig
}

do_deploy:append:dreamtv() {
    install -m 0644 "${UNPACKDIR}/dreamtv.dtb" "${DEPLOYDIR}/dreamtv.dtb"
}

do_deploy:append:dreamplay() {
    if [ -f "${DEPLOYDIR}/sm1_s905x3_4g_1gbit.dtb" ] && [ ! -f "${DEPLOYDIR}/dreamplay.dtb" ]; then
        cp -f "${DEPLOYDIR}/sm1_s905x3_4g_1gbit.dtb" "${DEPLOYDIR}/dreamplay.dtb"
    fi
}
