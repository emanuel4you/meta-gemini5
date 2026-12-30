FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=dreamaio"
SRCREV = "1522292d61d40892467825720544d12138148765"
PR:append = "-dreamaio22"

DEPENDS:append:dreamaio = " meson-mali"
RRECOMMENDS:${PN}:append:dreamaio = " kernel-module-mali"

# === Ergänzung ausschließlich für Android APK Build (dreamaio bleibt unberührt) ===
CXXFLAGS:append:android-arm64 = " -D__ANDROID__ -fPIC"
LDFLAGS:append:android-arm64 = " -landroid -lEGL -lGLESv2 -llog -shared"
SRC_URI:append:android-arm64 = " file://0007-android-egl-and-rootfs.patch"

SRC_URI:append:android-arm64 = " file://android_main.cpp"

do_configure:prepend:android-arm64() {
    cp "${WORKDIR}/android_main.cpp" "${S}/main/android_main.cpp"

    python3 - << 'PYEOF'
import os

# 1. main/enigma.cpp: main() -> enigma2_main() und authenticate() für bionic absichern
enigma_cpp = os.path.join("${S}", "main/enigma.cpp")
with open(enigma_cpp, "r") as f:
    code = f.read()

code = code.replace("int main(int argc, char **argv)", "#ifdef __ANDROID__\nint enigma2_main(int argc, char **argv)\n#else\nint main(int argc, char **argv)\n#endif")
code = code.replace("bool authenticate(const char *username, const char *password)\n{", "bool authenticate(const char *username, const char *password)\n{\n#ifdef __ANDROID__\n\treturn false;\n#endif")
with open(enigma_cpp, "w") as f:
    f.write(code)

# 2. main/Makefile.am: android_main.cpp einbinden, -lcrypt entfernen und als libenigma2.so linken
mk_am = os.path.join("${S}", "main/Makefile.am")
with open(mk_am, "r") as f:
    mk = f.read()

mk = mk.replace("enigma.cpp \\", "enigma.cpp \\\n\tandroid_main.cpp \\")
mk = mk.replace("-lcrypt ", "")
mk = mk.replace("bin_PROGRAMS = enigma2", "bin_PROGRAMS = libenigma2.so")
mk = mk.replace("enigma2_SOURCES =", "libenigma2_so_SOURCES =")
mk = mk.replace("enigma2_LDADD =", "libenigma2_so_LDADD =")
mk = mk.replace("enigma2_LDFLAGS =", "libenigma2_so_LDFLAGS = -shared")
mk = mk.replace("enigma2$(EXEEXT):", "libenigma2.so$(EXEEXT):")
mk = mk.replace("$(enigma2_OBJECTS)", "$(libenigma2_so_OBJECTS)")
mk = mk.replace("$(enigma2_DEPENDENCIES)", "$(libenigma2_so_DEPENDENCIES)")
mk = mk.replace("$(enigma2_LDADD)", "$(libenigma2_so_LDADD)")
mk = mk.replace("$(enigma2_LDFLAGS)", "$(libenigma2_so_LDFLAGS)")
with open(mk_am, "w") as f:
    f.write(mk)
PYEOF
}

# === Eigene Enigma2-Branches pro neuer Plattform (dreamaio bleibt 100% unberührt) ===
ENIGMA2_BRANCH = "dreamaio"
ENIGMA2_BRANCH:android-arm64 = "dreamaio-android"
ENIGMA2_BRANCH:dreamtv = "dreamaio-s905x2"
ENIGMA2_BRANCH:dreamplay = "dreamaio-s905x3"
ENIGMA2_BRANCH:gemini5-raspberrypi2 = "dreamaio-rpi"
ENIGMA2_BRANCH:gemini5-raspberrypi3-64 = "dreamaio-rpi"
ENIGMA2_BRANCH:gemini5-raspberrypi4-64 = "dreamaio-rpi"
ENIGMA2_BRANCH:gemini5-raspberrypi5 = "dreamaio-rpi"
ENIGMA2_BRANCH:gemini5-raspberrypi0-2w-64 = "dreamaio-rpi"

ENIGMA2_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=${ENIGMA2_BRANCH}"
SRC_URI:forcevariable = "git://github.com/emanuel4you/enigma2.git;protocol=https;branch=${ENIGMA2_BRANCH}"
SRCREV:gemini5-dreamos = "${AUTOREV}"
