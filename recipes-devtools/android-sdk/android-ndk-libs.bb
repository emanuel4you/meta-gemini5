SUMMARY = "Android NDK EGL and OpenGL ES virtual provider"
LICENSE = "Apache-2.0"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/Apache-2.0;md5=89aea4e17d99a7cacdbeed46a0096b10"

PROVIDES = "virtual/egl virtual/libgles2 virtual/libgles3"
COMPATIBLE_MACHINE = "android-arm64"

do_install() {
    install -d ${D}${includedir}
    install -d ${D}${libdir}
    # Hinweis: Im finalen Link-Schritt werden die NDK-System-Stubs (-lEGL -lGLESv2 -landroid) genutzt
}

ALLOW_EMPTY:${PN} = "1"
