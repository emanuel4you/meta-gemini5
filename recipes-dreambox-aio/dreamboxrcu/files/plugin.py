import ctypes
import os
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ActionMap import ActionMap
from Components.Sources.List import List
from Components.Sources.StaticText import StaticText
from enigma import eConsoleAppContainer, eTimer

LIB_PATH = "/usr/lib/libdreamble.so"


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

    def query(self, scan=False):
        if not self.available():
            return []
        buf = ctypes.create_string_buffer(4096)
        self.lib.dreamble_query(1 if scan else 0, buf, len(buf))
        raw = buf.value.decode("utf-8", errors="ignore")
        devices = {}
        for line in raw.splitlines():
            parts = line.split("|")
            if len(parts) < 3:
                continue
            tag, mac, val = parts[0], parts[1], parts[2]
            dev = devices.setdefault(mac, {"mac": mac, "name": "Dreambox BLE RCU", "conn": False, "bat": None, "rssi": None})
            if tag == "DEV":
                dev["conn"] = (val == "CONN=1")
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
        return self.lib.dreamble_connect(mac.encode("utf-8"), 1 if state else 0)

    def vibrate(self, mac):
        if not self.available():
            return -1
        return self.lib.dreamble_vibrate(mac.encode("utf-8"))


class DreamboxRcuScreen(Screen):
    skin = """
    <screen name="DreamboxRcuScreen" position="center,center" size="920,540" title="Dreambox BT-Fernbedienung (BLE)">
        <widget source="status" render="Label" position="20,15" size="880,35" font="Regular;22" />
        <widget source="list" render="Listbox" position="20,60" size="880,390" scrollbarMode="showOnDemand">
            <convert type="TemplatedMultiContent">
                {"template": [
                    MultiContentEntryText(pos=(15, 8), size=(420, 32), font=0, text=1),
                    MultiContentEntryText(pos=(15, 42), size=(420, 26), font=1, text=2),
                    MultiContentEntryText(pos=(450, 22), size=(410, 32), font=0, flags=RT_HALIGN_RIGHT, text=3),
                ],
                "fonts": [gFont("Regular", 24), gFont("Regular", 19)],
                "itemHeight": 76}
            </convert>
        </widget>
        <widget source="key_red" render="Label" position="20,475" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#9f1313" transparent="0" />
        <widget source="key_green" render="Label" position="245,475" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#1f771f" transparent="0" />
        <widget source="key_yellow" render="Label" position="470,475" size="210,45" font="Regular;21" halign="center" valign="center" backgroundColor="#a08500" transparent="0" />
        <widget source="key_blue" render="Label" position="695,475" size="205,45" font="Regular;21" halign="center" valign="center" backgroundColor="#18188b" transparent="0" />
    </screen>"""

    def __init__(self, session):
        Screen.__init__(self, session)
        self.bridge = DreamBleBridge()
        self["status"] = StaticText(_("Bereit"))
        self["list"] = List([])
        self["key_red"] = StaticText(_("Schliessen"))
        self["key_green"] = StaticText(_("BLE Scannen"))
        self["key_yellow"] = StaticText(_("Vibrieren"))
        self["key_blue"] = StaticText(_("Koppeln / Trennen"))

        self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "MenuActions"], {
            "cancel": self.close,
            "red": self.close,
            "green": self.startScan,
            "yellow": self.vibrateSelected,
            "blue": self.toggleConnect,
            "ok": self.toggleConnect,
            "menu": self.flashFirmware,
        }, -1)

        self.timer = eTimer()
        self.timer.callback.append(self.doRefresh)
        self.onLayoutFinish.append(self.scheduleRefresh)

    def scheduleRefresh(self):
        if not self.bridge.available():
            self["status"].setText(_("/dev/ble oder libdreamble.so nicht verfuegbar"))
            return
        self["status"].setText(_("Lese BLE-Geraete..."))
        self.timer.start(100, True)

    def doRefresh(self, scan=False):
        devs = self.bridge.query(scan=scan)
        entries = []
        for d in devs:
            state = _("Verbunden") if d["conn"] else _("Getrennt")
            if d["bat"] is not None:
                state += " | %d%%" % d["bat"]
            elif d["rssi"] is not None:
                state += " | %d dBm" % d["rssi"]
            entries.append((d, d["name"], d["mac"], state))
        self["list"].setList(entries)
        if entries:
            self["status"].setText(_("%d Dreambox BLE-Geraet(e) gefunden (MENUE = nRF52 Firmware)") % len(entries))
        else:
            self["status"].setText(_("Keine BLE-RCU gefunden - Gruen druecken zum Scannen (Pairing: OK + Menu auf RCU halten)"))

    def startScan(self):
        self["status"].setText(_("Scanne nach Dreambox BT-Fernbedienung (4s)..."))
        self.doRefresh(scan=True)

    def toggleConnect(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        dev = cur[0]
        target = not dev["conn"]
        self["status"].setText(_("Verbinde %s...") % dev["mac"] if target else _("Trenne %s...") % dev["mac"])
        self.bridge.connect(dev["mac"], target)
        self.doRefresh(scan=False)

    def vibrateSelected(self):
        cur = self["list"].getCurrent()
        if not cur:
            return
        dev = cur[0]
        self.bridge.vibrate(dev["mac"])
        self["status"].setText(_("Vibrationssignal an %s gesendet") % dev["mac"])

    def flashFirmware(self):
        if not os.path.exists("/usr/sbin/flash-nrf52"):
            self.session.open(MessageBox, _("flash-nrf52 nicht installiert!"), MessageBox.TYPE_ERROR)
            return
        self.session.openWithCallback(self._confirmFlash, MessageBox, _("nRF52 Frontprozessor-Firmware aktualisieren?"), MessageBox.TYPE_YESNO)

    def _confirmFlash(self, answer):
        if not answer:
            return
        self["status"].setText(_("Flashe nRF52 Firmware... Bitte Box NICHT ausschalten!"))
        self.console = eConsoleAppContainer()
        self.console.appClosed.append(self._flashDone)
        self.console.execute("/usr/sbin/flash-nrf52 --program --force --verify --start")

    def _flashDone(self, retval):
        self["status"].setText(_("nRF52 Firmware-Update beendet (Code %d)") % retval)
        self.doRefresh(scan=False)


def main(session, **kwargs):
    session.open(DreamboxRcuScreen)


def menu(menuid, **kwargs):
    if menuid == "setup":
        return [(_("Dreambox BT-Fernbedienung"), main, "dreambox_rcu", 45)]
    return []


def Plugins(**kwargs):
    return [
        PluginDescriptor(
            name=_("Dreambox BT-Fernbedienung"),
            description=_("Kopplung und Verwaltung der Dreambox BLE-Fernbedienung"),
            where=PluginDescriptor.WHERE_MENU,
            fnc=menu,
        ),
        PluginDescriptor(
            name=_("Dreambox BT-Fernbedienung"),
            description=_("Kopplung und Verwaltung der Dreambox BLE-Fernbedienung"),
            where=PluginDescriptor.WHERE_PLUGINMENU,
            fnc=main,
        ),
    ]
