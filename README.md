# meta-gemini5

Gemini Project 5 (GP5) Yocto / OpenEmbedded layer for OE-Alliance 5.6 (OpenATV 7.6 / Python 3.13) supporting Dreambox Amlogic (`dreamone`, `dreamtwo`, `dreamone-aio`, `dreamtwo-aio`), ARM (`dm900`, `dm920`), and MIPS (`dm500hd`, `dm500hdv2`, `dm520`, `dm800se`, `dm800sev2`, `dm820`, `dm7020hd`, `dm7020hdv2`, `dm7080`, `dm8000`) receivers.

License: **GPL-2.0-only**

## Prerequisites

1. Clone OE-Alliance 5.6 and place `meta-gemini5` inside `build-enviroment`:

```bash
mkdir -p ~/oe-alliance && cd ~/oe-alliance
git clone -b 5.6 https://github.com/oe-alliance/build-enviroment.git
cd build-enviroment
git clone https://github.com/emanuel4you/meta-gemini5.git
```

2. Make sure `docker` is installed and your Linux user has permission to run `docker` (`build-gp5.sh` automatically builds the Ubuntu 22.04 `oea-builder` image from `meta-gemini5/Dockerfile` on first run).

## Quick Start (`build-gp5.sh`)

```bash
./meta-gemini5/build-gp5.sh --help
```

### Build Full Flash Images

```bash
./meta-gemini5/build-gp5.sh dreamtwo
./meta-gemini5/build-gp5.sh dreamtwo-aio
./meta-gemini5/build-gp5.sh dm920
```

### Build Bootable SD Card Images (Dreambox ONE / TWO)

```bash
./meta-gemini5/build-gp5.sh dreamtwo sd
./meta-gemini5/build-gp5.sh dreamone-aio sd
./meta-gemini5/build-gp5.sh dreamtwo openatv
./meta-gemini5/build-gp5.sh dreamtwo openatv-sd
```

> **Note:** SD card images include `flash-scripts-ext` (updates `kernel.bin` on the SD card FAT boot partition without touching internal eMMC flash) and `resizerootfs-sd` (automatically expands partition 2 to 100% on first boot via `/.resize_me`).

### Build or Clean Single Packages

```bash
./meta-gemini5/build-gp5.sh packages dreamtwo
./meta-gemini5/build-gp5.sh pkg dreamtwo gemininetcast
./meta-gemini5/build-gp5.sh clean dreamtwo geminilocale
./meta-gemini5/build-gp5.sh rebuild dreamtwo geminilocale
```

Output files in `tmp/deploy/images/<BOX>/`:

- Flash image: `gemini5-<BOX>-*_mmc.zip`
- SD card image: `gemini5-sd-<BOX>-*.sd.img.gz`
- Reference OpenATV images: `openatv-7.6.0-<BOX>-*_mmc.zip` / `openatv-sd-<BOX>-*.sd.img.gz`

## Included GP5 Core (`packagegroup-gemini5`)

- `geminilocale`: GP5 localization & branding
- `geminicomm`: GP5 core library & daemon
- `geminibluepanel`: BluePanel main menu
- `geminiqbutton`: Quickbutton configuration
- `geminiaddonmanager`: Addon & feed manager
- `geminicamswitch`: Softcam / CI manager
- `geminiwidgets`: Infobar, weather & spinner widgets
- `geminifilebrowser`: Dual-pane file browser & media tools
- `geminihwmanager`: Hardware & storage device manager
- `gemininetcast`: Streaming, EPG & hoster plugin
- `libgeminiplayer`: Native C++/GStreamer player backend
