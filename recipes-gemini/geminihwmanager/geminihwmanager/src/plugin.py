# -*- coding: utf-8 -*-
from gHWtools import *
from gHWtools import _

from Plugins.Plugin import PluginDescriptor
from Components.config import ConfigSubsection, ConfigOnOff, ConfigDirectory
from Tools.Log import Log

gpconfset.ghwmanger = ConfigSubsection()
gpconfset.ghwmanger.autoswap = ConfigOnOff(default=True)#Swap automatisch einbinden
gpconfset.ghwmanger.automount = ConfigOnOff(default=True)#automatisch mounten
gpconfset.ghwmanger.showflash = ConfigOnOff(default=False)#Internen Speicher anzeigen
gpconfset.ghwmanger.showsdcard = ConfigOnOff(default=False)#SD-Card anzeigen
gpconfset.ghwmanger.mountsdcard = ConfigOnOff(default=False)#SD-Card einbinden
gpconfset.ghwmanger.blocking = ConfigOnOff(default=False)#Manager von Enigma blocken
gpconfset.ghwmanger.new_devices = ConfigOnOff(default=True)#Anzeige für neue Geräte
gpconfset.ghwmanger.media_change = ConfigOnOff(default=True)#Anzeige für Media-Wechsel
gpconfset.ghwmanger.media_new = ConfigOnOff(default=True)#Anzeige für Media-Neu
gpconfset.ghwmanger.lastimgdir = ConfigDirectory(default = '/')
gpconfset.ghwmanger.long_exit = ConfigOnOff(default=True)#Wenn ich in untermenüs bin nicht raus

def startHWManager(session, **kwargs):
	from gHWMain import gHardwareManager
	session.openWithCallback(Restart_startFileBrowser, gHardwareManager)
	
def Restart_startFileBrowser(path,session):
	if path:
		Log.e(path)
		from Plugins.GP4.geminifilebrowser.gcommanderlist_files import GcommanderListFile
		session.open(GcommanderListFile, externpath=path)
	
def startHWInfo(session, **kwargs):
	from gHWInfo import gHWInfo
	session.open(gHWInfo)
	
def backgroundstart(**kwargs):
	if kwargs['reason']==1:
		hotplugevents.stop()
		stopAllHWThread()
	else:
		def blocking(data=None):
			pass

		if gpconfset.ghwmanger.blocking.value:
			Log.w("blocking Enigma-Device-Manager")
			from Components.Harddisk import harddiskmanager
			harddiskmanager.blockDeviceEvent = blocking

def Plugins(**kwargs):
	list=[]
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART, fnc=backgroundstart, needsRestart = True))
	list.append(PluginDescriptor(name="%s %s" %(_("Device"),_("Manager")), description=_("mount/umount Block- and MTP- Devices"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startHWManager, icon="images/icon_devicemanager.svg"))
	list.append(PluginDescriptor(name="%s %s" %(_("Hardware"),_("Info")), description=_("Information about Hardware"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startHWInfo, icon="images/icon_devicesinfo.svg"))
	return list
