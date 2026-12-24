# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _
from Plugins.GP5.gemininetcast.netcastepg import gpepgloader 

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Pixmap import Pixmap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import ConfigSubsection, getConfigListEntry, ConfigDirectory, ConfigSelection, NoSave, ConfigOnOff, ConfigText

from enigma import eTimer

class EPGupdateSetup(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = ["GeminiSetup_Big"]
		self.onChangedEntry = [ ]
		
		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["Icon2"] = Pixmap()
		self["StatusLabel"] = ScrollLabel()
		self["GreenLabel"] = Label(_("Save"))
		
		self["actions"] = ActionMap(["GActions"],
		{
			"ok": self.KeyOk,
			"green": self.KeyGreen,
			"exit": self.KeyExit,
			"nextBouquet": self["StatusLabel"].pageUp,
			"prevBouquet": self["StatusLabel"].pageDown
		},-1)
		#"force Update"
		self.__okIcon=myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES)
		
		gpconfset.geminiGlobal.entry1=NoSave(ConfigSelection(default="press", choices=[("press",_("Press OK"))]))
		gpconfset.geminiGlobal.entry2=NoSave(ConfigSelection(default="press", choices=[("press",_("Press OK"))]))
		
		list = []
		list.append(getConfigListEntry(_("show EPG-Symbol"), gpconfset.gemininetcast.showepgsymbol))
		list.append(getConfigListEntry(_("Enable automatic EPG updates"), gpconfset.gemininetcast.epgAutoUpdate))
		list.append(getConfigListEntry(""))
		list.append(getConfigListEntry(_("Update all EPG sources"), gpconfset.geminiGlobal.entry1))
		list.append(getConfigListEntry(_("Delete complete EPG database"), gpconfset.geminiGlobal.entry2))
		ConfigListScreen.__init__(self, list, session = self.session, on_change = self.changedEntry)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
		gpepgloader.addCallback(self.__EpgCallbacks)
		self.SetStatusLabel()
		
	def __listchangednow(self):
		sel = self["config"].getCurrent()
		if sel and sel[1]==gpconfset.geminiGlobal.entry1:
			self["Icon2"].setPixmap(self.__okIcon)
			self["Icon2"].show()
		else:
			self["Icon2"].hide()
		
	def KeyExit(self):
		gpepgloader.removeCallback(self.__EpgCallbacks)
		self.close()
		cleanModul(__name__,GNETCASTDEBUG)
		
	def KeyGreen(self):
		ConfigListScreen.saveAll(self)
		self.KeyExit()
		
	def __EpgCallbacks(self,data=None):
		#Log.e(data)
		if data and len(data)==2:
			if data[1]['func']=="EPGupdateFile" or data[1]['func']=="EPGupdateXdata":
				self.SetStatusLabel()
			elif data[1]['func']=="removeEPG":
				self["StatusLabel"].setText(_("EPG-Cache deleted"))
		
	def SetStatusLabel(self):
		text=""
		infos=gpepgloader.getEpgInfos()
		if infos and len(infos):
			text+=_("Last Actions")+"\n"
			for IDs,val in infos.items():
				#print "----------\n",val
				text+="\n%s: %s     %s: %s\n" %(_("Name"),val.get('Name'),_("Next update"),getHumanDate(val.get('NextTime'),2))
				text+="EPG-Refresh in %d hours interval" %(val.get('UpdateTime',1)/3600)
				if val.get('LenChannelIDList') and val.get('Eventcounter'):
					text+="\n%s: %d     EPG-Events: %d\n\n" %(_("Channels"),val.get('LenChannelIDList'),val.get('Eventcounter'))
		self["StatusLabel"].setText(text)
		
	def KeyOk(self):
		sel = self["config"].getCurrent()
		if sel and sel[1]==gpconfset.geminiGlobal.entry1:
			self["StatusLabel"].setText(_("Please wait... Background process running"))
			gpepgloader.ForceAllUpdate()
		if sel and sel[1]==gpconfset.geminiGlobal.entry2:
			self["StatusLabel"].setText(_("Please wait... Background process running"))
			gpepgloader.RemoveEPGdata()
