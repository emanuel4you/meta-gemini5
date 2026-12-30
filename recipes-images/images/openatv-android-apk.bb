require gemini5-android-apk.bb

SUMMARY = "Pure OpenATV Enigma2 Android APK"

python do_package_apk:prepend() {
    d.setVar("APK_APP_NAME", "OpenATV Enigma2")
    d.setVar("APK_PKG_ID", "tv.openatv.enigma2")
    d.setVar("APK_OUT_NAME", "openatv-enigma2-arm64.apk")
}
