LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
SUMMARY = "GeminiPlayer"
MAINTAINER = "GeminiTeam"
HOMEPAGE = "http://blue-panel.com"

PV = "1.0"
PR = "r0"
PN = "libgeminiplayer"

DEPENDS = "enigma2 alsa-lib gstreamer1.0 gstreamer1.0-plugins-base python3"
RDEPENDS:${PN} += "geminilocale gstreamer1.0-plugins-base-volume gstreamer1.0-plugins-good-equalizer gstreamer1.0-plugins-good-souphttpsrc gstreamer1.0-plugins-good-icydemux gstreamer1.0-libav"
RRECOMMENDS:${PN} += "kernel-module-snd-usb-audio kernel-module-uinput"

SRC_URI = " \
    file://servicemp3.cpp \
    file://servicemp3.h \
    file://src \
"
S = "${UNPACKDIR}/src"

inherit pkgconfig autotools-brokensep python3native python3targetconfig

FILES:${PN} += "${libdir}/enigma2 ${datadir}/enigma2"
INSANE_SKIP:${PN} += "dev-so"

do_install:append() {
    touch ${D}${libdir}/enigma2/python/Plugins/GP5/lib/__init__.py
}

CXXFLAGS:append = " -I${STAGING_INCDIR}/${PYTHON_DIR}"
