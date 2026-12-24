FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

PR:append = ".gp5"

do_configure:prepend() {
    cp -f ${S}/bootlogo_hd.mvi ${S}/bootlogo_fhd.mvi
}
