FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

DEPENDS:append:dreamaio = " virtual/egl virtual/libgles2"
DEPENDS:append:dreamone = " virtual/egl virtual/libgles2"
DEPENDS:append:dreamtwo = " virtual/egl virtual/libgles2"

EXTRA_OECONF:append:dreamaio = " --with-amlogic --with-libmaligles"
EXTRA_OECONF:append:dreamone = " --with-amlogic --with-libmaligles"
EXTRA_OECONF:append:dreamtwo = " --with-amlogic --with-libmaligles"

SRC_URI:append:dreamaio = " \
    file://0001-dreamos-svg-autoscale.patch \
    file://0002-dreamos-skin-compat.patch \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
    file://0004-dreamos-mali-gles3-and-skinner-gpu.patch \
"
SRC_URI:append:dreamone = " \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
    file://0004-dreamos-mali-gles3-and-skinner-gpu.patch \
"
SRC_URI:append:dreamtwo = " \
    file://0003-dreamos-full-ui-and-amlogic-hdmi.patch \
    file://0004-dreamos-mali-gles3-and-skinner-gpu.patch \
"
