PACKAGE_ARCH = "${@d.getVar('MACHINEBUILD').replace('-', '_')}"

do_install:prepend() {
    if [ "${MACHINE}" = "dreamtwo-aio" ] && [ -f "${S}/boxes/dreamtwo.png" ]; then
        cp -f "${S}/boxes/dreamtwo.png" "${S}/boxes/dreamtwo-aio.png"
    elif [ "${MACHINE}" = "dreamone-aio" ] && [ -f "${S}/boxes/dreamone.png" ]; then
        cp -f "${S}/boxes/dreamone.png" "${S}/boxes/dreamone-aio.png"
    fi
}
