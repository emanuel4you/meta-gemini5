PREFERRED_VERSION_linux-${SOC_FAMILY} = "4.9.269%"
PREFERRED_VERSION_dreambox-dvb-modules-meson64 = "4.9-20230404r0"

SERIAL_CONSOLES = "1000000;ttyS0"

DVBMEDIASINK_CONFIG = "--with-pcm --with-eac3 --with-dts --with-aac-loas --with-audio-device=/dev/dvb/adapter0/dreamaudio0 --with-h265 --with-wmv --with-vb9 --with-vb6=no --with-vb8=no --with-spark=no --with-h263=no"

MACHINE_EXTRA_RRECOMMENDS:remove = "gstreamer1.0-dreamsinks"
MACHINE_EXTRA_RRECOMMENDS:append = " gstreamer1.0-plugin-dvbmediasink"
MACHINE_ESSENTIAL_EXTRA_RDEPENDS:append = " dreamaudiod aml-osd-scale"
MACHINE_ESSENTIAL_EXTRA_RRECOMMENDS:append = " dreammosaic enigma2-plugin-systemplugins-dreamboxrcu nrf52-firmware-dreamone"

PREFERRED_PROVIDER_virtual/egl = "meson-mali"
PREFERRED_PROVIDER_virtual/libgles2 = "meson-mali"
MACHINE_ESSENTIAL_EXTRA_RRECOMMENDS:append = " meson-mali"
PREFERRED_PROVIDER_virtual/libgl = "mesa-gl"
PREFERRED_PROVIDER_virtual/mesa = "mesa-gl"
DISTRO_FEATURES:append = " opengl"
PREFERRED_VERSION_libsdl2 = "2.0.9"
