SUMMARY = "Amlogic Vendor Kernel 5.4 for Dreambox Play (S905X3)"
LICENSE = "GPL-2.0-only"

inherit kernel machine_kernel_pr

PROVIDES = "virtual/kernel"
COMPATIBLE_MACHINE = "^(dreamplay)$"

SRC_URI = " \
    git://github.com/oe-alliance-kernels/linux-amlogic-5.4.git;protocol=https;branch=5.4 \
    file://dreamplay.dtb \
"
SRCREV = "${AUTOREV}"
PV = "5.4.180+git"

S = "${UNPACKDIR}/${BB_GIT_DEFAULT_DESTSUFFIX}"
B = "${WORKDIR}/build"

KERNEL_IMAGETYPE = "Image.gz"
KERNEL_DEVICETREE = ""

export KCFLAGS = "-Wno-error -Wno-error=incompatible-pointer-types -Wno-attribute-alias"

do_configure:prepend() {
    if [ -f "${S}/arch/arm64/configs/meson64_a64_sm1_defconfig" ]; then
        oe_runmake -C ${S} O=${B} ARCH=arm64 meson64_a64_sm1_defconfig
    elif [ -f "${S}/arch/arm64/configs/meson64_defconfig" ]; then
        oe_runmake -C ${S} O=${B} ARCH=arm64 meson64_defconfig
    fi
}

do_deploy:append:dreamplay() {
    install -m 0644 "${UNPACKDIR}/dreamplay.dtb" "${DEPLOYDIR}/dreamplay.dtb"
}
