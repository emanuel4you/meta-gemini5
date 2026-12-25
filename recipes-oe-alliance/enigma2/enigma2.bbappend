PACKAGE_ARCH = "${@d.getVar('MACHINEBUILD').replace('-', '_')}"

do_configure:append:dreamtwo() {
    python3 - << PYEOF
import os

sw = os.path.join("${S}", "lib/python/Screens/StartWizard.py")
if os.path.exists(sw):
    with open(sw, "r") as f:
        code = f.read()
    old_block = '\tdef setMode(self):\n\t\tprint("[WizardLanguage] DEBUG setMode %s" % self.mode)\n\t\tif self.mode in ("720p", "1080p") and not BoxInfo.getItem("AmlogicFamily"):'
    new_block = '\tdef setMode(self):\n\t\tprint("[WizardLanguage] DEBUG setMode %s" % self.mode)\n\t\tavailable = [m[0] for m in avSwitch.getModeList("HDMI")]\n\t\tif available and self.mode not in available:\n\t\t\tfor fb in ("1080p50hz", "1080p60hz", "1080p", "720p50hz", "720p"):\n\t\t\t\tif fb in available:\n\t\t\t\t\tself.mode = fb\n\t\t\t\t\tbreak\n\t\t\telse:\n\t\t\t\tself.mode = available[0]\n\t\tif self.mode in ("720p", "1080p") and not BoxInfo.getItem("AmlogicFamily"):'
    code = code.replace(old_block, new_block).replace("return rates[0][0]", 'return rates[0][0] if rates else "50Hz"')
    with open(sw, "w") as f:
        f.write(code)

vw = os.path.join("${S}", "lib/python/Screens/VideoWizard.py")
if os.path.exists(vw):
    with open(vw, "r") as f:
        code = f.read()
    code = code.replace("avSwitch.getModeList(self.port)", 'avSwitch.getModeList(self.port or "HDMI")')
    code = code.replace("avSwitch.setMode(port=self.port", 'avSwitch.setMode(port=self.port or "HDMI"')
    with open(vw, "w") as f:
        f.write(code)
PYEOF
}
