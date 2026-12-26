SUMMARY = "Dreambox ONE/TWO Bluetooth LE Remote Control setup plugin"
require conf/license/license-gplv2.inc

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio)$"
PACKAGE_ARCH = "${MACHINE_ARCH}"

RDEPENDS:${PN} = "flash-nrf52 bluez5"

SRC_URI = " \
    file://dreamble.c \
    file://__init__.py \
    file://plugin.py \
"

S = "${UNPACKDIR}"

PLUGIN_DIR = "${libdir}/enigma2/python/Plugins/SystemPlugins/DreamboxRcu"

do_compile() {
    ${CC} ${CFLAGS} ${LDFLAGS} -shared -fPIC -Wl,-soname,libdreamble.so -Wall -o libdreamble.so dreamble.c
}

do_install() {
    install -d ${D}${libdir} ${D}${PLUGIN_DIR}
    install -m 0755 ${S}/libdreamble.so ${D}${libdir}/libdreamble.so
    install -m 0644 ${S}/__init__.py ${D}${PLUGIN_DIR}/__init__.py
    install -m 0644 ${S}/plugin.py ${D}${PLUGIN_DIR}/plugin.py
}

FILES:${PN} = "${libdir}/libdreamble.so ${PLUGIN_DIR}"
INSANE_SKIP:${PN} += "dev-so ldflags"
