#ifdef __ANDROID__
#include <jni.h>
#include <android/native_activity.h>
#include <android/native_window.h>
#include <android/asset_manager.h>
#include <android/log.h>
#include <android/input.h>
#include <sys/stat.h>
#include <unistd.h>
#include <cstdlib>
#include <cstdio>
#include <string>
#include <thread>
#include <atomic>

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "Gemini5Enigma2", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "Gemini5Enigma2", __VA_ARGS__)

ANativeWindow *g_e2_android_window = nullptr;
static std::atomic<bool> g_e2_started{false};

extern int enigma2_main(int argc, char **argv);

static void mkdir_p(const std::string &path) {
    size_t pos = 0;
    while ((pos = path.find('/', pos + 1)) != std::string::npos) {
        mkdir(path.substr(0, pos).c_str(), 0755);
    }
    mkdir(path.c_str(), 0755);
}

static void extract_asset_dir(AAssetManager *mgr, const std::string &asset_dir, const std::string &dest_dir) {
    mkdir_p(dest_dir);
    AAssetDir *dir = AAssetManager_openDir(mgr, asset_dir.c_str());
    if (!dir) return;

    const char *filename = nullptr;
    while ((filename = AAssetDir_getNextFileName(dir)) != nullptr) {
        std::string rel = asset_dir.empty() ? filename : (asset_dir + "/" + filename);
        std::string out_path = dest_dir + "/" + filename;

        AAsset *asset = AAssetManager_open(mgr, rel.c_str(), AASSET_MODE_STREAMING);
        if (asset) {
            FILE *fp = fopen(out_path.c_str(), "wb");
            if (fp) {
                char buf[8192];
                int n = 0;
                while ((n = AAsset_read(asset, buf, sizeof(buf))) > 0) {
                    fwrite(buf, 1, n, fp);
                }
                fclose(fp);
            }
            AAsset_close(asset);
        }
    }
    AAssetDir_close(dir);
}

static void bootstrap_rootfs(ANativeActivity *activity) {
    std::string base = activity->internalDataPath ? activity->internalDataPath : "/data/data/de.gemini5.enigma2/files";
    std::string rootfs = base + "/rootfs";
    std::string marker = rootfs + "/.extracted_v1";

    if (access(marker.c_str(), F_OK) != 0) {
        LOGI("Entpacke initiales Enigma2-Dateisystem nach %s ...", rootfs.c_str());
        mkdir_p(rootfs + "/etc/enigma2");
        mkdir_p(rootfs + "/usr/share/enigma2");
        mkdir_p(rootfs + "/usr/lib/enigma2");
        extract_asset_dir(activity->assetManager, "rootfs/etc/enigma2", rootfs + "/etc/enigma2");
        extract_asset_dir(activity->assetManager, "rootfs/usr/share/enigma2", rootfs + "/usr/share/enigma2");
        FILE *m = fopen(marker.c_str(), "w");
        if (m) { fputs("ok\n", m); fclose(m); }
    }

    setenv("ENIGMA2_ROOTFS", rootfs.c_str(), 1);
    setenv("PYTHONHOME", (rootfs + "/usr").c_str(), 1);
    LOGI("ENIGMA2_ROOTFS gesetzt auf: %s", rootfs.c_str());
}

static void onNativeWindowCreated(ANativeActivity *activity, ANativeWindow *window) {
    LOGI("ANativeWindow bereit (%dx%d)", ANativeWindow_getWidth(window), ANativeWindow_getHeight(window));
    g_e2_android_window = window;

    if (!g_e2_started.exchange(true)) {
        std::thread([]() {
            const char *argv[] = { "enigma2", nullptr };
            enigma2_main(1, const_cast<char **>(argv));
        }).detach();
    }
}

static void onNativeWindowDestroyed(ANativeActivity *activity, ANativeWindow *window) {
    LOGI("ANativeWindow geschlossen");
    g_e2_android_window = nullptr;
}

extern "C" JNIEXPORT void ANativeActivity_onCreate(ANativeActivity *activity, void *savedState, size_t savedStateSize) {
    LOGI("Gemini5 Enigma2 NativeActivity gestartet");
    bootstrap_rootfs(activity);
    activity->callbacks->onNativeWindowCreated = onNativeWindowCreated;
    activity->callbacks->onNativeWindowDestroyed = onNativeWindowDestroyed;
}
#endif
