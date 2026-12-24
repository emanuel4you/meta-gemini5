FILESEXTRAPATHS:prepend := "${THISDIR}/files:"

PR:append = ".gp5"

SRC_URI += "file://bootlogo_hd.mvi"

do_configure:prepend() {
    cp -f ${UNPACKDIR}/bootlogo_hd.mvi ${S}/bootlogo_hd.mvi
    cp -f ${UNPACKDIR}/bootlogo_hd.mvi ${S}/bootlogo_fhd.mvi
}
