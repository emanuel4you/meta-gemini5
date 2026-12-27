#!/bin/sh
sync_osd_axis() {
    [ -e /sys/class/graphics/fb0/window_axis ] || return 0
    W=$(fbset 2>/dev/null | awk '/geometry/ {print $2}')
    H=$(fbset 2>/dev/null | awk '/geometry/ {print $3}')
    [ -n "$W" ] && [ -n "$H" ] || { W=1280; H=720; }

    MODE=$(cat /sys/class/display/mode 2>/dev/null)
    [ -n "$MODE" ] && [ "$MODE" != "null" ] || MODE=$(cat /sys/class/amhdmitx/amhdmitx0/disp_mode 2>/dev/null)
    case "$MODE" in
        2160*) AXIS="0 0 3839 2159" ;;
        1080*) AXIS="0 0 1919 1079" ;;
        720*)  AXIS="0 0 1279 719" ;;
        576*)  AXIS="0 0 719 575" ;;
        480*)  AXIS="0 0 719 479" ;;
        *)     AXIS="0 0 1919 1079" ;;
    esac

    WANT_FREE="0 0 $((W-1)) $((H-1))"
    CUR_WIN=$(cat /sys/class/graphics/fb0/window_axis 2>/dev/null)
    if [ "$WANT_FREE" = "$AXIS" ]; then
        if [ "$CUR_WIN" != "$AXIS" ]; then
            echo 0 > /sys/class/graphics/fb0/free_scale 2>/dev/null || true
            echo "$AXIS" > /sys/class/graphics/fb0/window_axis 2>/dev/null || true
        fi
    else
        CUR_FREE=$(cat /sys/class/graphics/fb0/free_scale_axis 2>/dev/null)
        if [ "$CUR_FREE" != "$WANT_FREE" ] || [ "$CUR_WIN" != "$AXIS" ]; then
            echo "$WANT_FREE" > /sys/class/graphics/fb0/free_scale_axis 2>/dev/null || true
            echo "$AXIS" > /sys/class/graphics/fb0/window_axis 2>/dev/null || true
            echo 0x10001 > /sys/class/graphics/fb0/free_scale 2>/dev/null || true
        fi
    fi
}

case "$1" in
    start|restart|reload)
        sync_osd_axis
        (
            while true; do
                sync_osd_axis
                sleep 1
            done
        ) >/dev/null 2>&1 &
        ;;
esac
exit 0
