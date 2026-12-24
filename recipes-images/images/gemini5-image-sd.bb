SUMMARY = "Gemini Project 5 Burnable SD-Card Image (.img)"
LICENSE = "GPL-2.0-only"

require gemini5-image.bb
require sd-image.inc

IMAGE_BASENAME:pn-gemini5-image-sd = "gemini5-sd-${MACHINE}"
IMAGE_NAME:pn-gemini5-image-sd = "gemini5-sd-${MACHINE}-${DATE}"
