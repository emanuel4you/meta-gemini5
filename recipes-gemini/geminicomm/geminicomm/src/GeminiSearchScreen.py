# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .GeminiHelpScreens import GeminiCBox, GPMessagebox

from Screens.Screen import Screen
from Screens.HelpMenu import HelpMenu
from Screens.VirtualKeyBoard import VirtualKeyBoard

from Components.Pixmap import Pixmap
from Components.Label import Label
from Components.Sources.List import List
from Components.ActionMap import ActionMap, NumberActionMap
from Components.AVSwitch import AVSwitch
from Components.config import config, getConfigListEntry, NoSave, ConfigText, ConfigSet
from Components.ConfigList import ConfigListScreen
from Plugins.GP5.geminilocale.gLocale import Log

from enigma import ePicLoad, eTimer

class GeminiSearchScreen(Screen, ConfigListScreen):
	CLEARHISTORY=_("> Clear search history <")
	def __init__(self, session, ConfigSearchItem, skinname="GeminiSearchScreenv1"):
		Screen.__init__(self, session)
		self.skinName = skinname

		self["HelpWindow"] = Pixmap()
		self["HelpWindow"].hide()
		self["Pic"] = Pixmap()
		self["ExtraPic"] = Pixmap()
		self["itemlist"] = List()
		self["LabelEntrys"] = Label()
		
		self["LogoSpinner"] = Pixmap()
		self.seppic = myLoadPixmap("div-h.svg", GCOMM_IMAGES)
		
		self["saction"] = NumberActionMap(["GActions"],
		{
			"ok": self.KeyOk,
			"exit": self.KeyExit,
			"menu": self.KeyMenu,
			"info": self.KeyInfo,
			"1": self.keyNumberGlobal,
			"2": self.keyNumberGlobal,
			"3": self.keyNumberGlobal,
			"4": self.keyNumberGlobal,
			"5": self.keyNumberGlobal,
			"6": self.keyNumberGlobal,
			"7": self.keyNumberGlobal,
			"8": self.keyNumberGlobal,
			"9": self.keyNumberGlobal,
			"0": self.keyNumberGlobal,
			"gotAsciiCode": self.keyGotAscii,
			"deleteBackward": self.keyBackspace,
			"playpause": self.PlayPause,
			"nextBouquet": self["itemlist"].pageUp,
			"prevBouquet": self["itemlist"].pageDown,
			"text" : self.__startVirtualKeyBoard
		}, -3)
		
		self["helpActions"] = ActionMap( [ "HelpActions" ],
		{
			"displayHelp": self.showHelp,
		})

		self.sc = AVSwitch().getFramebufferScale()
		self.ConfigSearchItem = ConfigSearchItem
		self.cachedir=gpconfset.geminiGlobal.cachedir.getValue()
		self.helpList=[]

		self.__timer = eTimer()
		self.__timer.callback.append(self.__createSetup) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__createSetup))
		self.__timer.start(500,True)
		
		self.__search_timer = eTimer()
		self.__search_timer.callback.append(self.startInternSearch) if hasattr(self.__search_timer, 'callback') else setattr(self, '_tconn', self.__search_timer.timeout.connect(self.startInternSearch))
		
		ConfigListScreen.__init__(self, [], session)
		self["itemlist"].onSelectionChanged.append(self.__selectionChanged)
		self.onFirstExecBegin.append(self.__prevStart)
	
	def KeyExit(self,item=None):
		keyword=gpconfset.geminiGlobal.searchTemp.getValue()
		#Log.e(keyword)
			
		if keyword not in self.SeachListEntrys and len(keyword)>2:
			self.SeachListEntrys.pop()
			self.SeachListEntrys.insert(0,keyword)
			#Log.e(self.SeachListEntrys)
			self.ConfigSearchItem.setValue(self.SeachListEntrys)
		
		if self.highlightPic:
			del self.highlightPic
		self.ExternExit(item)
		
	def showHelp(self):
		gpconfset.geminiGlobal.searchTemp.help_window.hide()
		self.session.openWithCallback(self.__callHelpAction, HelpMenu, self.helpList)

	def __callHelpAction(self, *args):
		gpconfset.geminiGlobal.searchTemp.help_window.show()
		
	def __prevStart(self):
		self.helpList.append((self["saction"], "GActions", [("menu", _("Search history"))]))
		self.helpList.append((self["saction"], "GActions", [("text", _("Virtual keyboard"))]))
		self.helpList.append((self["saction"], "GActions", [("nextBouquet", _("Next page in list"))]))
		self.helpList.append((self["saction"], "GActions", [("prevBouquet", _("Prev page in list"))]))
		
		self.SeachListEntrys = self.ConfigSearchItem.getValue()
		#Log.e(self.SeachListEntrys) 
		gpconfset.geminiGlobal.searchTemp=NoSave(ConfigText(default="", fixed_size=False))
		self.firstStart()
		
	def errDeferred(self, error):
		self.saveKeyboardMode()
		self.session.open(GPMessagebox, str(error), timeout=5, iserror=True)
		
	def PictureDownload(self,data=None):
		if data[0]=="error":
			item=data[2]
			Log.e(data[1])
		else:
			item=data[0]
			filename=data[1]
			item.PicLoaded=False
			if pathExists(filename):
				self.highlightPic.startDecode(filename)
				
	def __startVirtualKeyBoard(self):
		self.session.openWithCallback(self.__VirtualKeyBoardCallback, VirtualKeyBoard, title = _("Search"), text = self["config"].getCurrent()[1].getValue())
				
	def __VirtualKeyBoardCallback(self, callback = None):
		if callback is not None and len(callback):
			self["config"].getCurrent()[1].setValue(callback)
			self["config"].invalidate(self["config"].getCurrent())
			self.__search_timer.start(300,True)
			
	def KeyMenu(self):
		if self.SeachListEntrys!=["","","","","","","","",""]:
			gpconfset.geminiGlobal.searchTemp.help_window.hide()

			slist=self.SeachListEntrys[:]
			slist.append(self.CLEARHISTORY)
			self.session.openWithCallback(self.__menuCallback, GeminiCBox, list=slist, text=_("Search history"), custom_animation=searchAnimation("gcomm_menu_screen"))
		
	def __menuCallback(self,keyword):
		gpconfset.geminiGlobal.searchTemp.help_window.show()

		if keyword and len(keyword):
			if keyword==self.CLEARHISTORY:
				self.SeachListEntrys=["","","","","","","","",""]
			else:
				try:
					self.SeachListEntrys.remove(keyword)
					self.SeachListEntrys.insert(0,keyword)
				except:
					pass
				gpconfset.geminiGlobal.searchTemp.setValue(keyword)
				self.__search_timer.start(500,True)
			
		self["config"].l.setList(self.searchContextEntries)

	def UpdateEntry(self):
		pass
	
	def firstStart(self):
		pass
	
	def PlayPause(self):
		pass
		
	def KeyInfo(self):
		pass
		
	def SearchStart(self,keyword):
		if GCOMM_DEBUG:
			Log.e(keyword)
		
	def ExternExit(self,item):
		self.close(item)
		
	def __paintPic(self, picInfo=""):
		ptr = self.highlightPic.getData()
		if ptr != None:
			self["Pic"].setPixmap(ptr)
			self["Pic"].show()
		
	def __selectionChanged(self):
		self.__timer.start(400,True)
		
	def keyNumberGlobal(self, number):
		ConfigListScreen.keyNumberGlobal(self,number)
		self.__search_timer.start(1500,True)
		
	def keyGotAscii(self):
		ConfigListScreen.keyGotAscii(self)
		self.__search_timer.start(1500,True)

	def keyBackspace(self):
		ConfigListScreen.keyBackspace(self)
		self.__search_timer.start(1500,True)
		
	def KeyOk(self):
		self.KeyExit(self.GetCurrentListEntry())
			
	def __createSetup(self):
		self.searchContextEntries = []
		self.SearchConfigEntry = getConfigListEntry(" ", gpconfset.geminiGlobal.searchTemp)
		self.searchContextEntries.append(self.SearchConfigEntry)
		self["config"].list = self.searchContextEntries
		self["config"].l.setList(self.searchContextEntries)
		
		self.highlightPic = ePicLoad()
		self.highlightPic_conn = self.highlightPic.PictureData.connect(self.__paintPic)
		self.highlightPicWidth = self["Pic"].instance.size().width()
		self.highlightPicHeight = self["Pic"].instance.size().height()
		self.highlightPic.setParameters(self["Pic"].instance.size(),eSize(self.sc[0],self.sc[1]),False,0,0xff000000)
		
		self.__timer.callback.append(self.UpdateEntry) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.UpdateEntry))
		self.__search_timer.start(500,True)
		
	def GetCurrentListEntry(self):
		sel=self["itemlist"].getCurrent()
		if sel:
			return sel[0]
		return None
		
	def startInternSearch(self):
		if len(gpconfset.geminiGlobal.searchTemp.getValue())>2:
			keyword=gpconfset.geminiGlobal.searchTemp.getValue()
			self.SearchStart(keyword)
		else:
			self["itemlist"].setList([])
		self["LabelEntrys"].setText("%d %s" %(self["itemlist"].count(),_("entry(s) found")))
