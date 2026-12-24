SUMMARY = "Gemini Project 5 Flash Image"
LICENSE = "GPL-2.0-only"

require recipes-distros/openatv/image/openatv-image.bb

IMAGE_INSTALL += " \
    packagegroup-gemini5 \
"

IMAGE_BASENAME:pn-gemini5-image = "gemini5-${MACHINE}"
IMAGE_NAME:pn-gemini5-image = "gemini5-${MACHINE}-${DATE}"
