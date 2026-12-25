do_configure:append:dreamtwo-aio() {
    sed -i 's/KERNEL_VERSION(5, 4, 5)/KERNEL_VERSION(4, 9, 269)/g' ${S}/src/compat/compat.h
}

do_configure:append:dreamone-aio() {
    sed -i 's/KERNEL_VERSION(5, 4, 5)/KERNEL_VERSION(4, 9, 269)/g' ${S}/src/compat/compat.h
}
