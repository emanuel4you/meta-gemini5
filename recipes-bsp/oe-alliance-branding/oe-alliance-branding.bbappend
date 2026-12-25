PACKAGE_ARCH = "${@d.getVar('MACHINEBUILD').replace('-', '_')}"

do_install:prepend:dreamtwo-aio() {
    cp -f ${S}/BoxBranding/boxes/dreamtwo.png ${S}/BoxBranding/boxes/dreamtwo-aio.png
}

do_install:prepend:dreamone-aio() {
    cp -f ${S}/BoxBranding/boxes/dreamone.png ${S}/BoxBranding/boxes/dreamone-aio.png
}
