do_compile:prepend:dreamtwo-aio() {
    sed -i 's/KERNEL_VERSION(4, 9, 224)/KERNEL_VERSION(4, 9, 269)/g' ${S}/compat/compat.h
}

do_compile:prepend:dreamone-aio() {
    sed -i 's/KERNEL_VERSION(4, 9, 224)/KERNEL_VERSION(4, 9, 269)/g' ${S}/compat/compat.h
}
