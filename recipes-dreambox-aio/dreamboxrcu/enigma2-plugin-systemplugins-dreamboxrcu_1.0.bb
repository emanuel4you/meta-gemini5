SUMMARY = "Dreambox ONE/TWO Bluetooth LE Remote Control setup plugin"
require conf/license/license-gplv2.inc

COMPATIBLE_MACHINE = "^(dreamone|dreamtwo|dreamaio)$"
PACKAGE_ARCH = "${MACHINE_ARCH}"

RDEPENDS:${PN} = "flash-nrf52 bluez5"

SRC_URI = " \
    file://dreamble.c \
    file://__init__.py \
    file://plugin.py \
    file://dreamboxrcu-init.sh \
"

S = "${UNPACKDIR}"

inherit update-rc.d

INITSCRIPT_NAME = "dreamboxrcu"
INITSCRIPT_PARAMS = "defaults 50"

PLUGIN_DIR = "${libdir}/enigma2/python/Plugins/SystemPlugins/DreamboxRcu"

do_compile() {
    ${CC} ${CFLAGS} ${LDFLAGS} -shared -fPIC -Wl,-soname,libdreamble.so -Wall -o libdreamble.so dreamble.c
}

do_install() {
    install -d ${D}${libdir} ${D}${PLUGIN_DIR} ${D}${sysconfdir}/init.d
    install -m 0755 ${S}/libdreamble.so ${D}${libdir}/libdreamble.so
    install -m 0644 ${S}/__init__.py ${D}${PLUGIN_DIR}/__init__.py
    install -m 0644 ${S}/plugin.py ${D}${PLUGIN_DIR}/plugin.py
    install -m 0755 ${S}/dreamboxrcu-init.sh ${D}${sysconfdir}/init.d/dreamboxrcu
}

FILES_SOLIBSDEV = ""
FILES:${PN} = "${libdir}/libdreamble.so ${PLUGIN_DIR} ${sysconfdir}/init.d/dreamboxrcu"
INSANE_SKIP:${PN} += "dev-so ldflags"
