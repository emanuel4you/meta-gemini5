#!/bin/sh
sync_osd_axis() {
    [ -e /sys/class/graphics/fb0/window_axis ] || return 0
    W=$(fbset 2>/dev/null | awk '/geometry/ {print $2}')
    H=$(fbset 2>/dev/null | awk '/geometry/ {print $3}')
    [ -n "$W" ] && [ -n "$H" ] || { W=1920; H=1080; }

    MODE=$(cat /sys/class/amhdmitx/amhdmitx0/disp_mode 2>/dev/null)
    [ -n "$MODE" ] && [ "$MODE" != "null" ] || MODE=$(cat /sys/class/display/mode 2>/dev/null)
    case "$MODE" in
        2160*) AXIS="0 0 3839 2159" ;;
        1080*) AXIS="0 0 1919 1079" ;;
        720*)  AXIS="0 0 1279 719" ;;
        576*)  AXIS="0 0 719 575" ;;
        480*)  AXIS="0 0 719 479" ;;
        *)     AXIS="0 0 1919 1079" ;;
    esac

    echo "0 0 $((W-1)) $((H-1))" > /sys/class/graphics/fb0/free_scale_axis 2>/dev/null || true
    echo "$AXIS" > /sys/class/graphics/fb0/window_axis 2>/dev/null || true
    echo 0x10001 > /sys/class/graphics/fb0/free_scale 2>/dev/null || true
}

case "$1" in
    start|restart|reload)
        sync_osd_axis
        (
            LAST=""
            while true; do
                W=$(fbset 2>/dev/null | awk '/geometry/ {print $2}')
                H=$(fbset 2>/dev/null | awk '/geometry/ {print $3}')
                MODE=$(cat /sys/class/amhdmitx/amhdmitx0/disp_mode 2>/dev/null)
                CUR="${W}x${H}@${MODE}"
                if [ -n "$CUR" ] && [ "$CUR" != "$LAST" ]; then
                    LAST="$CUR"
                    sync_osd_axis
                fi
                sleep 2
            done
        ) >/dev/null 2>&1 &
        ;;
esac
exit 0
