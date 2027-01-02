APK_APP_NAME ?= "Gemini5 Enigma2"
APK_PKG_ID ?= "de.gemini5.enigma2"
APK_OUT_NAME ?= "gemini5-enigma2-arm64.apk"

SUMMARY = "Gemini5 Enigma2 Android APK"
LICENSE = "GPL-2.0-only"

inherit image

COMPATIBLE_MACHINE = "android-arm64"

IMAGE_INSTALL = " \
    enigma2 \
    enigma2-fonts \
    python3-core \
    ffmpeg \
"

IMAGE_FSTYPES = "tar.xz"

fakeroot do_package_apk() {
    APK_DIR="${WORKDIR}/apk_build"
    rm -rf "${APK_DIR}"
    mkdir -p "${APK_DIR}/lib/arm64-v8a"
    mkdir -p "${APK_DIR}/assets/rootfs/etc"
    mkdir -p "${APK_DIR}/assets/rootfs/usr"

    # Shared Libraries nach lib/arm64-v8a kopieren
    find "${IMAGE_ROOTFS}/usr/lib" -maxdepth 1 -name "*.so*" -exec cp -L {} "${APK_DIR}/lib/arm64-v8a/" \; || true

    # Eigenes Enigma2-Dateisystem (/etc/enigma2, Skins, Python-Module) in assets/rootfs
    cp -a "${IMAGE_ROOTFS}/etc/enigma2" "${APK_DIR}/assets/rootfs/etc/" || true
    cp -a "${IMAGE_ROOTFS}/usr/share/enigma2" "${APK_DIR}/assets/rootfs/usr/share/" || true
    cp -a "${IMAGE_ROOTFS}/usr/lib/enigma2" "${APK_DIR}/assets/rootfs/usr/lib/" || true

    # AndroidManifest.xml (targetSdkVersion 29 + voller Dateisystemzugriff)
    cat << 'MANIFEST_EOF' > "${APK_DIR}/AndroidManifest.xml"
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="${APK_PKG_ID}"
    android:versionCode="1"
    android:versionName="7.6.0-gemini5">
    <uses-sdk android:minSdkVersion="24" android:targetSdkVersion="29" />
    <uses-feature android:glEsVersion="0x00030000" android:required="true" />
    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" />
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" />
    <uses-permission android:name="android.permission.MANAGE_EXTERNAL_STORAGE" />
    <application android:label="${APK_APP_NAME}" android:hasCode="false" android:requestLegacyExternalStorage="true">
        <activity android:name="android.app.NativeActivity"
            android:screenOrientation="landscape"
            android:theme="@android:style/Theme.NoTitleBar.Fullscreen"
            android:exported="true">
            <meta-data android:name="android.app.lib_name" android:value="enigma2" />
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
MANIFEST_EOF

    # Falls Android SDK Build-Tools im Container/Host vorhanden sind, direkt APK bauen & signieren
    if command -v aapt2 >/dev/null 2>&1 && command -v apksigner >/dev/null 2>&1; then
        ANDROID_JAR=$(find /opt/android-sdk/platforms -name "android.jar" | sort -V | tail -n 1)
        aapt2 link -o "${WORKDIR}/unsigned.apk" --manifest "${APK_DIR}/AndroidManifest.xml" -I "${ANDROID_JAR}" -A "${APK_DIR}/assets"
        cd "${APK_DIR}" && zip -r "${WORKDIR}/unsigned.apk" lib/
        zipalign -f -p 4 "${WORKDIR}/unsigned.apk" "${WORKDIR}/aligned.apk"
        if [ ! -f "${WORKDIR}/debug.keystore" ]; then
            keytool -genkey -v -keystore "${WORKDIR}/debug.keystore" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Gemini5,O=Android,C=DE"
        fi
        apksigner sign --ks "${WORKDIR}/debug.keystore" --ks-pass pass:android --out "${DEPLOY_DIR_IMAGE}/${APK_OUT_NAME}" "${WORKDIR}/aligned.apk"
        bbnote ">>> Fertige APK erstellt: ${DEPLOY_DIR_IMAGE}/${APK_OUT_NAME}"
    else
        bbwarn "Android SDK Build-Tools (aapt2/apksigner) nicht im PATH gefunden – APK-Ordner vorbereitet unter ${APK_DIR}"
    fi
}

addtask package_apk after do_rootfs before do_image_complete
