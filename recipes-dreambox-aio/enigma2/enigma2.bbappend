FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

SRC_URI:append:dreamaio = " \
    file://0001-dreamos-svg-autoscale.patch \
    file://0002-dreamos-skin-compat.patch \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
    file://0004-dreamos-mali-gles3-and-skinner-gpu.patch \
    file://0005-dreamos-animations.patch \
    file://0006-dreamos-skincomponent-helpers.patch \
"

do_install:append:dreamaio() {
    install -d ${D}${datadir}/enigma2
    install -m 0644 ${S}/data/animations.xml ${D}${datadir}/enigma2/animations.xml
}
PR:append = "-dreamaio3"
