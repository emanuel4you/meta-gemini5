#!/usr/bin/env bash
#
# Gemini Project 5 (GP5) - OE-Alliance Docker Build Helper
# Copyright (C) 2026 Gemini Team / Emanuel Strobel
# SPDX-License-Identifier: GPL-2.0-only
#

set -euo pipefail

META_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$(dirname "$META_DIR")/Makefile" ] && [ -d "$(dirname "$META_DIR")/bitbake" ]; then
    ENV_DIR="$(dirname "$META_DIR")"
elif [ -f "$HOME/oe-alliance/build-enviroment/Makefile" ]; then
    ENV_DIR="$HOME/oe-alliance/build-enviroment"
else
    ENV_DIR="$(dirname "$META_DIR")"
fi
IMAGE_NAME="oea-builder"
HOST_USER="$(id -un)"
DISTRO="${DISTRO:-openatv}"
DISTRO_TYPE="${DISTRO_TYPE:-release}"
GP5_THREADS="${GP5_THREADS:-4}"

if [ -n "${GP5_LANG:-}" ]; then
    UI_LANG="$GP5_LANG"
elif [[ "${LC_ALL:-${LANG:-}}" == de_* ]]; then
    UI_LANG="de"
else
    UI_LANG="en"
fi

MESON64_MACHINES=("dreamtwo" "dreamaio" "dreamone" "dreamtv" "dreamplay")
DREAMOS_NEXT_MACHINES=("android-arm64" "dreamtv" "dreamplay" "gemini5-raspberrypi2" "gemini5-raspberrypi3-64" "gemini5-raspberrypi4-64" "gemini5-raspberrypi5" "gemini5-raspberrypi0-2w-64")
ARM_MACHINES=("dm920" "dm900")
MIPS_MACHINES=("dm7080" "dm820" "dm520" "dm7020hd" "dm7020hdv2" "dm800se" "dm800sev2" "dm500hd" "dm500hdv2" "dm8000")
ALL_MACHINES=("${MESON64_MACHINES[@]}" "${DREAMOS_NEXT_MACHINES[@]}" "${ARM_MACHINES[@]}" "${MIPS_MACHINES[@]}")

show_help() {
    if [ "$UI_LANG" = "de" ]; then
        cat << 'HELP'
====================================================================
  Gemini Project 5 (GP5) - Build-Skript (GPL-2.0)
====================================================================
Verwendung:
  ./build-gp5.sh                     Interaktives Auswahlmenue starten
  ./build-gp5.sh -h | --help         Diese Hilfe anzeigen
  ./build-gp5.sh --list              Alle unterstuetzten Geraete auflisten

Direkt-Aufrufe (CLI):
  ./build-gp5.sh <BOX>               Gemini5-Image (oder Gemini5-APK bei android-arm64) bauen
  ./build-gp5.sh <BOX> sd            SD-Card-Image (.sd.img.gz, nur One/Two/AIO) bauen
  ./build-gp5.sh <BOX> all           Flash + SD-Image (nur One/Two/AIO) bauen
  ./build-gp5.sh <BOX> openatv       Reines OpenATV-Image (oder OpenATV-APK bei android-arm64) bauen
  ./build-gp5.sh <BOX> openatv-sd    Reines OpenATV-SD-Card-Image (nur One/Two/AIO) bauen
  ./build-gp5.sh <BOX> <TARGET>      Beliebiges BitBake-Target bauen (z.B. packagegroup-gemini5)
  ./build-gp5.sh packages [BOX]      Nur den GP5-Kern (packagegroup-gemini5) bauen
  ./build-gp5.sh pkg <BOX> <PAKET>   Einzelnes Paket bauen (z.B. geminilocale)
  ./build-gp5.sh clean <BOX> <PAKET> Paket saeubern (cleansstate)
  ./build-gp5.sh cleanall <BOX> <P>  Paket inkl. Downloads saeubern (cleanall)
  ./build-gp5.sh rebuild <BOX> <P>   Paket saeubern (cleansstate) + neu bauen
  ./build-gp5.sh bb <BOX> "<ARGS>"   Beliebigen BitBake-Befehl ausfuehren
  ./build-gp5.sh all-meson64         Alle Images fuer One / Two / AIO bauen
  ./build-gp5.sh shell [BOX]         Interaktive Container-Shell im Build-Ordner oeffnen

Unterstuetzte Geraete (ipk + sysvinit):
  Amlogic (ARM64 + SD):  dreamtwo, dreamaio, dreamone
  ARM (armhf):           dm920, dm900
  MIPS (mips32el):       dm7080, dm820, dm520, dm7020hd, dm7020hdv2,
                         dm800se, dm800sev2, dm500hd, dm500hdv2, dm8000

Neue Plattformen (.deb + systemd):
  Android APK (ARM64):   android-arm64 (Standard: Gemini5 APK | 'openatv': OpenATV APK)
  Amlogic S905X2/X3:     dreamtv (DreamTV UltraHD), dreamplay (Dreambox Play)
  Raspberry Pi (alle):   gemini5-raspberrypi2, gemini5-raspberrypi3-64,
                         gemini5-raspberrypi4-64, gemini5-raspberrypi5,
                         gemini5-raspberrypi0-2w-64

Beispiele:
  ./build-gp5.sh dreamtwo                  -> Flash-Image fuer Dreambox TWO
  ./build-gp5.sh android-arm64             -> Gemini5 Android APK bauen
  ./build-gp5.sh android-arm64 openatv     -> Reines OpenATV Android APK bauen
  ./build-gp5.sh dreamtv                   -> Gemini5 Image (.deb/systemd) fuer DreamTV UltraHD
  ./build-gp5.sh dreamtv openatv           -> Reines OpenATV Image fuer DreamTV UltraHD
  ./build-gp5.sh dreamplay                 -> Gemini5 Image (.deb/systemd) fuer Dreambox Play
  ./build-gp5.sh gemini5-raspberrypi4-64   -> Gemini5 Image (.deb/systemd) fuer Raspberry Pi 4
====================================================================
HELP
    else
        cat << 'HELP'
====================================================================
  Gemini Project 5 (GP5) - Build Script (GPL-2.0)
====================================================================
Usage:
  ./build-gp5.sh                     Launch interactive selection menu
  ./build-gp5.sh -h | --help         Show this help message
  ./build-gp5.sh --list              List all supported targets

Direct CLI commands:
  ./build-gp5.sh <BOX>               Build Gemini5 image (or Gemini5 APK for android-arm64)
  ./build-gp5.sh <BOX> sd            Build bootable SD card image (.sd.img.gz, One/Two/AIO only)
  ./build-gp5.sh <BOX> all           Build both flash + SD card image (One/Two/AIO only)
  ./build-gp5.sh <BOX> openatv       Build pure OpenATV image (or OpenATV APK for android-arm64)
  ./build-gp5.sh <BOX> openatv-sd    Build pure OpenATV SD card image (One/Two/AIO only)
  ./build-gp5.sh <BOX> <TARGET>      Build any BitBake target (e.g. packagegroup-gemini5)
  ./build-gp5.sh packages [BOX]      Build GP5 core packages only (packagegroup-gemini5)
  ./build-gp5.sh pkg <BOX> <PKG>     Build a single recipe/package (e.g. geminilocale)
  ./build-gp5.sh clean <BOX> <PKG>   Clean package state & cache (cleansstate)
  ./build-gp5.sh cleanall <BOX> <P>  Clean package state + downloads (cleanall)
  ./build-gp5.sh rebuild <BOX> <P>   Clean (cleansstate) and rebuild a single package
  ./build-gp5.sh bb <BOX> "<ARGS>"   Run arbitrary bitbake arguments
  ./build-gp5.sh all-meson64         Build all images for One / Two / AIO
  ./build-gp5.sh shell [BOX]         Open an interactive container shell in build dir

Supported Dreambox models (ipk + sysvinit):
  Amlogic (ARM64 + SD):  dreamtwo, dreamaio, dreamone
  ARM (armhf):           dm920, dm900
  MIPS (mips32el):       dm7080, dm820, dm520, dm7020hd, dm7020hdv2,
                         dm800se, dm800sev2, dm500hd, dm500hdv2, dm8000

New Platforms (.deb + systemd):
  Android APK (ARM64):   android-arm64 (default: Gemini5 APK | 'openatv': OpenATV APK)
  Amlogic S905X2/X3:     dreamtv (DreamTV UltraHD), dreamplay (Dreambox Play)
  Raspberry Pi (all):    gemini5-raspberrypi2, gemini5-raspberrypi3-64,
                         gemini5-raspberrypi4-64, gemini5-raspberrypi5,
                         gemini5-raspberrypi0-2w-64

Examples:
  ./build-gp5.sh dreamtwo                  -> Flash image for Dreambox TWO
  ./build-gp5.sh android-arm64             -> Build Gemini5 Android APK
  ./build-gp5.sh android-arm64 openatv     -> Build pure OpenATV Android APK
  ./build-gp5.sh dreamtv                   -> Gemini5 image (.deb/systemd) for DreamTV UltraHD
  ./build-gp5.sh dreamtv openatv           -> Pure OpenATV image for DreamTV UltraHD
  ./build-gp5.sh dreamplay                 -> Gemini5 image (.deb/systemd) for Dreambox Play
  ./build-gp5.sh gemini5-raspberrypi4-64   -> Gemini5 image (.deb/systemd) for Raspberry Pi 4
====================================================================
HELP
    fi
}

is_meson64() {
    local m="$1"
    for x in "${MESON64_MACHINES[@]}"; do
        [ "$x" = "$m" ] && return 0
    done
    return 1
}

ensure_docker() {
    if ! docker image inspect "$IMAGE_NAME" >/dev/null 2>&1; then
        if [ "$UI_LANG" = "de" ]; then
            echo ">>> Baue Docker-Image '$IMAGE_NAME'..."
        else
            echo ">>> Building Docker image '$IMAGE_NAME'..."
        fi
        docker build \
            --build-arg USER_NAME="$HOST_USER" \
            --build-arg UID="$(id -u)" \
            --build-arg GID="$(id -g)" \
            -t "$IMAGE_NAME" "$META_DIR"
    fi
}

run_build() {
    local machine="$1"
    local target="$2"

    if [[ "$target" == *-image-sd ]] && ! is_meson64 "$machine"; then
        if [ "$UI_LANG" = "de" ]; then
            echo "FEHLER: SD-Card-Images (gemini5-image-sd) werden nur fuer dreamone / dreamtwo / dreamaio unterstuetzt!"
        else
            echo "ERROR: SD card images (gemini5-image-sd) are only supported for dreamone / dreamtwo / dreamaio!"
        fi
        exit 1
    fi

    local extra_mounts=()
    if [ -d "/opt/android-sdk" ]; then
        extra_mounts+=("-v" "/opt/android-sdk:/opt/android-sdk:ro")
    fi

    echo "================================================================="
    if [ "$UI_LANG" = "de" ]; then
        echo ">>> Starte Build: MACHINE=$machine | TARGET=$target"
    else
        echo ">>> Starting build: MACHINE=$machine | TARGET=$target"
    fi
    echo "================================================================="
    docker run --rm \
        -v "$ENV_DIR:/home/$HOST_USER/oe-alliance/build-enviroment" \
        "${extra_mounts[@]}" \
        "$IMAGE_NAME" bash -c "
            set -e
            export GIT_HTTP_VERSION=HTTP/1.1
            git config --global http.version HTTP/1.1
            git config --global http.postBuffer 524288000
            BUILD_DIR=\"builds/$DISTRO/$DISTRO_TYPE/$machine\"
            if [ ! -f \"\$BUILD_DIR/env.source\" ]; then
                echo \">>> Initializing build directory for \$machine...\"
                MACHINE=$machine DISTRO=$DISTRO DISTRO_TYPE=$DISTRO_TYPE make init
            fi
            cd \"\$BUILD_DIR\"
            source env.source
            grep -q \"meta-gemini5\" conf/bblayers.conf || bitbake-layers add-layer \"/home/$HOST_USER/oe-alliance/build-enviroment/meta-gemini5\"
            if [[ \"\$machine\" == gemini5-raspberrypi* ]] && [ -d \"/home/$HOST_USER/oe-alliance/build-enviroment/meta-raspberrypi\" ]; then
                grep -q \"meta-raspberrypi\" conf/bblayers.conf || bitbake-layers add-layer \"/home/$HOST_USER/oe-alliance/build-enviroment/meta-raspberrypi\"
            fi
            grep -q \"^BB_NUMBER_THREADS\" conf/local.conf || echo \"BB_NUMBER_THREADS = \\\"$GP5_THREADS\\\"\" >> conf/local.conf
            grep -q \"^PARALLEL_MAKE\" conf/local.conf || echo \"PARALLEL_MAKE = \\\"-j $GP5_THREADS\\\"\" >> conf/local.conf
            bitbake $target
        "

    if [[ "$target" == *-image-sd ]]; then
        rm -f "$ENV_DIR/builds/$DISTRO/$DISTRO_TYPE/$machine/tmp/deploy/images/$machine/gemini5-sd-${machine}-"*_mmc.zip
        rm -f "$ENV_DIR/builds/$DISTRO/$DISTRO_TYPE/$machine/tmp/deploy/images/$machine/openatv-sd-${machine}-"*_mmc.zip
    fi

    if [ "$UI_LANG" = "de" ]; then
        echo ">>> Fertig! Deploy-Ordner: $ENV_DIR/builds/$DISTRO/$DISTRO_TYPE/$machine/tmp/deploy/images/$machine/"
    else
        echo ">>> Done! Deploy directory: $ENV_DIR/builds/$DISTRO/$DISTRO_TYPE/$machine/tmp/deploy/images/$machine/"
    fi
}

build_all_meson64() {
    for m in "${MESON64_MACHINES[@]}"; do
        run_build "$m" "gemini5-image"
        run_build "$m" "gemini5-image-sd"
    done
    if [ "$UI_LANG" = "de" ]; then
        echo ">>> Alle Meson64-Images (One/Two/AIO) wurden erfolgreich gebaut!"
    else
        echo ">>> All Meson64 images (One/Two/AIO) built successfully!"
    fi
}

select_new_platform() {
    echo "----------------------------------------------------"
    if [ "$UI_LANG" = "de" ]; then
        echo "  Neue Plattformen (.deb + systemd)                 "
    else
        echo "  New Platforms (.deb + systemd)                    "
    fi
    echo "----------------------------------------------------"
    local i=1
    for b in "${DREAMOS_NEXT_MACHINES[@]}"; do
        printf "  %2d) %s\n" "$i" "$b"
        i=$((i + 1))
    done
    if [ "$UI_LANG" = "de" ]; then
        echo "   0) Abbrechen"
        echo "----------------------------------------------------"
        read -rp "Plattform waehlen [0-${#DREAMOS_NEXT_MACHINES[@]}]: " pchoice
    else
        echo "   0) Cancel"
        echo "----------------------------------------------------"
        read -rp "Select platform [0-${#DREAMOS_NEXT_MACHINES[@]}]: " pchoice
    fi
    if [ "$pchoice" = "0" ]; then
        exit 0
    elif [ "$pchoice" -ge 1 ] && [ "$pchoice" -le "${#DREAMOS_NEXT_MACHINES[@]}" ] 2>/dev/null; then
        local chosen="${DREAMOS_NEXT_MACHINES[$((pchoice - 1))]}"
        if [ "$UI_LANG" = "de" ]; then
            read -rp "Variante: [1] Gemini5 (Standard) oder [2] Reines OpenATV [1/2]: " vchoice
        else
            read -rp "Variant: [1] Gemini5 (default) or [2] Pure OpenATV [1/2]: " vchoice
        fi
        ensure_docker
        if [ "$chosen" = "android-arm64" ]; then
            [ "$vchoice" = "2" ] && run_build "$chosen" "openatv-android-apk" || run_build "$chosen" "gemini5-android-apk"
        elif [[ "$chosen" == gemini5-raspberrypi* ]]; then
            [ "$vchoice" = "2" ] && run_build "$chosen" "openatv-image" || run_build "$chosen" "gemini5-image"
        else
            if [ "$UI_LANG" = "de" ]; then
                read -rp "Image-Typ: [1] Flash-Image oder [2] SD-Card (.img) [1/2]: " ichoice
            else
                read -rp "Image type: [1] Flash image or [2] SD Card (.img) [1/2]: " ichoice
            fi
            if [ "$ichoice" = "2" ]; then
                [ "$vchoice" = "2" ] && run_build "$chosen" "openatv-image-sd" || run_build "$chosen" "gemini5-image-sd"
            else
                [ "$vchoice" = "2" ] && run_build "$chosen" "openatv-image" || run_build "$chosen" "gemini5-image"
            fi
        fi
    else
        [ "$UI_LANG" = "de" ] && echo "Ungueltige Auswahl." || echo "Invalid selection."
        exit 1
    fi
}

select_legacy_box() {
    echo "----------------------------------------------------"
    if [ "$UI_LANG" = "de" ]; then
        echo "  Weitere Dreambox-Modelle (ARM & MIPS)             "
    else
        echo "  Other Dreambox Models (ARM & MIPS)                "
    fi
    echo "----------------------------------------------------"
    local i=1
    local box_list=("${ARM_MACHINES[@]}" "${MIPS_MACHINES[@]}")
    for b in "${box_list[@]}"; do
        printf "  %2d) %s (Flash-Image)\n" "$i" "$b"
        i=$((i + 1))
    done
    if [ "$UI_LANG" = "de" ]; then
        echo "   0) Abbrechen"
        echo "----------------------------------------------------"
        read -rp "Auswahl [0-${#box_list[@]}]: " bchoice
    else
        echo "   0) Cancel"
        echo "----------------------------------------------------"
        read -rp "Select [0-${#box_list[@]}]: " bchoice
    fi
    if [ "$bchoice" = "0" ]; then
        exit 0
    elif [ "$bchoice" -ge 1 ] && [ "$bchoice" -le "${#box_list[@]}" ] 2>/dev/null; then
        local chosen="${box_list[$((bchoice - 1))]}"
        ensure_docker
        run_build "$chosen" "gemini5-image"
    else
        [ "$UI_LANG" = "de" ] && echo "Ungueltige Auswahl." || echo "Invalid selection."
        exit 1
    fi
}

show_menu() {
    echo "===================================================="
    if [ "$UI_LANG" = "de" ]; then
        echo "   Gemini Project 5 - Build-Auswahl (OE-Alliance)   "
        echo "===================================================="
        echo "  1) Dreambox TWO  - Normal (4.9.113) - Flash-Image"
        echo "  2) Dreambox TWO  - Normal (4.9.113) - SD-Card (.img)"
        echo "  3) Dreambox AIO  - S922X  (4.9.269) - Flash-Image"
        echo "  4) Dreambox AIO  - S922X  (4.9.269) - SD-Card (.img)"
        echo "  5) Dreambox ONE  - Normal (4.9.113) - Flash-Image"
        echo "  6) Dreambox ONE  - Normal (4.9.113) - SD-Card (.img)"
        echo "  7) Android APK   - Gemini5 (ARM64 EGL/GL)"
        echo "  8) Android APK   - Reines OpenATV (ARM64 EGL/GL)"
        echo "  9) ALLE Meson64-Images (One/Two/AIO) bauen"
        echo " 10) Neue Plattformen (.deb + systemd: DreamTV, DreamPlay, Raspberry Pi)"
        echo " 11) Andere Dreambox waehlen (dm920, dm900, dm7080, dm820, dm520, ...)"
        echo " 12) Nur GP5-Kern bauen (packagegroup-gemini5)"
        echo " 13) Hilfe anzeigen (--help)"
        echo "  0) Interaktive Container-Shell oeffnen"
        echo "===================================================="
        read -rp "Auswahl [0-13]: " choice
    else
        echo "   Gemini Project 5 - Build Menu (OE-Alliance)      "
        echo "===================================================="
        echo "  1) Dreambox TWO  - Normal (4.9.113) - Flash Image"
        echo "  2) Dreambox TWO  - Normal (4.9.113) - SD Card (.img)"
        echo "  3) Dreambox AIO  - S922X  (4.9.269) - Flash Image"
        echo "  4) Dreambox AIO  - S922X  (4.9.269) - SD Card (.img)"
        echo "  5) Dreambox ONE  - Normal (4.9.113) - Flash Image"
        echo "  6) Dreambox ONE  - Normal (4.9.113) - SD Card (.img)"
        echo "  7) Android APK   - Gemini5 (ARM64 EGL/GL)"
        echo "  8) Android APK   - Pure OpenATV (ARM64 EGL/GL)"
        echo "  9) Build ALL Meson64 images (One/Two/AIO)"
        echo " 10) New Platforms (.deb + systemd: DreamTV, DreamPlay, Raspberry Pi)"
        echo " 11) Select another Dreambox (dm920, dm900, dm7080, dm820, dm520, ...)"
        echo " 12) Build GP5 core packages only (packagegroup-gemini5)"
        echo " 13) Show help (--help)"
        echo "  0) Open interactive container shell"
        echo "===================================================="
        read -rp "Select [0-13]: " choice
    fi
    case "$choice" in
        1)  ensure_docker; run_build "dreamtwo"      "gemini5-image" ;;
        2)  ensure_docker; run_build "dreamtwo"      "gemini5-image-sd" ;;
        3)  ensure_docker; run_build "dreamaio"      "gemini5-image" ;;
        4)  ensure_docker; run_build "dreamaio"      "gemini5-image-sd" ;;
        5)  ensure_docker; run_build "dreamone"      "gemini5-image" ;;
        6)  ensure_docker; run_build "dreamone"      "gemini5-image-sd" ;;
        7)  ensure_docker; run_build "android-arm64" "gemini5-android-apk" ;;
        8)  ensure_docker; run_build "android-arm64" "openatv-android-apk" ;;
        9)  ensure_docker; build_all_meson64 ;;
        10) select_new_platform ;;
        11) select_legacy_box ;;
        12) ensure_docker; run_build "${MACHINE:-dreamtwo}" "packagegroup-gemini5" ;;
        13) show_help ;;
        0)
            ensure_docker
            exec docker run -it --rm \
                -e MACHINE="${MACHINE:-dreamtwo}" \
                -e DISTRO="$DISTRO" \
                -e DISTRO_TYPE="$DISTRO_TYPE" \
                -v "$ENV_DIR:/home/$HOST_USER/oe-alliance/build-enviroment" \
                "$IMAGE_NAME" bash -c "export GIT_HTTP_VERSION=HTTP/1.1
            git config --global http.version HTTP/1.1
            git config --global http.postBuffer 524288000 && exec bash"
            ;;
        *) [ "$UI_LANG" = "de" ] && echo "Ungueltige Auswahl." || echo "Invalid selection."; exit 1 ;;
    esac
}

if [ $# -eq 0 ]; then
    show_menu
    exit 0
fi

case "$1" in
    -h|--help|help)
        show_help
        ;;
    --list|list)
        if [ "$UI_LANG" = "de" ]; then
            printf "Unterstuetzte Geraete:\n  %s\n" "${ALL_MACHINES[*]}"
        else
            printf "Supported targets:\n  %s\n" "${ALL_MACHINES[*]}"
        fi
        ;;
    all|all-meson64)
        ensure_docker
        build_all_meson64
        ;;
    packages)
        ensure_docker
        run_build "${2:-${MACHINE:-dreamtwo}}" "packagegroup-gemini5"
        ;;
    pkg)
        [ $# -lt 3 ] && { echo "Usage: ./build-gp5.sh pkg <BOX> <PACKAGE>"; exit 1; }
        ensure_docker
        run_build "$2" "$3"
        ;;
    clean)
        [ $# -lt 3 ] && { echo "Usage: ./build-gp5.sh clean <BOX> <PACKAGE>"; exit 1; }
        ensure_docker
        run_build "$2" "-c cleansstate $3"
        ;;
    cleanall)
        [ $# -lt 3 ] && { echo "Usage: ./build-gp5.sh cleanall <BOX> <PACKAGE>"; exit 1; }
        ensure_docker
        run_build "$2" "-c cleanall $3"
        ;;
    rebuild)
        [ $# -lt 3 ] && { echo "Usage: ./build-gp5.sh rebuild <BOX> <PACKAGE>"; exit 1; }
        ensure_docker
        run_build "$2" "-c cleansstate $3"
        run_build "$2" "$3"
        ;;
    bb)
        [ $# -lt 3 ] && { echo "Usage: ./build-gp5.sh bb <BOX> \"<BITBAKE_ARGS>\""; exit 1; }
        ensure_docker
        run_build "$2" "$3"
        ;;
    shell)
        M="${2:-${MACHINE:-dreamtwo}}"
        ensure_docker
        exec docker run -it --rm \
            -e MACHINE="$M" \
            -e DISTRO="$DISTRO" \
            -e DISTRO_TYPE="$DISTRO_TYPE" \
            -v "$ENV_DIR:/home/$HOST_USER/oe-alliance/build-enviroment" \
            "$IMAGE_NAME" bash -c "export GIT_HTTP_VERSION=HTTP/1.1
            git config --global http.version HTTP/1.1
            git config --global http.postBuffer 524288000 && exec bash"
        ;;
    *)
        BOX="$1"
        if [ "$BOX" = "android-arm64" ]; then
            ARG2="${2:-gemini5-android-apk}"
        else
            ARG2="${2:-gemini5-image}"
        fi
        ensure_docker
        case "$ARG2" in
            flash|image)
                [ "$BOX" = "android-arm64" ] && run_build "$BOX" "gemini5-android-apk" || run_build "$BOX" "gemini5-image"
                ;;
            sd|sdcard)
                if [[ "$BOX" == gemini5-raspberrypi* ]]; then
                    run_build "$BOX" "gemini5-image"
                else
                    run_build "$BOX" "gemini5-image-sd"
                fi
                ;;
            all)
                if [[ "$BOX" == gemini5-raspberrypi* ]]; then
                    run_build "$BOX" "gemini5-image"
                    run_build "$BOX" "openatv-image"
                else
                    run_build "$BOX" "gemini5-image"
                    run_build "$BOX" "gemini5-image-sd"
                fi
                ;;
            openatv)
                [ "$BOX" = "android-arm64" ] && run_build "$BOX" "openatv-android-apk" || run_build "$BOX" "openatv-image"
                ;;
            openatv-sd)
                if [[ "$BOX" == gemini5-raspberrypi* ]]; then
                    run_build "$BOX" "openatv-image"
                else
                    run_build "$BOX" "openatv-image-sd"
                fi
                ;;
            *)
                run_build "$BOX" "$ARG2"
                ;;
        esac
        ;;
esac
