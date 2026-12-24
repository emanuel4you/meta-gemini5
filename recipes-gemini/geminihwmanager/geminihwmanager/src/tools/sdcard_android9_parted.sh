#!/bin/bash
set -e

DIR=$1

BOOT_SIZE=1048576
SYSTEM_SIZE=`stat -c %b $DIR/system.img`
VENDOR_SIZE=`stat -c %b $DIR/vendor.img`
PRODUCT_SIZE=`stat -c %b $DIR/product.img`
ODM_SIZE=`stat -c %b $DIR/odm.img`
CACHE_SIZE=135168
BLOCK="/dev/mmcblk1"

drive_partition() {
	# Make partitions, we assume 512 bytes for sector
	sfdisk $BLOCK << EOF
,$BOOT_SIZE,c
,$SYSTEM_SIZE,83
,$VENDOR_SIZE,83
,,5
,$PRODUCT_SIZE,83
,$ODM_SIZE,83
,$CACHE_SIZE,83
,,83;
EOF
}

format_partitions() {
	# format boot partition
	mkfs.vfat ${BLOCK}${PART}1 -n boot
	# format cache partition
	mkfs.ext4 -F -L cache -b 4096 ${BLOCK}${PART}7 #16896
	# format data partition
	mkfs.ext4 -F -L data -b 4096 ${BLOCK}${PART}8
}

drive_partition
