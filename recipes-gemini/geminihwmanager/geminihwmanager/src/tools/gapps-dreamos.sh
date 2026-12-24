#!/bin/bash

#
# Copyright (C) 2016 RTAndroid Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#	  http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

#
# OpenGApps installation script
# Author: Igor Kalkov
# https://github.com/RTAndroid/android_device_brcm_rpi3/blob/aosp-7.1/scripts/gapps.sh
#



##################################################
#
# mod. for use on dreambox One by emanuel@ihad.tv
#
##################################################

TIMESTAMP=`date +"%Y%m%d"`
API="9.0"
VARIANT="pico"
SDK=28

SHOW_HELP=false
ARCHITECTURE="arm"
PACKAGE_NAME=$VARIANT

DEVICE=/dev/mmcblk1p2

# ------------------------------------------------
# Helping functions
# ------------------------------------------------

show_help()
{
cat << EOF
USAGE:
  $0 [-h] -a ARCH -i IP
OPTIONS:
  -a  Device architecture: x86, x86_64, arm, arm64
  -h  Show help
  -i  IP address for ADB
EOF
}

check_dependency()
{
	which $1 > /dev/null
	if (($? != 0));then
		echo "Error: $1 not found. Please use: apt-get install \"$2\""
		exit 1
	fi
}

mount_system()
{
	echo " * Checking available device $DEVICE..."
	
	if [ $(mount | grep -c $DEVICE) != 0 ]; then
		umount -l $DEVICE
	fi
	
	echo " * Waiting for automount to exit..."
	
	sleep 10
	
	mkdir -p rootfs
	
	mount $DEVICE rootfs
	
	if [ $(mount | grep -c $DEVICE) == 0 ]; then
		echo " Error: $DEVICE: Not available"
		exit 1
	fi
	
	if [ ! -f rootfs/system/build.prop ]; then
		echo " Error: wrong filesystem $DEVICE"
		exit 1
	fi
}

prepare_gapps()
{
	if [ -f "gapps/$PACKAGE_NAME" ]; then
		if [ ! -f "$PACKAGE_NAME" ]; then
			echo " * Found gapps/$PACKAGE_NAME Backup ..."
			mv gapps/$PACKAGE_NAME $PACKAGE_NAME
		fi
	fi
	
	rm -rf gapps > /dev/null 2>&1
	mkdir -p gapps
	
	if [ -f "$PACKAGE_NAME" ]; then
		cp $PACKAGE_NAME gapps/$PACKAGE_NAME
	fi

	if [ ! -f "gapps/$PACKAGE_NAME" ]; then
		echo " * Downloading OpenGApps package..."
		echo ""
		curl -o "gapps/$PACKAGE_NAME" -L "https://sourceforge.net/projects/opengapps/files/$ARCHITECTURE/$TIMESTAMP/$PACKAGE_NAME/download"
	fi

	if [ ! -f "gapps/$PACKAGE_NAME" ]; then
		echo "Error: package download failed!"
	fi

	if [ ! -d "gapps/pkg" ]; then
		echo " * Unzipping package..."
		echo ""
		mkdir -p gapps/pkg
		unzip "gapps/$PACKAGE_NAME" -d "gapps/pkg"
		echo ""
	fi

	if [ ! -d "gapps/pkg" ]; then
		echo "Error: unzipping the package failed!"
		exit 1
	fi
}

create_partition()
{
	echo " * Extracting supplied packages..."
	rm -rf gapps/tmp > /dev/null 2>&1
	mkdir -p gapps/tmp
	find . -name "*.tar.[g|l|x]z" -exec tar -xf {} -C gapps/tmp/ \;

	echo " * Creating local system partition..."
	rm -rf gapps/sys > /dev/null 2>&1
	mkdir -p gapps/sys
	for dir in gapps/tmp/*/
	do
	  pkg=${dir%*/}
	  dpi=$(ls -1 $pkg | head -1)

	  echo "  - including $pkg/$dpi"
	  rsync -aq $pkg/$dpi/ gapps/sys/
	done

	# no leftovers
	rm -rf gapps/tmp
}
	
install_package()
{
	echo " * Copy system files..."
	cp -rf gapps/sys/. rootfs/system/.
	sync

	echo " * Removing SetupWizard..."
	
	rm -rf rootfs/system/priv-app/SetupWizard
		
	echo " * Setting up the package installer..."
	
	count=$(ls -al rootfs/system/priv-app/ | grep -o Installer | wc -l)
	if [ "$count" == 1 ]; then
		echo "  - only one package installer found, leaving it as it is..."
	elif [ "$count" == 2 ]; then
		echo "  - two package installers found, removing the stock one..."
		rm -rf rootfs/system/priv-app/PackageInstaller
	else
		echo "  - $count package installers found, something is very wrong!"
		rm -rf rootfs/system/priv-app/PackageInstaller
	fi
	
	count=$(cat rootfs/system/build.prop | grep -o ro.addon.type | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.type=.*/ro.addon.type=gapps/ rootfs/system/build.prop
	else
		echo "ro.addon.type=gapps" >> rootfs/system/build.prop
	fi
	
	count=$(cat rootfs/system/build.prop | grep -o ro.addon.arch | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.arch=.*/ro.addon.arch=$ARCHITECTURE/ rootfs/system/build.prop
	else
		echo "ro.addon.arch=$ARCHITECTURE" >> rootfs/system/build.prop
	fi
	
	count=$(cat rootfs/system/build.prop | grep -o ro.addon.sdk | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.sdk=.*/ro.addon.sdk=$SDK/ rootfs/system/build.prop
	else
		echo "ro.addon.sdk=$SDK" >> rootfs/system/build.prop
	fi

	count=$(cat rootfs/system/build.prop | grep -o ro.addon.platform | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.platform=.*/ro.addon.platform=$API/ rootfs/system/build.prop
	else
		echo "ro.addon.platform=$API" >> rootfs/system/build.prop
	fi
	
	count=$(cat rootfs/system/build.prop | grep -o ro.addon.open_type | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.open_type=.*/ro.addon.open_type=$VARIANT/ rootfs/system/build.prop
	else
		echo "ro.addon.open_type=$VARIANT" >> rootfs/system/build.prop
	fi

	count=$(cat rootfs/system/build.prop | grep -o ro.addon.open_version | wc -l)
	if [ "$count" -gt 0 ]; then
		sed -i s/ro.addon.open_version=.*/ro.addon.open_version=$TIMESTAMP/ rootfs/system/build.prop
	else
		echo "ro.addon.open_version=$TIMESTAMP" >> rootfs/system/build.prop
	fi
}

create_script()
{
	echo " * Creating initialization script..."

	echo "  - creating a new init file"
	rm -rf rootfs/system/etc/init.d
	mkdir rootfs/system/etc/init.d
	touch rootfs/system/etc/init.d/gapps

	echo "  - adding required permissions"
	cat > rootfs/system/etc/init.d/gapps <<EOF
#!/system/bin/sh

### BEGIN INIT INFO
# Exec: ready
# Type: onetime
### END INIT INFO

pm grant com.google.android.gms android.permission.ACCESS_COARSE_LOCATION
pm grant com.google.android.gms android.permission.ACCESS_FINE_LOCATION
EOF
}


# ------------------------------------------------
# Script entry point
# ------------------------------------------------


# save the passed options
while getopts ":a:h" flag; do
case $flag in
	"a") ARCHITECTURE="$OPTARG" ;;
	"h") SHOW_HELP=true ;;
	*)
		 echo ""
		 echo "Error: invalid option (-$flag $OPTARG)"
		 echo ""
		 show_help
		 exit 1
esac
done

if [[ "$ARCHITECTURE" != "x86" && "$ARCHITECTURE" != "x86_64" && "$ARCHITECTURE" != "arm" && "$ARCHITECTURE" != "arm64" ]]; then
	echo "Error: $ARCHITECTURE is not a valid architecture!";
	show_help
	exit 1
fi

if [[ "$SHOW_HELP" = true ]]; then
	show_help
	exit 1
fi

# create the full package name
PACKAGE_NAME="open_gapps-$ARCHITECTURE-$API-$VARIANT-$TIMESTAMP.zip"

cd /root

echo "DreamOs GApps installation script"
echo "Used package: $PACKAGE_NAME"
echo ""

check_dependency tar.tar tar
check_dependency lzip lzip
check_dependency rsync rsync
check_dependency curl curl
check_dependency head.coreutils coreutils

mount_system
prepare_gapps
create_partition
install_package
#create_script

sync
umount -l $DEVICE

echo " * Cleaning..."
rmdir rootfs
rm -rf gapps/pkg
rm -rf gapps/sys

echo ""
echo "All done. The device can be rebooted."

echo ""
echo "NOTE: Please be patient and give it time to initialize the installed packages."
echo "It can take up to 1 minutes for the system to get responsive after boot."

