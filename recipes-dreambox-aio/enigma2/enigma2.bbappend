FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI:append:dreamaio = " \
    file://0001-dreamos-svg-autoscale.patch \
    file://0002-dreamos-skin-compat.patch \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
"
SRC_URI:append:dreamone = " \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
"
SRC_URI:append:dreamtwo = " \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
"
