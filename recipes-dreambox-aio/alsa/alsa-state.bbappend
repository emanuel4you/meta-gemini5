do_install:append:dreamaio() {
    rm -f ${D}${sysconfdir}/asound.conf
}
