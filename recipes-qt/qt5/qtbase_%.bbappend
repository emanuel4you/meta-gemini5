FILESEXTRAPATHS:prepend := "${THISDIR}/qtbase:"

PACKAGECONFIG_GL:dreambox = "gles2"
PACKAGECONFIG:append:dreambox = " eglfs"
SRC_URI:append:dreambox = " file://0001-Map-additional-keys-for-dreambox-RCU.patch"
