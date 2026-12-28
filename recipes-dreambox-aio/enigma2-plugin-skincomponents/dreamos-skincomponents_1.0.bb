SUMMARY = "DreamOS SkinComponents, DreamMediaInfo & ChannelSelectionPlus for OpenATV/DreamAIO"
PR = "r1"
LICENSE = "GPL-2.0-only"
LIC_FILES_CHKSUM = "file://${COMMON_LICENSE_DIR}/GPL-2.0-only;md5=801f80980d171dd6425610833a22dbe6"
PACKAGE_ARCH = "all"

FILESEXTRAPATHS:prepend := "${THISDIR}/files:"
SRC_URI = "file://usr"
S = "${UNPACKDIR}"

SKINCOMP_PKGS = " \
    enigma2-plugin-skincomponents-extaudioinfo \
    enigma2-plugin-skincomponents-extcaidinfo \
    enigma2-plugin-skincomponents-extchnumber \
    enigma2-plugin-skincomponents-extcircleprogress \
    enigma2-plugin-skincomponents-extdiskspaceinfo \
    enigma2-plugin-skincomponents-extepgshowhide \
    enigma2-plugin-skincomponents-extmovieinfo \
    enigma2-plugin-skincomponents-extmultilistselection \
    enigma2-plugin-skincomponents-extvolumetext \
"

PACKAGES =+ " \
    ${SKINCOMP_PKGS} \
    enigma2-plugin-extensions-dreammediainfo \
    enigma2-plugin-extensions-channelselectionplus \
"

ALLOW_EMPTY:${PN} = "1"
RDEPENDS:${PN} = "${SKINCOMP_PKGS}"

RDEPENDS:enigma2-plugin-skincomponents-extcircleprogress = "python3-pillow"
RDEPENDS:enigma2-plugin-extensions-dreammediainfo = " \
    python3-sqlite3 \
    python3-beautifulsoup4 \
    python3-pillow \
    python3-requests \
    python3-twisted-web \
"

FILES:enigma2-plugin-skincomponents-extaudioinfo = " \
    ${libdir}/enigma2/python/Components/Converter/Extaudioinfo* \
    ${libdir}/enigma2/python/Components/Converter/ServiceResolution* \
    ${libdir}/enigma2/python/Components/Renderer/ExtAudioIcon* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/Audioinfo \
"
FILES:enigma2-plugin-skincomponents-extcaidinfo = " \
    ${libdir}/enigma2/python/Components/Converter/ExtCaidInfo* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/CaidInfo \
"
FILES:enigma2-plugin-skincomponents-extchnumber = " \
    ${libdir}/enigma2/python/Components/Renderer/ExtChNumber* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/ChannelNumber \
"
FILES:enigma2-plugin-skincomponents-extcircleprogress = " \
    ${libdir}/enigma2/python/Components/Renderer/ExtCircleProgress* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/CircleProgress \
"
FILES:enigma2-plugin-skincomponents-extdiskspaceinfo = " \
    ${libdir}/enigma2/python/Components/Converter/ExtDiskSpaceInfo* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/DiskspaceInfo \
"
FILES:enigma2-plugin-skincomponents-extepgshowhide = " \
    ${libdir}/enigma2/python/Components/Converter/ExtEPGShowHide* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/EPGShowHide \
"
FILES:enigma2-plugin-skincomponents-extmovieinfo = " \
    ${libdir}/enigma2/python/Components/Converter/ExtMovieInfo* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/MovieInfo \
"
FILES:enigma2-plugin-skincomponents-extmultilistselection = " \
    ${libdir}/enigma2/python/Components/Converter/extMultiListSelection* \
    ${libdir}/enigma2/python/Components/TemplatedMultiContentComponent* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/MultiListSelection \
"
FILES:enigma2-plugin-skincomponents-extvolumetext = " \
    ${libdir}/enigma2/python/Components/Renderer/ExtvolumeText* \
    ${libdir}/enigma2/python/Plugins/SkinComponents/Volumetext \
"
FILES:enigma2-plugin-extensions-dreammediainfo = " \
    ${libdir}/enigma2/python/Components/Converter/DreamMediaInfo* \
    ${libdir}/enigma2/python/Components/Renderer/DreamMediaInfoImage* \
    ${libdir}/enigma2/python/Plugins/Extensions/DreamMediaInfo \
"
FILES:enigma2-plugin-extensions-channelselectionplus = " \
    ${libdir}/enigma2/python/Plugins/Extensions/ChannelSelectionPlus \
    ${datadir}/doc/enigma2-plugin-extensions-channelselectionplus \
"

do_install() {
    cp -a ${UNPACKDIR}/usr ${D}/
    chown -R root:root ${D}/usr
}

INSANE_SKIP:${PN} += "already-stripped ldflags file-rdeps"
