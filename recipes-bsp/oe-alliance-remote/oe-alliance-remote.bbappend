do_install:prepend:dreamaio() {
    if [ -f "${S}/boxes/dreamtwo.png" ]; then
        cp -f "${S}/boxes/dreamtwo.png" "${S}/boxes/dreamaio.png"
    fi
}
