PR:append = "-dreamaio"

do_install:append() {
    if [ -f ${D}${sysconfdir}/vsftpd.ftpusers ]; then
        sed -i '/^root$/d' ${D}${sysconfdir}/vsftpd.ftpusers
    fi
    if [ -f ${D}${sysconfdir}/pam.d/vsftpd ]; then
        sed -i 's/pam_unix\.so.*/pam_unix.so nullok/' ${D}${sysconfdir}/pam.d/vsftpd
    fi
}
