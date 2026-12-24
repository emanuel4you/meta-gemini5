# -*- coding: utf-8 -*-
import os
from .gbptools import *
from .gbptools import _

from Plugins.Plugin import PluginDescriptor
from Components.PluginComponent import plugins
from Components.config import ConfigSubsection, ConfigOnOff, ConfigText
from Screens.InfoBarGenerics import InfoBarExtensions

def _hasQButton():
	qdir = resolveFilename(SCOPE_PLUGINS, "GP5/geminiqbutton")
	return pathExists(os.path.join(qdir, "plugin.py")) or pathExists(os.path.join(qdir, "__pycache__"))

gpconfset.gbluepanel = ConfigSubsection()
gpconfset.gbluepanel.skin_name = ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gbluepanel.last_icon_path = ConfigText(default='/usr/share/enigma2')
gpconfset.gbluepanel.bp_over_bluekey = ConfigOnOff(default=True)
gpconfset.gbluepanel.show_quickkeys = ConfigOnOff(default=True)

def startBP(session, **kwargs):
	from .gbluepanel import gBluePanel
	session.openWithCallback(_Restart_main, gBluePanel)

def MainMenu(menuid, **kwargs):
	if menuid == "mainmenu":
		return [(_("BluePanel"), startBP, "BluePanel", -1)]
	return []

def _showExtensionSelection(self, restart=True):
	from .gbluepanel import gBluePanel
	self.session.open(gBluePanel)

def _Restart_main(restart, session):
	if restart:
		from .gbluepanel import gBluePanel
		session.openWithCallback(_Restart_main, gBluePanel)

def bpautostart(**kwargs):
	if kwargs['reason'] == 0:
		CopyFile(GBP_CONFIG, GEMINICACHEDIR + "/bluepaneldesktop.json", True)
		if gpconfset.gbluepanel.bp_over_bluekey.getValue() and not _hasQButton():
			InfoBarExtensions.showExtensionSelection = _showExtensionSelection
	else:
		Log.i("save bluepaneldesktop.json in etc")
		CopyFile(GEMINICACHEDIR + "/bluepaneldesktop.json", GBP_CONFIG)

def sessionstart(reason, **kwargs):
	if reason == 0 and "session" in kwargs:
		slist = readSortConfig()
		for p in plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU):
			for x in slist:
				if x[SORT_PATH] == p.path and x[SORT_NAME] == p.name:
					p.weight = x[SORT_WEIGHT]

def Plugins(**kwargs):
	list = []
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART, fnc=bpautostart))
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART, fnc=sessionstart))
	list.append(PluginDescriptor(name=_("BluePanel"), description=_("Menu to start all addons/plugins"), where=PluginDescriptor.WHERE_MENU, fnc=MainMenu))
	return list
