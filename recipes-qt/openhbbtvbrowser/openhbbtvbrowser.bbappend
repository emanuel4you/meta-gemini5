FILESEXTRAPATHS:prepend := "${THISDIR}/openhbbtvbrowser:"

SRC_URI:remove = "file://0002-mali-eglfs.patch"
SRC_URI:append:dreambox = " file://0004-gemini-hbbtv-youtubetv-webbrowser.patch"
