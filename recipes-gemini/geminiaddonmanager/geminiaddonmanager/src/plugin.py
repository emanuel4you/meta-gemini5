# -*- coding: utf-8 -*-
from .gaddontools import *
from .gaddontools import _

from Plugins.Plugin import PluginDescriptor
from skin import loadSkin
from enigma import getDesktop
from Components.config import config, ConfigSubsection, ConfigOnOff, ConfigText, ConfigSet, ConfigSelection

gpconfset.geminiaddon = ConfigSubsection()
gpconfset.geminiaddon.messages = ConfigOnOff(default=True)
gpconfset.geminiaddon.smallname = ConfigOnOff(default=False)
gpconfset.geminiaddon.search_addon = ConfigSet(default=["","","","","","","","",""],choices=["","","","","","","","",""])
gpconfset.geminiaddon.lastlocal = ConfigText(default = "/tmp/", fixed_size=False)
gpconfset.geminiaddon.skin_name=ConfigText(default="gcommanderlist_tile_3_7")
menu =[("off", _("off")),("10", "10 %s" %_("sec.")),("30", "30 %s" %_("sec."))]
gpconfset.geminiaddon.feedtimeout = ConfigSelection(default="off",choices=menu)
	
if getDesktop(0).size().width() == 2560 and pathExists(GADDON_PATH + "skin_2560.xml") and isAIOImage:
	loadSkin(GADDON_PATH + "skin_2560.xml")
elif getDesktop(0).size().width() == 1920 and pathExists(GADDON_PATH + "skin_1920.xml"):
	loadSkin(GADDON_PATH + "skin_1920.xml")
else:
	loadSkin(GADDON_PATH + "skin.xml")

def main(session, **kwargs):
	from .gaddon import gAddonScreen
	session.openWithCallback(Restart_main, gAddonScreen)
	
def Restart_main(restart,session):
	if restart:
		from .gaddon import gAddonScreen
		session.openWithCallback(Restart_main, gAddonScreen)

def Plugins(**kwargs):
	list=[]
	#list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART,fnc=backgroundstart, needsRestart = True))
	list.append(PluginDescriptor(name=_("Addon-Manager"), description=_("Addon-Manager for addons, plugins or extensions"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=main, icon="images/icon_addonmanager.svg", needsRestart=True))
	return list
