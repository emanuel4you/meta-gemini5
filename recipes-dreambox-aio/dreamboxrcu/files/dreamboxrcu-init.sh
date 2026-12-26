#!/bin/sh
case "$1" in
  start)
    python3 -c '
import ctypes, os
if os.path.exists("/usr/lib/libdreamble.so") and os.path.exists("/dev/ble"):
    lib = ctypes.CDLL("/usr/lib/libdreamble.so")
    lib.dreamble_query.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t]
    lib.dreamble_query.restype = ctypes.c_int
    lib.dreamble_connect.argtypes = [ctypes.c_char_p, ctypes.c_int]
    lib.dreamble_connect.restype = ctypes.c_int
    buf = ctypes.create_string_buffer(2048)
    lib.dreamble_query(0, buf, len(buf))
    for line in buf.value.decode("utf-8", errors="ignore").splitlines():
        if line.startswith("DEV|"):
            mac = line.split("|")[1]
            lib.dreamble_connect(mac.encode("utf-8"), 1)
' >/dev/null 2>&1 &
    ;;
esac
exit 0
