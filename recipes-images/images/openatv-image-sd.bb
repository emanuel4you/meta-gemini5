SUMMARY = "OpenATV Burnable SD-Card Image (.img)"
LICENSE = "GPL-2.0-only"

require recipes-distros/openatv/image/openatv-image.bb
require sd-image.inc

IMAGE_BASENAME:pn-openatv-image-sd = "openatv-sd-${MACHINE}"
IMAGE_NAME:pn-openatv-image-sd = "openatv-sd-${MACHINE}-${DATE}"
