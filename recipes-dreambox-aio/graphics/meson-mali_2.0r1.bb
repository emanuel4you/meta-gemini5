SUMMARY = "Amlogic Mali-G31 Bifrost OpenGL ES / EGL userspace driver"
LICENSE = "CLOSED"

PROVIDES = "virtual/egl virtual/libgles2"

RPROVIDES:${PN} = "libegl libegl1 libgles2 libglesv2-2"
RPROVIDES:${PN}-dev = "libegl-dev libgles2-dev"
RCONFLICTS:${PN} = "libegl libegl1 libgles2 libglesv2-2"
RCONFLICTS:${PN}-dev = "libegl-dev libgles2-dev"
RREPLACES:${PN} = "libegl libegl1 libgles2 libglesv2-2"
RREPLACES:${PN}-dev = "libegl-dev libgles2-dev"

SRC_URI = "http://dreamboxupdate.com/download/opendreambox/2.6.0/meson-mali/2.0r1/aarch64/e608bbc6254c302e8264f11119f79f6d/meson-mali_2.0r1_aarch64.tar.xz"
SRC_URI[sha256sum] = "ba238397849c115046fd269e47209a95ce41e4e88140a23b0eea166c66fc2422"

S = "${UNPACKDIR}/meson-mali_2.0r1_aarch64"

INHIBIT_PACKAGE_STRIP = "1"
INHIBIT_SYSROOT_STRIP = "1"
INHIBIT_PACKAGE_DEBUG_SPLIT = "1"

do_install() {
    install -d ${D}${sysconfdir} ${D}${libdir} ${D}${includedir}
    cp -a ${S}/etc/* ${D}${sysconfdir}/
    cp -a ${S}/usr/lib/* ${D}${libdir}/
    cp -a ${S}/usr/include/* ${D}${includedir}/
    chown -hR root:root ${D}
}

FILES:${PN} = "${sysconfdir} ${libdir}/lib*.so* ${libdir}/pkgconfig"
FILES:${PN}-dev = "${includedir}"
FILES_SOLIBSDEV = ""
INSANE_SKIP:${PN} = "dev-so already-stripped ldflags"

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio|dreamtv|dreamplay)$"
