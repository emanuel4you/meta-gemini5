do_compile:prepend() {
    if [ "${MACHINE}" = "dreamtwo-aio" ] || [ "${MACHINE}" = "dreamone-aio" ]; then
        find ${UNPACKDIR} -name compat.h -exec sed -i 's|^#define ipv6_dst_lookup_flow(a, b, c, d).*|/* ipv6_dst_lookup_flow already in 4.9.269 AIO kernel */|g' {} +
    fi
}
