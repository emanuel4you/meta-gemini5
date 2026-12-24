# -*- coding: utf-8 -*-
from .gscamtools import *
from .gscamtools import _
from .gVersion import gVersion

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiTBox, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen

from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction

class Camswitch(CaidLists, GPTileListScreen, GeminiSpinner):
    def __init__(self, session):
        CaidLists.__init__(self, session)
        GPTileListScreen.__init__(self, session, "gcommanderlist_list_small")
        self.__MainPic = myLoadPixmap("gpicon_camd.svg", GSCAM_IMAGES)
        GeminiSpinner.__init__(self, self, self.__MainPic)

    def getRunning(self):
        return False

    def InternExit(self, restart, force=False):
        del self.picLoads
        del self.picLoads_conn
        self.close()
        cleanModul(__name__, GSCAMDEBUG)

    def firstStart(self):
        self["HighlightTitle"].setText("%s v%s" % (_("Camd Manager"), gVersion))
        self.setSpinnerLogo()
        self.__ciPic = myLoadPixmap("cimodul.svg", GSCAM_IMAGES)
        self.__camdPic = myLoadPixmap("camd.svg", GSCAM_IMAGES)
        self.__activPic = myLoadPixmap("activ.svg", GCOMM_IMAGES)

        self["Icon0"].setPixmap(myLoadPixmap("info_neutral.svg", GCOMM_IMAGES))
        self["Icon1"].setPixmap(myLoadPixmap("ok_green.svg", GCOMM_IMAGES))
        self["Icon2"].setPixmap(myLoadPixmap("reload_yellow.svg", GCOMM_IMAGES))
        self["Icon3"].setPixmap(myLoadPixmap("menu_blue.svg", GCOMM_IMAGES))

        self.itemlist = readCamdjsons()
        index = 0
        count = 0
        for x in self.itemlist:
            if x['binary'] == gpconfset.gcammanager.currentbinary.getValue():
                index = count
            count += 1
        self.NaviIndex[0] = index
        self.WidgetList.clear()
        self.fillWidgetList()

    def setScreenIcons(self, item):
        if item.get('binary') != "none" and gpconfset.gcammanager.currentbinary.getValue() == item.get('binary'):
            self["Icon0"].show()
            self["Icon2"].show()
        else:
            self["Icon0"].hide()
            self["Icon2"].hide()
        if item.get('binary') == "none":
            self.setLCDWidgets("PictureLCD", self.__ciPic)
        else:
            self.setLCDWidgets("PictureLCD", self.__camdPic)
        self.setLCDWidgets("LabelLCDTitle", "%s" % (str(item['name'])))

    def setTitleListProgressSym(self, item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=None):
        if widget_pic:
            if item.get('binary') == "none":
                self[widget_pic].setPixmap(self.__ciPic)
            else:
                self[widget_pic].setPixmap(self.__camdPic)
            self[widget_pic].show()
        if widget_symbol:
            if item['binary'] == gpconfset.gcammanager.currentbinary.getValue():
                self[widget_symbol].setPixmap(self.__activPic)
                self[widget_symbol].show()
        if widget_text_list:
            self[widget_text_list].setText(str(item['name']))
            self[widget_text_list].show()
        if widget_desc_list:
            text = _("deactivated")
            if item['binary'] == gpconfset.gcammanager.currentbinary.getValue():
                text = _("activated")
            self[widget_desc_list].setText(text)
            self[widget_desc_list].show()

    def KeyInfo(self):
        item = self.getCurrentEntry()
        if item and item.get('binary') != "none":
            if gpconfset.gcammanager.currentbinary.getValue() == item['binary']:
                if ProcessRunning(gpconfset.gcammanager.currentbinary.value):
                    com = CamdServiceCommand("status", item)
                    if len(com) > 1:
                        self.session.open(GeminiTBox, com[1], iconPic=self.__MainPic, titletext=str(item['name']), skinname="GeminiTBoxBig", custom_animation=searchAnimation("gcomm_text_box_big"))

    def KeyOk(self):
        self.KeyGreen()

    def KeyGreen(self):
        item = self.getCurrentEntry()
        if item:
            if item['binary'] != gpconfset.gcammanager.currentbinary.getValue():
                gpconfset.gcammanager.currentbinary.setValue(item['binary'])
                gpconfset.gcammanager.save()
                CheckRunningCamd()
                self.WidgetList.clear()
                self.fillWidgetList()

    def KeyRed(self):
        self.KeyYellow()

    def KeyYellow(self):
        def __CallbackAsk(item=None, isok=None):
            if isok is True:
                if ProcessRunning(item['binary']):
                    val = CamdServiceCommand("restart", item)
                    if len(val) and val[0] == 0:
                        self.session.open(MessageBox, _("Restarted"), MessageBox.TYPE_INFO, timeout=5)

        item = self.getCurrentEntry()
        if item and gpconfset.gcammanager.currentbinary.getValue() == item['binary']:
            self.session.openWithCallback(boundFunction(__CallbackAsk, item), MessageBox, "%s %s?" % (_("Restart"), str(item['name'])))

    def ExternMenu(self, menu):
        menu.append(("PID/ID %s" % (_("List")), "caidlist"))
        menu.append(("ECM %s" % (_("Information")), "ecminfo"))

    def ExtMenuCallback(self, what=None):
        if what[1] == "caidlist":
            activeCaidList = self.ReadCamdFile()
            ServiceInfos = self.getServiceInfos()
            if len(ServiceInfos):
                text = ""
                for x in ServiceInfos:
                    if len(x) != 3 or x[1] is None:
                        continue
                    text += "%s\t%04X (%dd)\n" % (x[0], x[1], x[1])
                text += "\n"
                for x in ServiceInfos:
                    if len(x) != 2:
                        continue
                    found = ""
                    caid = "%04X" % x[0]
                    pid = "%04X" % x[1]
                    if activeCaidList[0] and activeCaidList[1]:
                        if hex(int(activeCaidList[0], 16)) == hex(int(caid, 16)) and hex(int(activeCaidList[1], 16)) == hex(int(pid, 16)):
                            found = " *"
                    text += "CAID: %s%s\tPID: %s   %s\n" % (caid, found, pid, self.getCaidName(caid))
                self.session.open(GeminiTBox, text, iconPic=self.__MainPic, titletext="PID/ID %s" % _("List"), custom_animation=searchAnimation("gcomm_text_box"))
            else:
                self.session.open(MessageBox, _("no Caids found"), MessageBox.TYPE_ERROR, timeout=5)
        elif what[1] == "ecminfo":
            activeCaidList = self.ReadCamdFile()
            if len(activeCaidList[3]):
                self.session.open(MessageBox, activeCaidList[3], MessageBox.TYPE_INFO, timeout=20)
            else:
                self.session.open(MessageBox, _("%s not found") % "ecm.info", MessageBox.TYPE_ERROR, timeout=5)
