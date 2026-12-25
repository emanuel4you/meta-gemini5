do_compile:prepend() {
    if [ "${MACHINE}" = "dreamtwo-aio" ] || [ "${MACHINE}" = "dreamone-aio" ]; then
        find ${UNPACKDIR} -name compat.h -exec sed -i 's/KERNEL_VERSION(4, 9, 224)/KERNEL_VERSION(4, 9, 269)/g' {} +
    fi
}
