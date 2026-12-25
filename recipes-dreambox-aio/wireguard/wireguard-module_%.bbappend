do_compile:prepend:dreamtwo-aio() {
    find ${UNPACKDIR} -name compat.h -exec sed -i 's/KERNEL_VERSION(4, 9, 224)/KERNEL_VERSION(4, 9, 269)/g' {} +
}

do_compile:prepend:dreamone-aio() {
    find ${UNPACKDIR} -name compat.h -exec sed -i 's/KERNEL_VERSION(4, 9, 224)/KERNEL_VERSION(4, 9, 269)/g' {} +
}
