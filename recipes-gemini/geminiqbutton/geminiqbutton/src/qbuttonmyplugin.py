# -*- coding: utf-8 -*-
from .qbuttontools import *
from .qbuttontools import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox

from Screens.Screen import Screen
from Components.Pixmap import Pixmap
from Components.Sources.List import List
from Components.ActionMap import ActionMap

class QbuttonMymenu(Screen):
    def __init__(self, session, menutype, titlename):
        Screen.__init__(self, session)
        self.skinName = "QbuttonMenu"

        self["actions"] = ActionMap(["GActions"],
        {
            "menu": self.KeyMenu,
            "ok": self.KeyOk,
            "exit": self.KeyExit
        }, -1)

        self["list"] = List()
        self["LogoSpinner"] = Pixmap()
        self["PixmapMenu"] = Pixmap()

        self.__newConfig = False
        self.__menutype = menutype
        self.__titlename = titlename
        self.onLayoutFinish.append(self.__firstStart)

    def KeyExit(self, val=None):
        if self.__newConfig:
            saveQbuttonMyPlugin(self.pluginlist, self.__configFile)
        if len(self.pluginlist) > 1 and self.__menutype == "myplugin1":
            gpconfset.geminiqbutton.lastindex1.setValue(self["list"].getIndex())
        if len(self.pluginlist) > 1 and self.__menutype == "myplugin2":
            gpconfset.geminiqbutton.lastindex2.setValue(self["list"].getIndex())

        gpconfset.geminiqbutton.save()
        self.close(val)
        cleanModul(__name__, QBUTTONDEBUG)

    def __firstStart(self):
        self["LogoSpinner"].setPixmap(myLoadPixmap("gpicon_quickbutton.svg", QBUTTON_IMAGES))
        self.setTitle(_(self.__titlename))
        self.__configFile = QP_CONFIG_MYPLUGIN1
        if self.__menutype == "myplugin2":
            self.__configFile = QP_CONFIG_MYPLUGIN2

        self.pluginlist = readQbuttonMyPlugin(self.__configFile)
        self.__fillist(True)

    def __fillist(self, firststart=False):
        index = self["list"].getIndex()
        tlist = []
        for x in self.pluginlist:
            tlist.append((x, x.name, x.description))
        self["list"].setList(tlist)

        if firststart and self.__menutype == "myplugin1":
            self["list"].setIndex(gpconfset.geminiqbutton.lastindex1.getValue())
        elif firststart and self.__menutype == "myplugin2":
            self["list"].setIndex(gpconfset.geminiqbutton.lastindex2.getValue())
        else:
            self["list"].setIndex(index)

    def KeyOk(self):
        sel = self["list"].getCurrent()
        if sel:
            self.KeyExit(sel[0])

    def __functionCallback(self, what=None):
        if what is None:
            return
        self.__newConfig = True
        self.pluginlist.append(what[1])
        self.__fillist(False)

    def KeyMenu(self):
        menu = []
        menu.append((_("Add"), "add"))
        sel = self["list"].getCurrent()
        if sel:
            menu.append((_("Remove"), "remove", sel[0]))
        if len(self.pluginlist) > 1:
            menu.append((" ", "----"))
            menu.append((_("upward"), "upward"))
            menu.append((_("downward"), "downward"))
        self.session.openWithCallback(self.__menuCallback, GeminiCBox, menu, text=_("Plugin") + "...", custom_animation=searchAnimation("gcomm_menu_screen"))

    def __menuCallback(self, what=None):
        if what is None:
            return
        self.__newConfig = True

        if what[1] == "add":
            menu = []
            for p in getAllEnigmaPlugins():
                menu.append((p.name, p))
            self.session.openWithCallback(self.__functionCallback, GeminiCBox, menu, custom_animation=searchAnimation("gcomm_menu_screen"))
            return
        elif what[1] == "remove":
            try:
                self.pluginlist.remove(what[2])
                self.__fillist()
            except Exception as e:
                Log.e(e)
            return

        try:
            sel = self["list"].getCurrent()[0]
            index = self["list"].getIndex()
            self.pluginlist.pop(index)
            if what[1] == "upward":
                if index <= 0:
                    self.pluginlist.append(sel)
                else:
                    self.pluginlist.insert(index - 1, sel)
                self["list"].moveSelection("moveUp")
            elif what[1] == "downward":
                if index >= len(self.pluginlist):
                    self.pluginlist.insert(0, sel)
                else:
                    self.pluginlist.insert(index + 1, sel)
                self["list"].moveSelection("moveDown")
            self.__fillist()
        except Exception as e:
            Log.e(e)
