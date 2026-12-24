# -*- coding: utf-8 -*-
#from Plugins.GP5.geminilocale.gLocale import _
from .gcommtools import _, getDirName, getBaseName, GEMINIFILEBROWSERFOUND, cleanModul, GCOMM_DEBUG, getHumanSize
from .GeminiHelpScreens import GPSummary2Label, GeminiSpinner
from .GPTileListScreen import GPTileListScreen
from .GeminiInfoScreen import GeminiInfoScreen

from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.FileList import FileList
from Components.Sources.StaticText import StaticText
from Components.Pixmap import Pixmap
from Plugins.GP5.geminilocale.gLocale import Log

from re import compile as re_compile
import os

class _SmallFileBrowser(Screen):
	def __init__(self, session, path, title, showDirectories, showFiles, showMountpoints, matchingPattern):
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__+"1"
		
		self["actions"] = ActionMap(["GActions"],
		{
			"ok": self.KeyOk,
			"red": self.ExitNow,
			"green": self.KeyGreen,
			"exit": self.ExitNow
		}, -3)
		
		if path.startswith("//"):
			path=path[1:]
		
		directory=path
		if showFiles:
			directory=getDirName(path)+"/"

		self["PixmapGreen"] = Pixmap()
		self["LabelGreen"] = Label(_("OK"))
		self["LabelTitle"] = Label(title)
		self["LabelPath"] = Label(directory)
		#self["lcdtitle"] = StaticText(title)
		#self["lcdinfo"] = StaticText()
		self["list"] = FileList(directory, showDirectories=showDirectories, showFiles=showFiles, enableWrapAround=True, matchingPattern=matchingPattern)
		self.__showFiles=showFiles
		self.__title=title
		self.__matchingPattern=matchingPattern
		self["list"].onSelectionChanged.append(self.__listChanged)
		self.onFirstExecBegin.append(self.__listChanged)
		
	def __listChanged(self):
		self.setLCDWidgets("LabelLCDTitle",self.__title)
		self.setLCDWidgets("LabelLCDInfo",self["list"].getFilename())

#------------------------------LCD---------------------------

	def createSummary(self):
		return GPSummary2Label
		
	def setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
		except:
			pass

#--------------------------------------------------------------
	
	def ExitNow(self, val=None):
		self.close(val)

	def KeyGreen(self):
		path=self["list"].getFilename()
		#Log.e("dir='%r' path='%r' pos=%d" %(self["list"].getCurrentDirectory(),path,self["list"].getSelectedIndex()))
		if path and ((self.__matchingPattern is None) or re_compile(self.__matchingPattern).search(path)):
			if self.__showFiles:
				self.ExitNow(self["list"].getCurrentDirectory()+path)
			else:
				if self["list"].getSelectedIndex()==0:#ist GoUp
					self.ExitNow(self["list"].getCurrentDirectory())
				else:
					self.ExitNow(path)

	def KeyOk(self):
		if self["list"].canDescent():
			self["list"].descent()
			self["LabelPath"].setText(self["list"].getCurrentDirectory())
			
#----------------------------------------------------------------------------------

class _SmallGeminiFileBrowser(GPTileListScreen,GeminiSpinner):
	def __init__(self, session, path, title, showDirectories, showFiles, showMountpoints, matchingPattern):
		self.skinname="gcommanderlist_biglist_small"
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommanderthread)
		gcommanderthread.addCallback(self.CheckBGAction)
		
		self.logodirpath=path
		self.onlydirs=None
		self.filefilter=None
		
		if not showFiles:
			self.onlydirs=True
		if matchingPattern:
			self.filefilter=matchingPattern

	def firstStart(self):
		self.setLCDWidgets("LabelLCDTitle",_("Pictures"))
		self.setSpinnerLogo()

		self.ssf=False
		path = getDirName(self.logodirpath)
		self.itemlist=getDirTree(path, sort=None, ssf=False, filefilter=self.filefilter, onlydirs=self.onlydirs)
		self.afterMakeScreen()
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["Icon2"].hide()
		self["Icon3"].setPixmap(myLoadPixmap("ok_green.svg", GCOMM_IMAGES))
		if self.onlydirs:
			self["Icon3"].show()
		else:
			self["Icon3"].hide()
		self.WidgetList.clear()
		self.fillWidgetList(setnew_fillScreen=False)
		self.SetBackPositionPath(self.logodirpath)
		
	def InternExit(self,restart=False,force=False):
		del self.picLoads
		del self.picLoads_conn
		self.close(None)
		cleanModul(__name__,GCOMM_DEBUG)
		
	def ExitNow(self,val):
		del self.picLoads
		del self.picLoads_conn
		self.close(val)
		cleanModul(__name__,GCOMM_DEBUG)
		
	def setScreenIcons(self,item):
		self["Icon3"].hide()
		if self.onlydirs and isinstance(item, CDirItem):
			self["Icon3"].show()
		if not self.onlydirs and isinstance(item, CFileItem):
			self["IconInfo"].show()
			self["Icon3"].show()
		
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None):
		if isinstance(item, CDirItem):
			if widget_pic:
				self[widget_pic].setPixmap(self.folderIcon)
				self[widget_pic].show()
		if isinstance(item, CFileItem):
			#if len(item.metadata)==0:
			#	getPicInfoData(item)
			if widget_desc_list:
				text="%s: %s    " %(_("Size"), getHumanSize(item.size))
				if 'width' in item.metadata and 'height' in item.metadata:
					text+="%s: %dx%d    " %(_("Resolution"),item.metadata['width'], item.metadata['height'])
				if 'Date' in item.metadata:
					text+="%s: %s" %(_("Created"),item.metadata['Date'])
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(myLoadPixmap("file_neutral.svg", GCOMM_IMAGES))
					self[widget_pic].show()
		
		if widget_text_list:
			self[widget_text_list].setText(item.name)
			self[widget_text_list].show()
			self.setLCDWidgets("LabelLCDTitle",item.name)
		if widget_info:
			self[widget_info].setText(getDirName(item.fullname))
			self[widget_info].show()
		if widget_title:
			self[widget_title].setText(item.name)
			self[widget_title].show()
			
	def KeyOk(self):
		item=self.getCurrentEntry()
		if item:
			if isinstance(item,CBackItem):
				self.itemlistIsPlaylist=False
				self.itemlist=getDirTree(item.parentDir, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter, onlydirs=self.onlydirs)
				self.setWatching(item.parentDir)
				self.WidgetList.clear()
				self.fillWidgetList(setnew_fillScreen=False)
				self.SetBackPositionPath(item.currPath)
			elif isinstance(item,CDirItem):
				self.itemlist=getDirTree(item.fullname, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter, onlydirs=self.onlydirs)
				self.setWatching(item.fullname)
				self.WidgetList.clear()
				self.NaviIndex=[0,0,0,-1]#auf Position 0 da neuer Ordner
				self.fillWidgetList()
			elif isinstance(item,CFileItem) and not self.onlydirs:
				self.ExitNow(item.fullname)
				
	def KeyGreen(self):
		item=self.getCurrentEntry()
		if item and self.onlydirs and isinstance(item,CDirItem):
			self.ExitNow(item.fullname+"/")
		elif item and not self.onlydirs and isinstance(item,CFileItem):
			self.ExitNow(item.fullname)
				
	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CFileItem):
			self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self.itemlist)
		
#---------------------------------------------------------------------

if GEMINIFILEBROWSERFOUND:
	from Plugins.GP5.geminifilebrowser.gcommandertools import *
	class SmallFileBrowser(_SmallGeminiFileBrowser):
		def __init__(self, session, path, title=_("Choose"), showDirectories=True, showFiles=True, showMountpoints=True, matchingPattern=None):
			_SmallGeminiFileBrowser.__init__(self, session, path, title, showDirectories, showFiles, showMountpoints, matchingPattern)
else:
	class SmallFileBrowser(_SmallFileBrowser):
		def __init__(self, session, path, title=_("Choose"), showDirectories=True, showFiles=True, showMountpoints=True, matchingPattern=None):
			_SmallFileBrowser.__init__(self, session, path, title, showDirectories, showFiles, showMountpoints, matchingPattern)
