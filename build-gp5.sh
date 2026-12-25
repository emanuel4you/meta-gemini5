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

# Language detection: German if system locale is de_*, English by default (override via GP5_LANG=en|de)
if [ -n "${GP5_LANG:-}" ]; then
    UI_LANG="$GP5_LANG"
elif [[ "${LC_ALL:-${LANG:-}}" == de_* ]]; then
    UI_LANG="de"
else
    UI_LANG="en"
fi

MESON64_MACHINES=("dreamtwo" "dreamtwo-aio" "dreamone" "dreamone-aio")
ARM_MACHINES=("dm920" "dm900")
MIPS_MACHINES=("dm7080" "dm820" "dm520" "dm7020hd" "dm7020hdv2" "dm800se" "dm800sev2" "dm500hd" "dm500hdv2" "dm8000")
ALL_MACHINES=("${MESON64_MACHINES[@]}" "${ARM_MACHINES[@]}" "${MIPS_MACHINES[@]}")

show_help() {
    if [ "$UI_LANG" = "de" ]; then
        cat << 'HELP'
====================================================================
  Gemini Project 5 (GP5) - Build-Skript (GPL-2.0)
====================================================================
Verwendung:
  ./build-gp5.sh                     Interaktives Auswahlmenue starten
  ./build-gp5.sh -h | --help         Diese Hilfe anzeigen
  ./build-gp5.sh --list              Alle unterstuetzten Boxen auflisten

Direkt-Aufrufe (CLI):
  ./build-gp5.sh <BOX>               Flash-Image (gemini5-image) fuer <BOX> bauen
  ./build-gp5.sh <BOX> sd            SD-Card-Image (.sd.img.gz, nur One/Two) bauen
  ./build-gp5.sh <BOX> all           Flash + SD-Image (nur One/Two) bauen
  ./build-gp5.sh <BOX> openatv       Reines OpenATV-Flash-Image bauen
  ./build-gp5.sh <BOX> openatv-sd    Reines OpenATV-SD-Card-Image (nur One/Two) bauen
  ./build-gp5.sh <BOX> <TARGET>      Beliebiges BitBake-Target bauen (z.B. packagegroup-gemini5)
  ./build-gp5.sh packages [BOX]      Nur den GP5-Kern (packagegroup-gemini5) bauen
  ./build-gp5.sh pkg <BOX> <PAKET>   Einzelnes Paket bauen (z.B. geminilocale)
  ./build-gp5.sh clean <BOX> <PAKET> Paket saeubern (cleansstate)
  ./build-gp5.sh cleanall <BOX> <P>  Paket inkl. Downloads saeubern (cleanall)
  ./build-gp5.sh rebuild <BOX> <P>   Paket saeubern (cleansstate) + neu bauen
  ./build-gp5.sh bb <BOX> "<ARGS>"   Beliebigen BitBake-Befehl ausfuehren
  ./build-gp5.sh all-meson64         Alle 8 Images fuer One / Two / One-AIO / Two-AIO bauen
  ./build-gp5.sh shell [BOX]         Interaktive Container-Shell im Build-Ordner oeffnen

Unterstuetzte Dreambox-Modelle:
  Amlogic (ARM64 + SD):  dreamtwo, dreamtwo-aio, dreamone, dreamone-aio
  ARM (armhf):           dm920, dm900
  MIPS (mips32el):       dm7080, dm820, dm520, dm7020hd, dm7020hdv2,
                         dm800se, dm800sev2, dm500hd, dm500hdv2, dm8000

Beispiele:
  ./build-gp5.sh dreamtwo            -> Flash-Image fuer Dreambox TWO
  ./build-gp5.sh dreamtwo sd         -> Bootfaehiges SD-Card-Image fuer Dreambox TWO
  ./build-gp5.sh dm920               -> Flash-Image fuer Dreambox DM920
  ./build-gp5.sh packages dreamtwo   -> Nur GP5-Plugins als .ipk bauen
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
  ./build-gp5.sh --list              List all supported Dreambox models

Direct CLI commands:
  ./build-gp5.sh <BOX>               Build flash image (gemini5-image) for <BOX>
  ./build-gp5.sh <BOX> sd            Build bootable SD card image (.sd.img.gz, One/Two only)
  ./build-gp5.sh <BOX> all           Build both flash + SD card image (One/Two only)
  ./build-gp5.sh <BOX> openatv       Build pure OpenATV flash image
  ./build-gp5.sh <BOX> openatv-sd    Build pure OpenATV SD card image (One/Two only)
  ./build-gp5.sh <BOX> <TARGET>      Build any BitBake target (e.g. packagegroup-gemini5)
  ./build-gp5.sh packages [BOX]      Build GP5 core packages only (packagegroup-gemini5)
  ./build-gp5.sh pkg <BOX> <PKG>     Build a single recipe/package (e.g. geminilocale)
  ./build-gp5.sh clean <BOX> <PKG>   Clean package state & cache (cleansstate)
  ./build-gp5.sh cleanall <BOX> <P>  Clean package state + downloads (cleanall)
  ./build-gp5.sh rebuild <BOX> <P>   Clean (cleansstate) and rebuild a single package
  ./build-gp5.sh bb <BOX> "<ARGS>"   Run arbitrary bitbake arguments
  ./build-gp5.sh all-meson64         Build all 8 images for One / Two / One-AIO / Two-AIO
  ./build-gp5.sh shell [BOX]         Open an interactive container shell in build dir

Supported Dreambox models:
  Amlogic (ARM64 + SD):  dreamtwo, dreamtwo-aio, dreamone, dreamone-aio
  ARM (armhf):           dm920, dm900
  MIPS (mips32el):       dm7080, dm820, dm520, dm7020hd, dm7020hdv2,
                         dm800se, dm800sev2, dm500hd, dm500hdv2, dm8000

Examples:
  ./build-gp5.sh dreamtwo            -> Flash image for Dreambox TWO
  ./build-gp5.sh dreamtwo sd         -> Bootable SD card image for Dreambox TWO
  ./build-gp5.sh dm920               -> Flash image for Dreambox DM920
  ./build-gp5.sh packages dreamtwo   -> Build GP5 plugins as .ipk packages only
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
            -t "$IMAGE_NAME" "$(dirname "$ENV_DIR")"
    fi
}

run_build() {
    local machine="$1"
    local target="$2"

    if [[ "$target" == *-image-sd ]] && ! is_meson64 "$machine"; then
        if [ "$UI_LANG" = "de" ]; then
            echo "FEHLER: SD-Card-Images (gemini5-image-sd) werden nur fuer dreamone / dreamtwo (-aio) unterstuetzt!"
        else
            echo "ERROR: SD card images (gemini5-image-sd) are only supported for dreamone / dreamtwo (-aio)!"
        fi
        exit 1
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
        echo ">>> Alle 8 Meson64-Images (One/Two Normal & AIO) wurden erfolgreich gebaut!"
    else
        echo ">>> All 8 Meson64 images (One/Two Normal & AIO) built successfully!"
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
        echo "  3) Dreambox TWO  - AIO    (4.9.269) - Flash-Image"
        echo "  4) Dreambox TWO  - AIO    (4.9.269) - SD-Card (.img)"
        echo "  5) Dreambox ONE  - Normal (4.9.113) - Flash-Image"
        echo "  6) Dreambox ONE  - Normal (4.9.113) - SD-Card (.img)"
        echo "  7) Dreambox ONE  - AIO    (4.9.269) - Flash-Image"
        echo "  8) Dreambox ONE  - AIO    (4.9.269) - SD-Card (.img)"
        echo "  9) ALLE 8 Meson64-Images (One/Two Normal & AIO) bauen"
        echo " 10) Andere Dreambox waehlen (dm920, dm900, dm7080, dm820, dm520, ...)"
        echo " 11) Nur GP5-Kern bauen (packagegroup-gemini5)"
        echo " 12) Hilfe anzeigen (--help)"
        echo "  0) Interaktive Container-Shell oeffnen"
        echo "===================================================="
        read -rp "Auswahl [0-12]: " choice
    else
        echo "   Gemini Project 5 - Build Menu (OE-Alliance)      "
        echo "===================================================="
        echo "  1) Dreambox TWO  - Normal (4.9.113) - Flash Image"
        echo "  2) Dreambox TWO  - Normal (4.9.113) - SD Card (.img)"
        echo "  3) Dreambox TWO  - AIO    (4.9.269) - Flash Image"
        echo "  4) Dreambox TWO  - AIO    (4.9.269) - SD Card (.img)"
        echo "  5) Dreambox ONE  - Normal (4.9.113) - Flash Image"
        echo "  6) Dreambox ONE  - Normal (4.9.113) - SD Card (.img)"
        echo "  7) Dreambox ONE  - AIO    (4.9.269) - Flash Image"
        echo "  8) Dreambox ONE  - AIO    (4.9.269) - SD Card (.img)"
        echo "  9) Build ALL 8 Meson64 images (One/Two Normal & AIO)"
        echo " 10) Select another Dreambox (dm920, dm900, dm7080, dm820, dm520, ...)"
        echo " 11) Build GP5 core packages only (packagegroup-gemini5)"
        echo " 12) Show help (--help)"
        echo "  0) Open interactive container shell"
        echo "===================================================="
        read -rp "Select [0-12]: " choice
    fi
    case "$choice" in
        1)  ensure_docker; run_build "dreamtwo"     "gemini5-image" ;;
        2)  ensure_docker; run_build "dreamtwo"     "gemini5-image-sd" ;;
        3)  ensure_docker; run_build "dreamtwo-aio" "gemini5-image" ;;
        4)  ensure_docker; run_build "dreamtwo-aio" "gemini5-image-sd" ;;
        5)  ensure_docker; run_build "dreamone"     "gemini5-image" ;;
        6)  ensure_docker; run_build "dreamone"     "gemini5-image-sd" ;;
        7)  ensure_docker; run_build "dreamone-aio" "gemini5-image" ;;
        8)  ensure_docker; run_build "dreamone-aio" "gemini5-image-sd" ;;
        9)  ensure_docker; build_all_meson64 ;;
        10) select_legacy_box ;;
        11) ensure_docker; run_build "${MACHINE:-dreamtwo}" "packagegroup-gemini5" ;;
        12) show_help ;;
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
            printf "Unterstuetzte Boxen:\n  %s\n" "${ALL_MACHINES[*]}"
        else
            printf "Supported boxes:\n  %s\n" "${ALL_MACHINES[*]}"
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
        ARG2="${2:-gemini5-image}"
        ensure_docker
        case "$ARG2" in
            flash|image)
                run_build "$BOX" "gemini5-image"
                ;;
            sd|sdcard)
                run_build "$BOX" "gemini5-image-sd"
                ;;
            all)
                run_build "$BOX" "gemini5-image"
                run_build "$BOX" "gemini5-image-sd"
                ;;
            openatv)
                run_build "$BOX" "openatv-image"
                ;;
            openatv-sd)
                run_build "$BOX" "openatv-image-sd"
                ;;
            *)
                run_build "$BOX" "$ARG2"
                ;;
        esac
        ;;
esac
