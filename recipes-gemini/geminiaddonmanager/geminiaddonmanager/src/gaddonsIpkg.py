# -*- coding: utf-8 -*-
from .gaddontools import *
from .gaddontools import _

from Components.ActionMap import ActionMap
from Components.Ipkg import IpkgComponent
from Components.Label import Label
from Components.Slider import Slider
from Components.ScrollLabel import ScrollLabel
from Components.Pixmap import MultiPixmap
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from enigma import eTimer

class ScreenIpkg(Screen):
    LOGFILE = "/data/gemini-opkg.log"

    def __init__(self, session, cmdList=[]):
        Screen.__init__(self, session)
        self.skinName = ["ext" + self.__class__.__name__, self.__class__.__name__]

        self.sliderPackages = {}
        self.packages = 0
        self.error = 0
        self.processed_packages = []
        self.runningCmd = None
        self.cache = None
        self.kernelmodulesinstalled = False
        self.notInstalled = False

        self.activity = 0
        self.activityTimer = eTimer()
        if hasattr(self.activityTimer, "callback"):
            self.activityTimer.callback.append(self.__doActivityTimer)
        else:
            self.activityTimer_conn = self.activityTimer.timeout.connect(self.__doActivityTimer)

        self.ipkg = IpkgComponent()
        self.ipkg.addCallback(self.__ipkgCallback)
        if hasattr(self.ipkg.cmd.dataAvail, "append"):
            self.ipkg.cmd.dataAvail.append(self.__cmdData)
        else:
            self.ipkg.cmd_dataAvail_conn = self.ipkg.cmd.dataAvail.connect(self.__cmdData)

        statustest = _("Please wait...")
        isUpdate = ""
        self.cmdList = []
        for x in cmdList:
            if x[0] == IPKG_UPDATE:
                self.cmdList.append((IpkgComponent.CMD_UPDATE, ""))
                isUpdate = _("Trying to download a new packetlist. Please wait...")
                statustest = ""
            elif x[0] == IPKG_INSTALL:
                self.cmdList.append((IpkgComponent.CMD_INSTALL, {"package": x[1]}))
            elif x[0] == IPKG_REMOVE:
                self.cmdList.append((IpkgComponent.CMD_REMOVE, {"package": x[1], "autoremove": True}))
            elif x[0] == IPKG_UPGRADE:
                self.cmdList.append((IpkgComponent.CMD_UPGRADE, {"use_maintainer": False, "test_only": False}))
            elif x[0] in (IPKG_INSTALL_LOCAL, IPKG_AUTOREMOVE, IPKG_REPAIR):
                self.cmdList.append((x[0], x[1]))

        self.scrolllabel = ScrollLabel()
        self["scrolltext"] = self.scrolllabel
        self.slider = Slider(0, len(self.cmdList))
        self["slider"] = self.slider
        self.activityslider = Slider(0, 100)
        self["activityslider"] = self.activityslider
        self.status = Label(statustest)
        self["status"] = self.status
        self.package = Label(isUpdate)
        self["package"] = self.package
        self["TextBlue"] = Label("")
        self["PixmapBlue"] = MultiPixmap()

        self["actions"] = ActionMap(["GActions"],
        {
            "ok": self.exit,
            "exit": self.exit,
            "blue": self.savelog,
            "up": self.scrolllabel.pageUp,
            "down": self.scrolllabel.pageDown,
        }, -1)

        self.runNextCmd()
        self.setTitle("%s-%s" % (_("Package"), _("Manager")))

    def __cmdData(self, data):
        if isinstance(data, bytes):
            data = data.decode("utf-8", errors="replace")
        self.scrolllabel.appendText(data)
        self.scrolllabel.lastPage()
        if 'kernel-module' in data:
            self.kernelmodulesinstalled = True

        if self.cache is None:
            self.cache = data
        else:
            self.cache += data

        if '\n' in data:
            splitcache = self.cache.split('\n')
            if self.cache[-1] == '\n':
                iteration = splitcache
                self.cache = None
            else:
                iteration = splitcache[:-1]
                self.cache = splitcache[-1]
            for mydata in iteration:
                if mydata != '':
                    self.ipkg.parseLine(mydata)
                    if mydata.endswith('is not installed.'):
                        self.notInstalled = True

    def runNextCmd(self):
        if self.runningCmd is None:
            self.runningCmd = 0
        else:
            self.runningCmd += 1

        if len(self.cmdList) - 1 < self.runningCmd:
            self.activityslider.setValue(0)
            self.slider.setValue(len(self.cmdList))
            self.package.setText("")
            self.status.setText(_("Done - Installed, upgraded or removed %d packages with %d errors") % (self.packages, self.error))

            logtext = self.scrolllabel.getText()
            if logtext and len(logtext):
                self["TextBlue"].setText(_("Create log-file '%s'?") % self.LOGFILE)
                self["PixmapBlue"].setPixmapNum(1)
            return False
        else:
            cmd = self.cmdList[self.runningCmd]
            if cmd[0] == IPKG_INSTALL_LOCAL:
                if self.ipkg.cmd.execute("opkg install --force-overwrite '%s'" % (cmd[1])):
                    self.ipkg.cmdFinished(-1)
                else:
                    self.packages += 1
            elif cmd[0] == IPKG_AUTOREMOVE:
                if self.ipkg.cmd.execute("opkg autoremove"):
                    self.ipkg.cmdFinished(-1)
                else:
                    self.packages += 1
            elif cmd[0] == IPKG_REPAIR:
                if self.ipkg.cmd.execute("opkg configure"):
                    self.ipkg.cmdFinished(-1)
                else:
                    self.packages += 1
            else:
                self.slider.setValue(self.runningCmd)
                self.ipkg.startCmd(cmd[0], args=cmd[1])
                self.startActivityTimer()

    def __doActivityTimer(self):
        if not self.ipkg.isRunning():
            self.stopActivityTimer()
        else:
            self.activity += 1
            if self.activity == 100:
                self.activity = 0
            self.activityslider.setValue(self.activity)

    def startActivityTimer(self):
        self.activityTimer.start(100, False)

    def stopActivityTimer(self):
        self.activityTimer.stop()

    def __ipkgCallback(self, event, param):
        if event == IpkgComponent.EVENT_DOWNLOAD:
            self.status.setText(_("Downloading"))
        elif event == IpkgComponent.EVENT_UPGRADE:
            if param in self.sliderPackages:
                self.slider.setValue(self.sliderPackages[param])
            self.package.setText(param)
            self.status.setText(_("Upgrading"))
            if param not in self.processed_packages:
                self.processed_packages.append(param)
                self.packages += 1
        elif event == IpkgComponent.EVENT_INSTALL:
            self.package.setText(param)
            self.status.setText(_("Installing"))
            if param not in self.processed_packages:
                self.processed_packages.append(param)
                self.packages += 1
        elif event == IpkgComponent.EVENT_REMOVE:
            self.package.setText(param)
            self.status.setText(_("Removing"))
            if param not in self.processed_packages:
                self.processed_packages.append(param)
                self.packages += 1
        elif event == IpkgComponent.EVENT_CONFIGURING:
            self.package.setText(param)
            self.status.setText(_("Configuring"))
            if len(self.cmdList) - 1 - int(self.ipkg.update_done) < self.runningCmd:
                self.runNextCmd()
        elif event == IpkgComponent.EVENT_ERROR:
            self.error += 1
        elif event == IpkgComponent.EVENT_DONE:
            if self.notInstalled and self.cmdList[self.runningCmd][0] == IPKG_INSTALL_LOCAL:
                self.notInstalled = False
                if self.ipkg.cmd.execute("opkg configure"):
                    self.ipkg.cmdFinished(-1)
            else:
                self.runNextCmd()
        elif event == IpkgComponent.EVENT_MODIFIED:
            self.session.openWithCallback(self.modificationCallback, MessageBox, _("A configuration file (%s) was modified since Installation.\nDo you want to keep your version?") % (param))

    def modificationCallback(self, res):
        self.ipkg.write(res and "N" or "Y")

    def savelog(self):
        if not self.ipkg.isRunning():
            logtext = self.scrolllabel.getText()
            if logtext and len(logtext):
                try:
                    with open(self.LOGFILE, "w", encoding="utf-8") as wfile:
                        wfile.write(logtext)
                except Exception as e:
                    Log.e(str(e))
            self.exit()

    def exit(self):
        if not self.ipkg.isRunning():
            self.close((self.error, self.kernelmodulesinstalled))
            cleanModul(__name__, GADDONDEBUG)
