# -*- coding: utf-8 -*-
from .qbuttontools import *
from .qbuttontools import _
from .gVersion import gVersion
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Sources.List import List
from Components.ActionMap import ActionMap
from Components.Pixmap import Pixmap

class QbuttonSettings(Screen):
    def __init__(self, session):
        Screen.__init__(self, session)
        self.skinName = "QbuttonMain"

        self["actions"] = ActionMap(["GActions"],
        {
            "ok": self.KeyOk,
            "menu": self.KeyMenu,
            "blue": self.KeyMenu,
            "exit": self.KeyExit
        }, -1)

        self["list"] = List()
        self["LogoSpinner"] = Pixmap()
        self["PixmapMenu"] = Pixmap()

        self.__newConfig = False
        self.__qbuttonlist = readQbuttonConfig()
        self.__keypic = myLoadPixmap("qb_key.svg", QBUTTON_IMAGES)
        self.onLayoutFinish.append(self.layoutFinished)

    def layoutFinished(self):
        self["LogoSpinner"].setPixmap(myLoadPixmap("gpicon_quickbutton.svg", QBUTTON_IMAGES))
        self.setTitle(_("Quickbutton") + " v" + gVersion)
        self.__fillList()

    def KeyExit(self):
        if self.__newConfig:
            writeQbuttonConfig(self.__qbuttonlist)
        self.close()
        cleanModul(__name__, QBUTTONDEBUG)

    def __fillList(self):
        index = self["list"].getIndex()
        mlist = []
        for x in self.__qbuttonlist:
            pic = self.__keypic
            val = x['key'].split("_")
            keytext = val[0]
            if len(val) == 1:
                text = "%s: %s" % (_("Key"), _(keytext))
            else:
                text = "%s: %s %s" % (_("Key"), _(keytext), _("long"))

            if keytext == "blue":
                pic = myLoadPixmap("qb_blue.svg", QBUTTON_IMAGES)
                keytext = ""
            elif keytext == "yellow":
                pic = myLoadPixmap("qb_yellow.svg", QBUTTON_IMAGES)
                keytext = ""
            elif keytext == "green":
                pic = myLoadPixmap("qb_green.svg", QBUTTON_IMAGES)
                keytext = ""
            elif keytext == "red":
                pic = myLoadPixmap("qb_red.svg", QBUTTON_IMAGES)
                keytext = ""
            elif keytext == "bouquetup":
                keytext = "Bo. up"
                text = "%s: %s %s" % (_("Key"), _("Bouquet"), _("up"))
            elif keytext == "bouquetdown":
                keytext = "Bo. down"
                text = "%s: %s %s" % (_("Key"), _("Bouquet"), _("down"))
            elif keytext == "historyNext":
                keytext = "History >"
                text = "%s: >" % (_("Key"))
            elif keytext == "historyBack":
                keytext = "History <"
                text = "%s: <" % (_("Key"))
            elif keytext == "mainMenu":
                keytext = "Menu"
                text = "%s: %s" % (_("Key"), _("Menu"))

            ext1text = _("default") + " - " + _(x['default'])
            ext2text = _("current") + " - " + _("nothing")
            if x['func'] != "":
                ext2text = _("current") + " - " + _(x['func'])

            mlist.append((x, pic, ext1text, text, keytext, ext2text))

        self["list"].setList(mlist)
        self["list"].setIndex(index)

    def KeyOk(self):
        sel = self["list"].getCurrent()
        if not sel or not sel[0]:
            return

        menu = []
        menu.append((_("nothing"), "nothing", "qconfig"))
        menu.append((" ", "----"))
        for x in readQbuttonConfig(loadfunction=True):
            if x.get('menu'):
                menu.append((" ", "----"))
            else:
                menu.append((_(x['func']), x, "qconfig"))
        for p in getAllEnigmaPlugins():
            menu.append((p.name, p, "plugins"))

        self.session.openWithCallback(self.__functionCallback, GeminiCBox, menu, custom_animation=searchAnimation("gcomm_menu_screen"))

    def __functionCallback(self, what=None):
        if what is None or len(what) == 2:
            return
        self.__newConfig = True
        if what[2] == "qconfig":
            index = self["list"].getIndex()
            entry = self.__qbuttonlist[index]
            if what[1] == "nothing":
                entry["func"] = ""
                entry["code"] = ""
                entry["module"] = ""
                entry["screen"] = ""
                entry["path"] = ""
            else:
                entry["func"] = what[1]["func"]
                entry["code"] = what[1]["code"]
                entry["module"] = what[1]["module"]
                entry["screen"] = what[1]["screen"]
                entry["path"] = what[1]["path"]
            self.__qbuttonlist[index] = entry
            self.__fillList()
        elif what[2] == "plugins":
            index = self["list"].getIndex()
            entry = self.__qbuttonlist[index]
            entry['func'] = what[1].name
            entry["code"] = ""
            entry["module"] = ""
            entry["screen"] = ""
            entry['path'] = what[1].path
            self.__qbuttonlist[index] = entry
            self.__fillList()

    def KeyMenu(self):
        menu = []
        menu.append((_("reset all Quickbutton settings"), "reset"))
        menu.append((_("use Neutrino settings"), "neutrino"))
        self.session.openWithCallback(self.__menuCallback, GeminiCBox, menu, custom_animation=searchAnimation("gcomm_menu_screen"))

    def __menuCallback(self, what=None):
        if what is None:
            return
        if what[1] == "reset":
            self.session.openWithCallback(self.__CallbackAsk, MessageBox, _("Are you sure?\n")[:-1])
        elif what[1] == "neutrino":
            function = readQbuttonConfig(loadfunction=True)
            for x in self.__qbuttonlist:
                if x['neutrino'] != "":
                    x["func"] = ""
                    x["code"] = ""
                    x["module"] = ""
                    x["screen"] = ""
                    x["path"] = ""
                    if x['neutrino'] != "nothing":
                        x['func'] = x['neutrino']
                        for y in function:
                            if y['func'] == x['func']:
                                x["code"] = y["code"]
                                x["module"] = y["module"]
                                x["screen"] = y["screen"]
                                x["path"] = y["path"]
            self.__newConfig = True
            self.__fillList()

    def __CallbackAsk(self, isok=None):
        if isok is True:
            self.__qbuttonlist = readQbuttonConfig(orgforce=True)
            self.__newConfig = True
            self.__fillList()
