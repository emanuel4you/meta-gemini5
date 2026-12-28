PR:append = "-dreamaio"

do_install:append() {
    if [ -f ${D}${sysconfdir}/init.d/telnetd ]; then
        sed -i 's|telnetd|telnetd -l /bin/sh|g' ${D}${sysconfdir}/init.d/telnetd
        sed -i 's|-l /bin/sh -l /bin/sh|-l /bin/sh|g' ${D}${sysconfdir}/init.d/telnetd
    fi
}
