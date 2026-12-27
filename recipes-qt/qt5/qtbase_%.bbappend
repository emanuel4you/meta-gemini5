FILESEXTRAPATHS:prepend := "${THISDIR}/qtbase:"

PACKAGECONFIG_GL:dreamaio = "gles2"
PACKAGECONFIG_GL:dreamone = "gles2"
PACKAGECONFIG_GL:dreamtwo = "gles2"

PACKAGECONFIG:append:dreamaio = " eglfs"
PACKAGECONFIG:append:dreamone = " eglfs"
PACKAGECONFIG:append:dreamtwo = " eglfs"

SRC_URI:append:dreamaio = " file://0001-Map-additional-keys-for-dreambox-RCU.patch"
SRC_URI:append:dreamone = " file://0001-Map-additional-keys-for-dreambox-RCU.patch"
SRC_URI:append:dreamtwo = " file://0001-Map-additional-keys-for-dreambox-RCU.patch"
