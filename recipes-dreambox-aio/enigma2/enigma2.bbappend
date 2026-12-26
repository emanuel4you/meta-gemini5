FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:dreamaio = " \
    file://0001-dreamos-svg-autoscale.patch \
    file://0002-dreamos-skin-compat.patch \
"
