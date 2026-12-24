# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox
from Plugins.GP5.gemininetcast.netcastepg import ChannelItem, getTVGIDChannelList

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Pixmap import Pixmap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import ConfigSubsection, getConfigListEntry, NoSave, ConfigSelection, ConfigText
from Screens.ChannelSelection import service_types_tv, service_types_radio

from enigma import eTimer, eServiceReference

#------------------------------------------------

class ChangeEPGAssign(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session, ref, csel, StartFromNetcast=False):
		Screen.__init__(self, session)
		self.skinName = ["GeminiSetup_Big"]
		self.onChangedEntry = [ ]
		self.infoText=None
		
		self.__okIcon=myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES)
		self.__left_right_Icon=myLoadPixmap("left_right_neutral.svg",GCOMM_IMAGES)

		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["Icon2"] = Pixmap()
		self["StatusLabel"] = ScrollLabel()
		self["GreenLabel"] = Label(_("Save"))
		
		self["actions"] = ActionMap(["GActions"],
		{
			"green": self.KeyGreen,
			"ok": self.KeyOk,
			"exit": self.KeyExit
		},-1)
		
		self.csel=csel
		self.orgref=ref
		self.newref=None
		self.StartFromNetcast=StartFromNetcast
		
		gpconfset.geminiGlobal.entry1=NoSave(ConfigSelection(default="press", choices=[("press",_("Press OK"))]))
		
		list = []
		list.append(getConfigListEntry(_("Type"), gpconfset.gemininetcast.epgchanneltyp))
		list.append(getConfigListEntry("%s %s %s"%(_("Channel"),_("or"),_("Type")), gpconfset.geminiGlobal.entry1))
		
		ConfigListScreen.__init__(self, list, session = self.session, on_change = self.changedEntry)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		self.onFirstExecBegin.append(self.__firstStart)
		
	def __firstStart(self):
		self.setTitle(_("Set EPG reference"))#Set EPG reference
		
	def __listchangednow(self):
		sel = self["config"].getCurrent()
		if sel and sel[1]==gpconfset.geminiGlobal.entry1:
			self["Icon2"].setPixmap(self.__okIcon)
		else:
			self["Icon2"].setPixmap(self.__left_right_Icon)
	
	def KeyExit(self):
		if self.StartFromNetcast:
			self.close(self.newref)
		else:
			self.close()
		#cleanModul(__name__,GNETCASTDEBUG)
	
	def KeyOk(self):
		if gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-tv":
			channellist = getChannelListfromBouquet(eServiceReference('%s ORDER BY name'%(service_types_tv)),True)
			self.session.openWithCallback(self.__channelselected, GeminiCBox, channellist, _("Please select a dvb-channel"),JumpChar=True)
		elif gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-radio":
			channellist = getChannelListfromBouquet(eServiceReference('%s ORDER BY name'%(service_types_radio)),True)
			self.session.openWithCallback(self.__channelselected, GeminiCBox, channellist, _("Please select a dvb-channel"),JumpChar=True)
		elif gpconfset.gemininetcast.epgchanneltyp.getValue()=="tvgid":
			channellist=getTVGIDChannelList()
			if len(channellist):
				self.session.openWithCallback(self.__channelselected, GeminiCBox, channellist, _("Please select channel"),JumpChar=True)
		
	def __channelselected(self, ret=None):
		if ret:
			if self.StartFromNetcast:
				if gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-tv" or gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-radio":
					self["StatusLabel"].setText(_("'%s' dvb-channel selected") %ret[0])
					dvbchannel=ret[1]
					selreflist=dvbchannel.toString().split(":")
					if len(selreflist)>6:
						self.newref="%d:0:%s:%s:%s:%s:%s:0:0:0" %(eServiceReference.idGST,selreflist[2],selreflist[3],selreflist[4],selreflist[5],selreflist[6])
				elif gpconfset.gemininetcast.epgchanneltyp.getValue()=="tvgid":
					item = ret[1]
					self["StatusLabel"].setText(_("'%s' TVG-ID selected") %item.name)
					self.newref=getTVGID2Service(item.id)
				return
			
			if gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-tv" or gpconfset.gemininetcast.epgchanneltyp.getValue()=="dvb-radio":
				dvbchannel=ret[1]
				selreflist=dvbchannel.toString().split(":")
				if len(selreflist)>6:
					EnigmaService="%d:0:%s:%s:%s:%s:%s:0:0:0" %(eServiceReference.idURI,selreflist[2],selreflist[3],selreflist[4],selreflist[5],selreflist[6])
					self.newref=eServiceReference(EnigmaService)
					self.newref.setPath(self.orgref.getPath())
					#Log.e("new=%s" %self.newref.toString())
					self["StatusLabel"].setText(_("'%s' dvb-channel selected") %ret[0])
			elif gpconfset.gemininetcast.epgchanneltyp.getValue()=="tvgid":
				item = ret[1]
				self.newref=eServiceReference(getTVGID2Service(item.id))
				self.newref.setName(item.name)
				self.newref.setPath(self.orgref.getPath())
				Log.e("new=%s" %self.newref.toString())
				self["StatusLabel"].setText(_("'%s' TVG-ID selected") %item.name)

	def KeyGreen(self):
		if self.newref:
			if self.StartFromNetcast:
				self.KeyExit()
				return
				
			if GNETCASTDEBUG:
				Log.e("org=%s" %self.orgref.toString())
				Log.e("new=%s" %self.newref.toString())

			bouquet = self.csel.getMutableList()
			if bouquet:
				idx = self.csel.servicelist.getCurrentIndex()
				self.csel.servicelist.addService(self.newref)
				self.csel.servicelist.removeCurrent()
				if not self.csel.servicelist.atEnd():
					self.csel.moveUp()
				bouquet.removeService(self.orgref)
				bouquet.addService(self.newref)
				bouquet.moveService(self.newref, idx)
				bouquet.flushChanges()
				
				self.csel.nextBouquet()
				self.csel.prevBouquet()
				#self.session.nav.playService(self.newref)
				self.KeyExit()
