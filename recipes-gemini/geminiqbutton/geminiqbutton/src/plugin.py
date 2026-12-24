# -*- coding: utf-8 -*-
import inspect
from .qbuttontools import *
from .qbuttontools import _

from Plugins.Plugin import PluginDescriptor
from Tools.BoundFunction import boundFunction
from Components.config import config, ConfigSubsection, ConfigInteger
from Screens.InfoBarGenerics import InfoBarPlugins
from Screens.InfoBar import InfoBar
from Screens.HelpMenu import HelpableScreen
from skin import loadSkin
from enigma import getDesktop

gpconfset.geminiqbutton = ConfigSubsection()
gpconfset.geminiqbutton.lastindex1 = ConfigInteger(default=0)
gpconfset.geminiqbutton.lastindex2 = ConfigInteger(default=0)

if getDesktop(0).size().width() == 2560 and pathExists(QBUTTON_PATH + "skin_2560.xml") and isAIOImage:
    loadSkin(QBUTTON_PATH + "skin_2560.xml")
elif getDesktop(0).size().width() == 1920 and pathExists(QBUTTON_PATH + "skin_1920.xml"):
    loadSkin(QBUTTON_PATH + "skin_1920.xml")
else:
    loadSkin(QBUTTON_PATH + "skin.xml")

baseInfoBarPlugins__init__ = None
baseHelpableScreen__init__ = None
StartOnlyOneTime = False

def startPlugins(session, p):
    if p:
        args = inspect.getfullargspec(p.__call__).args
        if len(args) == 2 and 'servicelist' in args:
            import Screens.InfoBar
            p(session=session, servicelist=Screens.InfoBar.InfoBar.instance.servicelist)
        else:
            p(session=session)

def quickSelectGlobal(self, key=None, callback=None):
    if key:
        if key == "green":
            service = self.session.nav.getCurrentService()
            subservices = service and service.subServices()
            n = subservices and subservices.getNumberOfSubservices()
            if n and n > 0:
                InfoBar.instance.subserviceSelection()
                return

        qlist = readQbuttonConfig(key)
        if len(qlist) == 1:
            entry = qlist[0]
            try:
                if entry['code'] != "":
                    if entry['code'] == "myplugin1" or entry['code'] == "myplugin2":
                        from .qbuttonmyplugin import QbuttonMymenu
                        self.session.openWithCallback(boundFunction(startPlugins, self.session), QbuttonMymenu, entry['code'], entry['func'])
                    elif entry['code'] == "switchRadioTV":
                        if config.servicelist.lastmode.value == "tv":
                            InfoBar.instance.showRadio()
                            if config.usage.e1like_radio_mode.value is True:
                                InfoBar.instance.servicelist.close(None)
                        else:
                            InfoBar.instance.showTv()
                            InfoBar.instance.servicelist.close(None)
                    else:
                        exec(entry['code'], globals(), locals())
                elif entry['path'] != "":
                    p = selectEnigmaPlugin(entry['path'], entry['func'])
                    startPlugins(self.session, p)
                elif entry['screen'] != "" and entry['module'] != "":
                    ns = {"self": self}
                    screen_cls = entry['screen'].split(',', 1)[0].strip()
                    exec(f"from {entry['module']} import {screen_cls}", globals(), ns)
                    if callback is not None:
                        exec(f"self.session.openWithCallback(self.execQBCallback, {entry['screen']})", globals(), ns)
                    else:
                        exec(f"self.session.open({entry['screen']})", globals(), ns)
            except Exception as e:
                Log.e(e)
        else:
            Log.w("Qbutton %s not found" % key)

def InfoBarPlugins__init__(self):
    global StartOnlyOneTime
    if not StartOnlyOneTime:
        StartOnlyOneTime = True

        self["QuickButtonActions"] = MQBActionMap(["QuickButtonActions"],
            {
                "ok": self.quickSelectGlobal,
                "ok_long": self.quickSelectGlobal,
                "red": self.quickSelectGlobal,
                "red_long": self.quickSelectGlobal,
                "green": self.quickSelectGlobal,
                "green_long": self.quickSelectGlobal,
                "yellow": self.quickSelectGlobal,
                "yellow_long": self.quickSelectGlobal,
                "blue": self.quickSelectGlobal,
                "blue_long": self.quickSelectGlobal,
                "pvr": self.quickSelectGlobal,
                "pvr_long": self.quickSelectGlobal,
                "radio": self.quickSelectGlobal,
                "radio_long": self.quickSelectGlobal,
                "tv": self.quickSelectGlobal,
                "tv_long": self.quickSelectGlobal,
                "audio": self.quickSelectGlobal,
                "historyNext": self.quickSelectGlobal,
                "historyBack": self.quickSelectGlobal,
                "text": self.quickSelectGlobal,
                "text_long": self.quickSelectGlobal,
                "info": self.quickSelectGlobal,
                "info_long": self.quickSelectGlobal,
                "left": self.quickSelectGlobal,
                "right": self.quickSelectGlobal,
                "up": self.quickSelectGlobal,
                "down": self.quickSelectGlobal,
                "bouquetup": self.quickSelectGlobal,
                "bouquetdown": self.quickSelectGlobal,
                "exit": self.quickSelectGlobal,
                "mainMenu": self.quickSelectGlobal,
                'help_long': self.quickSelectGlobal
            })

        try:
            if QP_OtherOkApplication:
                self["QuickButtonActions"].remove("ok")
                self["QuickButtonActions"].remove("ok_long")
            else:
                self["ShowHideActions"].enabled = False

            if QP_HbbtvApplication:
                self["HbbtvActions"].setEnabled(False)

            self["TeletextActions"].enabled = False
            self["actions"].enabled = False
            self["MenuActions"].enabled = False
        except Exception as e:
            Log.e(e)
    else:
        InfoBarPlugins.__init__ = InfoBarPlugins.__init__
        InfoBarPlugins.quickSelectGlobal = None

    baseInfoBarPlugins__init__(self)

def HelpableScreen__init__(self):
    self["helpActions"] = ActionMap(['QuickButtonActions'],
    {
        "help": self.showHelp,
    })

def autostart(reason, **kwargs):
    global baseInfoBarPlugins__init__
    global baseHelpableScreen__init__
    if reason == 0 and "session" in kwargs and pathExists(QP_CONFIG):
        if baseInfoBarPlugins__init__ is None:
            baseInfoBarPlugins__init__ = InfoBarPlugins.__init__
        InfoBarPlugins.__init__ = InfoBarPlugins__init__
        if baseHelpableScreen__init__ is None:
            baseHelpableScreen__init__ = HelpableScreen.__init__
        HelpableScreen.__init__ = HelpableScreen__init__
        InfoBarPlugins.quickSelectGlobal = quickSelectGlobal

def main(session, **kwargs):
    from .qbuttonscreen import QbuttonSettings
    session.open(QbuttonSettings)

def Plugins(**kwargs):
    list = []
    list.append(PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=autostart))
    list.append(PluginDescriptor(name=_("Quickbutton"), description=_("Quickbutton Settings"), where=PluginDescriptor.WHERE_PLUGINMENU, fnc=main, icon="images/icon_quickbutton.svg"))
    return list
