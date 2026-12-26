import ctypes
import os
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import ActionMap
from Components.Sources.List import List
from Components.Sources.StaticText import StaticText
from enigma import eConsoleAppContainer, eTimer

LIB_PATH = "/usr/lib/libdreamble.so"
BOUND_FILE = "/etc/dreamboxrcu.bound"

LED_COLORS = [
    (_("Rot"), (0xCC, 0x00, 0x00)),
    (_("Rose"), (0xCC, 0x29, 0x29)),
    (_("Orange"), (0xCC, 0x44, 0x00)),
    (_("Gelb"), (0xB0, 0x7A, 0x00)),
    (_("Limette"), (0x7A, 0xB0, 0x00)),
    (_("Gruen"), (0x00, 0xCC, 0x00)),
    (_("Aqua"), (0x00, 0xCC, 0x7A)),
    (_("Olympiablau"), (0x00, 0x95, 0xCC)),
    (_("Blau"), (0x00, 0x00, 0xCC)),
    (_("Azur"), (0x52, 0x52, 0xCC)),
    (_("Lila"), (0x7A, 0x00, 0xCC)),
    (_("Pink"), (0xCC, 0x00, 0x52)),
    (_("Weiss"), (0xCC, 0xCC, 0xCC)),
    (_("Aus"), (0x00, 0x00, 0x00)),
]

class DreamBleBridge:
    def __init__(self):
        self.lib = None
        if os.path.exists(LIB_PATH):
            self.lib = ctypes.CDLL(LIB_PATH)
            self.lib.dreamble_query.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t]
            self.lib.dreamble_query.restype = ctypes.c_int
            self.lib.dreamble_connect.argtypes = [ctypes.c_char_p, ctypes.c_int]
            self.lib.dreamble_connect.restype = ctypes.c_int
            self.lib.dreamble_vibrate.argtypes = [ctypes.c_char_p]
            self.lib.dreamble_vibrate.restype = ctypes.c_int
            self.lib.dreamble_set_led.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            self.lib.dreamble_set_led.restype = ctypes.c_int

    def available(self):
        return self.lib is not None and os.path.exists("/dev/ble")

    def get_bound_macs(self):
        if not os.path.exists(BOUND_FILE):
            return []
        with open(BOUND_FILE, "r") as f:
            return [l.strip().upper() for l in f if len(l.strip()) == 17]

    def _update_bound(self, mac, bind):
        mac = mac.upper().strip()
        existing = self.get_bound_macs()
        if bind:
            if mac not in existing:
                existing.append(mac)
        else:
            existing = [m for m in existing if m != mac]
        with open(BOUND_FILE, "w") as f:
            for m in existing:
                f.write(m + "\n")

    def query(self, scan=False):
        if not self.available():
            return []
        bound_set = set(self.get_bound_macs())
        devices = {}
        for m in bound_set:
            devices[m] = {"mac": m, "name": "DM Remote", "conn": False, "bound": True, "bat": None, "rssi": None}

        buf = ctypes.create_string_buffer(4096)
        self.lib.dreamble_query(1 if scan else 0, buf, len(buf))
        raw = buf.value.decode("utf-8", errors="ignore")
        for line in raw.splitlines():
            parts = line.split("|")
            if len(parts) < 3:
                continue
            tag, mac, val = parts[0], parts[1].upper(), parts[2]
            dev = devices.setdefault(mac, {"mac": mac, "name": "DM Remote", "conn": False, "bound": (mac in bound_set), "bat": None, "rssi": None})
            if tag == "DEV":
                dev["conn"] = (val == "CONN=1")
                if dev["conn"]:
                    dev["bound"] = True
            elif tag == "NAME" and val.strip():
                dev["name"] = val.strip()
            elif tag == "BAT":
                dev["bat"] = int(val)
            elif tag == "RSSI":
                dev["rssi"] = int(val)
        return list(devices.values())

    def connect(self, mac, state=True):
        if not self.available():
            return -1
        rc = self.lib.dreamble_connect(mac.encode("utf-8"), 1 if state else 0)
        if rc == 0:
            self._update_bound(mac, state)
        return rc

    def vibrate(self, mac):
        if not self.available():
            return -1
        return self.lib.dreamble_vibrate(mac.encode("utf-8"))

    def set_led(self, mac, ir_mode, r, g, b):
        if not self.available():
            return -1
        return self.lib.dreamble_set_led(mac.encode("utf-8"), 1 if ir_mode else 0, r, g, b)

class InputDeviceManagement(Screen):
    skin = """
    <screen name="InputDeviceManagement" position="center,center" size="920,560" title="Input devices">
        <widget source="list" render="Listbox" position="20,20" size="880,360" scrollbarMode="showOnDemand">
            <convert type="TemplatedMultiContent">
                {"template": [
                    MultiContentEntryText(pos=(15, 8), size=(360, 32), font=0, text=1),
                    MultiContentEntryText(pos=(15, 42), size=(360, 26), font=1, text=3),
                    MultiContentEntryText(pos=(390, 8), size=(220, 32), font=1, flags=RT_HALIGN_RIGHT, text=2),
                    MultiContentEntryText(pos=(620, 8), size=(240, 32), font=0, flags=RT_HALIGN_RIGHT, text=5),
                    MultiContentEntryText(pos=(620, 42), size=(240, 26), font=1, flags=RT_HALIGN_RIGHT, text=4),
                ],
                "fonts": [gFont("Regular", 24), gFont("Regular", 19)],
                "itemHeight": 76}
            </convert>
        </widget>
        <widget source="description" render="Label" position="20,395" size="880,75" font="Regular;21" />
        <widget source="key_red" render="Label" position="20,490" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#9f1313" transparent="0" />
        <widget source="key_green" render="Label" position="245,490" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#1f771f" transparent="0" />
        <widget source="key_yellow" render="Label" position="470,490" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#a08500" transparent="0" />
        <widget source="key_blue" render="Label" position="695,490" size="205,45" font="Regular;21" halign="center" valign="center" backgroundColor="#18188b" transparent="0" />
    </screen>"""

    def __init__(self, session):
        Screen.__init__(self, session)
        self.setTitle(_("Input devices"))
        self.bridge = DreamBleBridge()
        self._devices = []
        self._highlightMac = None

        self["description"] = StaticText("")
        self["list"] = List([])
        self["key_red"] = StaticText("")
        self["key_green"] = StaticText("")
        self["key_yellow"] = StaticText(_("Rescan"))
        self["key_blue"] = StaticText(_("Advanced"))

        self["inputActions"] = ActionMap(["OkCancelActions", "ColorActions"], {
            "ok": self._onOk,
            "cancel": self.close,
            "red": self._onRed,
            "green": self._irProg,
            "yellow": self._rescan,
            "blue": self._advanced,
        }, -1)

        self["list"].onSelectionChanged.append(self.__onSelectionChanged)
        self._initTimer = eTimer()
        self._initTimer.callback.append(self._initialRefresh)
        self._vibTimer = eTimer()
        self._vibTimer.callback.append(self._secondVibrate)
        self.onLayoutFinish.append(self._onStart)

    def _onStart(self):
        self.__onSelectionChanged()
        self._initTimer.start(100, True)

    def _initialRefresh(self):
        self._reload(scan=False)
        if not any(d[0]["conn"] for d in self._devices):
            self._rescan()

    def _getCurrentInputDevice(self):
        cur = self["list"].getCurrent()
        return cur[0] if cur else None

    def _reload(self, scan=False):
        devs = self.bridge.query(scan=scan)
        entries = []
        for d in devs:
            bound = _("bound") if d["bound"] else ("..." if d["conn"] else "")
            if d["bat"] is not None:
                info = "%d%%" % d["bat"]
            elif d["rssi"] is not None:
                info = "%d dBm" % d["rssi"]
            else:
                info = ""
            state = _("connected") if d["conn"] else _("disconnected")
            entries.append((d, d["name"], info, d["mac"], bound, state))
        self._devices = entries
        self["list"].setList(entries)
        self.__onSelectionChanged()

    def _rescan(self):
        self["description"].setText(_("Scanning for Dreambox BLE remote controls..."))
        self._reload(scan=True)

    def _highlight(self):
        d = self._getCurrentInputDevice()
        if d:
            if self._highlightMac != d["mac"]:
                self._highlightMac = d["mac"]
                if d["conn"]:
                    self.bridge.vibrate(d["mac"])
                    self._vibTimer.start(400, True)
        else:
            self._highlightMac = None

    def _secondVibrate(self):
        if self._highlightMac:
            self.bridge.vibrate(self._highlightMac)

    def _updateButtons(self):
        device = self._getCurrentInputDevice()
        if device and device["conn"]:
            self["key_green"].setText(_("IR-Setup"))
        else:
            self["key_green"].setText("")

        if os.path.exists("/usr/sbin/flash-nrf52"):
            self["key_red"].setText(_("Update"))
        else:
            self["key_red"].setText("")

    def __onSelectionChanged(self):
        self._highlight()
        self._updateButtons()
        if not self.bridge.available():
            self["description"].setText(_("No dreambox bluetooth receiver detected! Sorry!"))
            return
        dev = self._getCurrentInputDevice()
        if dev and dev["conn"]:
            text = _("Press OK to disconnect")
        elif dev:
            text = _("Press OK to connect the selected remote control.")
            if len(self._devices) > 1:
                text = _("Please pickup the remote control you want to connect and press any number key on it to select it in the list.\n") + text
        else:
            text = _("Press Yellow (Rescan) to search for your Dreambox remote control.")
        self["description"].setText(text)

    def _onOk(self):
        device = self._getCurrentInputDevice()
        if not device:
            return
        name = device["name"] or "Dream RCU"
        if device["conn"]:
            self.session.openWithCallback(
                self._onDisconnectResult,
                MessageBox,
                _("Really disconnect %s (%s)?") % (name, device["mac"]),
                windowTitle=_("Disconnect paired remote?")
            )
        else:
            self.session.openWithCallback(
                self._onConnectResult,
                MessageBox,
                _("Do you really want to connect %s (%s)?") % (name, device["mac"]),
                windowTitle=_("Connect new remote?")
            )

    def _onDisconnectResult(self, result):
        device = self._getCurrentInputDevice()
        if result and device:
            self.bridge.connect(device["mac"], False)
            self._reload(scan=False)

    def _onConnectResult(self, result):
        device = self._getCurrentInputDevice()
        if result and device:
            self["description"].setText(_("Connecting to %s") % device["mac"])
            self.bridge.connect(device["mac"], True)
            self._reload(scan=False)

    def _irProg(self):
        device = self._getCurrentInputDevice()
        if not device or not device["conn"]:
            return
        self._led_mac = device["mac"]
        self._led_ir = True
        self.session.openWithCallback(self._colorChosen, ChoiceBox, title=_("IR LED Color"), list=LED_COLORS)

    def _advanced(self):
        device = self._getCurrentInputDevice()
        choices = [
            (_("Vibrate remote control"), "vibrate"),
            (_("BLE LED Color"), "ble_led"),
            (_("IR LED Color"), "ir_led"),
            (_("Flash nRF52 Receiver Firmware"), "flash_fw"),
        ]
        self._adv_dev = device
        self.session.openWithCallback(self._advancedChosen, ChoiceBox, title=_("Advanced"), list=choices)

    def _advancedChosen(self, choice):
        if not choice:
            return
        act = choice[1]
        if act == "flash_fw":
            self._onRed()
            return
        if not self._adv_dev:
            return
        if act == "vibrate":
            self.bridge.vibrate(self._adv_dev["mac"])
        elif act in ("ble_led", "ir_led"):
            self._led_mac = self._adv_dev["mac"]
            self._led_ir = (act == "ir_led")
            self.session.openWithCallback(self._colorChosen, ChoiceBox, title=_("LED Color"), list=LED_COLORS)

    def _colorChosen(self, choice):
        if not choice:
            return
        r, g, b = choice[1]
        self.bridge.set_led(self._led_mac, self._led_ir, r, g, b)

    def _onRed(self):
        if not os.path.exists("/usr/sbin/flash-nrf52"):
            return
        self.session.openWithCallback(
            self._confirmFlash,
            MessageBox,
            _("Your Dreambox bluetooth receiver firmware will be updated.\nInstall the latest firmware now?"),
            type=MessageBox.TYPE_YESNO,
            windowTitle=_("Update Bluetooth Receiver Firmware?")
        )

    def _confirmFlash(self, answer):
        if not answer:
            return
        self["description"].setText(_("Flashing firmware... DO NOT TURN OFF YOUR DREAMBOX!"))
        self.console = eConsoleAppContainer()
        self.console.appClosed.append(self._flashDone)
        self.console.execute("/usr/sbin/flash-nrf52 --program --force --verify --start")

    def _flashDone(self, retval):
        self["description"].setText(_("Firmware update finished (code %d)") % retval)
        self._reload(scan=False)

def main(session, **kwargs):
    session.open(InputDeviceManagement)

def menu(menuid, **kwargs):
    if menuid == "setup":
        return [(_("Input devices"), main, "dreambox_rcu", 45)]
    return []

def Plugins(**kwargs):
    autostart(0)
    return [
        PluginDescriptor(
            name=_("Input devices"),
            description=_("Dreambox Bluetooth LE Remote Control setup"),
            where=PluginDescriptor.WHERE_MENU,
            fnc=menu,
        ),
        PluginDescriptor(
            name=_("Input devices"),
            description=_("Dreambox Bluetooth LE Remote Control setup"),
            where=PluginDescriptor.WHERE_PLUGINMENU,
            fnc=main,
        ),
    ]

def autostart(reason, **kwargs):
    if reason == 0:
        bridge = DreamBleBridge()
        for mac in bridge.get_bound_macs():
            bridge.connect(mac, True)
