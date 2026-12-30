IMAGE_INSTALL += "flash-scripts-ext"

DEPENDS += "u-boot-tools-native mtools-native dosfstools-native e2fsprogs-native parted-native mkbootimg-native"

gemini5_sd_fstab() {
    mkdir -p ${IMAGE_ROOTFS}/data
    cat << 'FSTAB' > ${IMAGE_ROOTFS}/etc/fstab
/dev/mmcblk1p2       /                    ext4       defaults,noatime              1  1
/dev/mmcblk1p1       /boot                vfat       defaults,noatime              0  2
PARTLABEL=data       /data                auto       defaults,nofail               0  0
proc                 /proc                proc       defaults                      0  0
devpts               /dev/pts             devpts     mode=0620,ptmxmode=0666,gid=5  0  0
usbdevfs             /proc/bus/usb        usbdevfs   noauto                        0  0
tmpfs                /var/volatile        tmpfs      defaults                      0  0
tmpfs                /dev/shm             tmpfs      mode=0777                     0  0
FSTAB
}

ROOTFS_POSTPROCESS_COMMAND += "gemini5_sd_fstab; "
IMAGE_POSTPROCESS_COMMAND += "gemini5_build_sd_img; "

gemini5_build_sd_img() {
    SD_WORK="${WORKDIR}/sd-build"
    SD_IMG="${DEPLOY_DIR_IMAGE}/${IMAGE_NAME}.sd.img"
    SD_LINK="${DEPLOY_DIR_IMAGE}/${IMAGE_BASENAME}.img"
    DTB_FILE="${DEPLOY_DIR_IMAGE}/dream${BOARD}.dtb"
    [ -f "$DTB_FILE" ] || DTB_FILE="${DEPLOY_DIR_IMAGE}/${MACHINE}.dtb"

    rm -rf "$SD_WORK"
    mkdir -p "$SD_WORK/boot"

    if [ "${MACHINE}" = "dreamtv" ] || [ "${MACHINE}" = "dreamplay" ]; then
        cat << AUTOCMD > "$SD_WORK/s905_autoscript.cmd"
setenv bootargs "logo=osd0,loaded,0x7f800000 vout=1080p50hz,enable hdmimode=1080p50hz fb_width=1280 fb_height=720 console=ttyS0,1000000 root=/dev/mmcblk1p2 rootwait rootfstype=ext4 no_console_suspend"
fatload mmc 0:1 0x1080000 Image.gz
fatload mmc 0:1 0x1000000 ${MACHINE}.dtb
booti 0x1080000 - 0x1000000
AUTOCMD
        mkimage -A arm64 -O linux -T script -C none -a 0 -e 0 -n "s905_autoscript" -d "$SD_WORK/s905_autoscript.cmd" "$SD_WORK/boot/s905_autoscript"
        cp "$SD_WORK/boot/s905_autoscript" "$SD_WORK/boot/aml_autoscript"
    elif [ "${MACHINE}" = "dreamaio" ]; then
        cat << 'AUTOCMD' > "$SD_WORK/autoexec.cmd"
if test "${fdtfile}" = "dreamone.dtb" -o "${board}" = "dreamone"; then
    setenv bootargs "logo=osd0,loaded,0x7f800000 vout=1080p50hz,enable hdmimode=1080p50hz fb_width=1280 fb_height=720 console=ttyS0,1000000 root=/dev/mmcblk1p2 rootwait rootfstype=ext4 no_console_suspend"
    fatload mmc 0:1 0x1000000 dreamone.dtb
else
    setenv bootargs "logo=osd0,loaded,0x7f800000 vout=1080p50hz,enable hdmimode=1080p50hz fb_width=1280 fb_height=720 panel_type=lcd_4 console=ttyS0,1000000 root=/dev/mmcblk1p2 rootwait rootfstype=ext4 no_console_suspend"
    fatload mmc 0:1 0x1000000 dreamtwo.dtb
fi
fatload mmc 0:1 0x1080000 Image.gz
booti 0x1080000 - 0x1000000
AUTOCMD
    else
        mkbootimg \
            --base 0 \
            --kernel_offset 0x1080000 \
            --second_offset 0x1000000 \
            -o "$SD_WORK/boot/kernel.bin" \
            --kernel "${DEPLOY_DIR_IMAGE}/Image.gz" \
            --second "$DTB_FILE" \
            --board "${BOARD}" \
            --cmdline "logo=osd0,loaded,0x7f800000 vout=1080p50hz,enable hdmimode=1080p50hz fb_width=1280 fb_height=720 console=ttyS0,1000000 root=/dev/mmcblk1p2 rootwait rootfstype=ext4 no_console_suspend"

        cat << 'AUTOCMD' > "$SD_WORK/autoexec.cmd"
setenv bootargs "logo=osd0,loaded,0x7f800000 vout=1080p50hz,enable hdmimode=1080p50hz fb_width=1280 fb_height=720 panel_type=lcd_4 console=ttyS0,1000000 root=/dev/mmcblk1p2 rootwait rootfstype=ext4 no_console_suspend"
fatload mmc 0:1 0x1080000 kernel.bin
bootm 0x1080000
AUTOCMD
    fi
    mkimage -A arm64 -O linux -T script -C none -a 0 -e 0 -n "autoexec" -d "$SD_WORK/autoexec.cmd" "$SD_WORK/boot/autoexec.img"

    ROOTFS_MB=$(du -sm "${IMAGE_ROOTFS}" | awk '{print $1 + 128}')
    BOOT_MB=64
    TOTAL_MB=$(expr $BOOT_MB + $ROOTFS_MB + 16)

    dd if=/dev/zero of="$SD_IMG" bs=1M count=0 seek=$TOTAL_MB
    parted -s "$SD_IMG" mklabel msdos
    parted -s "$SD_IMG" mkpart primary fat32 4MiB $(expr 4 + $BOOT_MB)MiB
    parted -s "$SD_IMG" set 1 boot on
    parted -s "$SD_IMG" mkpart primary ext4 $(expr 4 + $BOOT_MB)MiB 100%

    dd if=/dev/zero of="$SD_WORK/boot.vfat" bs=1M count=$BOOT_MB
    mkfs.vfat -F 32 -n "DREAMBOOT" "$SD_WORK/boot.vfat"
    mcopy -i "$SD_WORK/boot.vfat" "$SD_WORK/boot/autoexec.img" ::autoexec.img
    if [ "${MACHINE}" = "dreamtv" ] || [ "${MACHINE}" = "dreamplay" ]; then
        mcopy -i "$SD_WORK/boot.vfat" "$SD_WORK/boot/s905_autoscript" ::s905_autoscript
        mcopy -i "$SD_WORK/boot.vfat" "$SD_WORK/boot/aml_autoscript" ::aml_autoscript
        mcopy -i "$SD_WORK/boot.vfat" "${DEPLOY_DIR_IMAGE}/Image.gz" ::Image.gz
        [ ! -f "$DTB_FILE" ] || mcopy -i "$SD_WORK/boot.vfat" "$DTB_FILE" ::${MACHINE}.dtb
    elif [ "${MACHINE}" = "dreamaio" ]; then
        mcopy -i "$SD_WORK/boot.vfat" "${DEPLOY_DIR_IMAGE}/Image.gz" ::Image.gz
        [ ! -f "${DEPLOY_DIR_IMAGE}/dreamone.dtb" ] || mcopy -i "$SD_WORK/boot.vfat" "${DEPLOY_DIR_IMAGE}/dreamone.dtb" ::dreamone.dtb
        mcopy -i "$SD_WORK/boot.vfat" "${DEPLOY_DIR_IMAGE}/dreamtwo.dtb" ::dreamtwo.dtb
    else
        mcopy -i "$SD_WORK/boot.vfat" "$SD_WORK/boot/kernel.bin" ::kernel.bin
    fi
    dd if="$SD_WORK/boot.vfat" of="$SD_IMG" bs=1M seek=4 conv=notrunc

    dd if=/dev/zero of="$SD_WORK/rootfs.ext4" bs=1M count=$ROOTFS_MB
    mkfs.ext4 -F -L "dreambox-rootfs" -d "${IMAGE_ROOTFS}" "$SD_WORK/rootfs.ext4"
    dd if="$SD_WORK/rootfs.ext4" of="$SD_IMG" bs=1M seek=$(expr 4 + $BOOT_MB) conv=notrunc

    ln -sf "$(basename "$SD_IMG")" "$SD_LINK"
    gzip -kf "$SD_IMG"
}
