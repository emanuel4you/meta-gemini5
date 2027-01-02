# Gemeinsame Basis für alle neuen DreamOS-artigen Gemini5-Targets (.deb + systemd)
# Bestehende ipk/sysvinit-Targets (dreamaio, s922x) bleiben unberührt.

MACHINEOVERRIDES =. "gemini5-dreamos:"

# Paketmanager: .deb (apt / dpkg) wie im originalen DreamOS
PACKAGE_CLASSES:forcevariable = "package_deb"

# Init-System: systemd (systemctl) statt sysvinit
DISTRO_FEATURES:append = " systemd usrmerge"
DISTRO_FEATURES_BACKFILL_CONSIDERED:append = " sysvinit"
VIRTUAL-RUNTIME_init_manager:forcevariable = "systemd"
VIRTUAL-RUNTIME_initscripts = "systemd-compat-units"
VIRTUAL-RUNTIME_login_manager = "shadow-base"
VIRTUAL-RUNTIME_dev_manager = "systemd"
