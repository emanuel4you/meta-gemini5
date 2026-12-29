FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "e3c481db916d2c8f8fc8a0d46fee22287edee22d"
PR:append = "-dreamaio22"

DEPENDS:append:dreamaio = " meson-mali"
RRECOMMENDS:${PN}:append:dreamaio = " kernel-module-mali"

# === Ergänzung ausschließlich für Android APK Build (dreamaio bleibt unberührt) ===
CXXFLAGS:append:android-arm64 = " -D__ANDROID__ -fPIC"
LDFLAGS:append:android-arm64 = " -landroid -lEGL -lGLESv2 -llog -shared"
