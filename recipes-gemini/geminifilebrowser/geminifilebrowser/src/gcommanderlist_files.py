# -*- coding: utf-8 -*-
#MediaDirInfo
#dynPicture

from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen

from Plugins.GP5.geminicomm.GeminiPicPlayer import GeminiPicPlayer
from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer

from .gcommanderhelp import CommanderHelpClass
from .gcommanderfilelist import gFileList

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry
try:
    from enigma import eFileWatch, eFileEvent
except ImportError:
    class eFileEvent:
        CREATE = 1
        DELETE = 2
        CLOSE_WRITE = 4
        MOVE = 8
        ISDIR = 16
    class eFileWatch:
        def __init__(self, path, recursive, mask):
            self._dir = path
        def startWatching(self):
            pass
        def stopWatching(self):
            pass
        def setDirectory(self, path):
            self._dir = path
        def getDirectory(self):
            return self._dir

#----------------------------------------------------------------------------------

class GcommanderListFile(GPTileListScreen,GeminiSpinner,CommanderHelpClass):
	def __init__(self, session, externpath=None):
		self.skinname=gpconfset.gcommander.files_skinname.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommanderthread,myLoadPixmap("gpicon_filebrowser.svg", GBROWSER_IMAGES))
		gcommanderthread.addCallback(self.CheckBGAction)
		self.__externpath=externpath
		
	def firstStart(self):
		self.__readSettings(True,True)
		self.session.summary["LabelLCDTitle"].setText(_("Files"))
		self.FileWatchStart()
		self.setSpinnerLogo()
		self.filefilter=None

		if self.__externpath:
			path = self.__externpath
		else:
			path = getDirName(gpconfset.gcommander.files_lastpath.getValue())

		self.itemlist=getDirTree(path, sort=self.sortby, ssf=self.ssf)
		self.setWatching(path)
		self.afterMakeScreen()
		self.WidgetList.clear()
		self.fillWidgetList(setnew_fillScreen=False)
		self.SetBackPositionPath(gpconfset.gcommander.files_lastpath.getValue())
		
	def InternExit(self,restart,force=False):
		item=self.getCurrentEntry()
		if item and self.__externpath==None:
			gpconfset.gcommander.files_lastpath.setValue(item.fullname)
		
		gcommanderthread.removeCallback(self.CheckBGAction)
		if self.FileWatch:
			self.FileWatch.stopWatching()

		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul("Plugins.GP5.geminifilebrowser.gcommanderhelp",GBROWSER_DEBUG)
		cleanModul("Plugins.GP5.geminicomm.GPTileListScreen",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)
		
	
	def InternBGAction(self,msg):
		if msg and len(msg)>1 and (msg[0]['func']=="createnewplaylist" or msg[0]['func']=="addtoplaylist"):
			if msg[1]==True:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_INFO, timeout=5)
			else:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_ERROR, timeout=5)
		
	def getPathOtherPage(self):#z.B. beim Entpacken
		item=self.getCurrentEntry()
		if item:
			return getDirName(item.fullname)
		return None
		
	def setNewPath(self, name):
		self.NowUpdateScreen()
		self.SetBackPositionPath(name)
		
	def setNewEntry(self, name):
		self.NowUpdateScreen()
		self.SetBackPositionPath(name)

#-------------------------------Yellow------------------------------

	def ExtSortCallback(self, what=None):
		if what[1].startswith("sort"):
			self.sortby=what[1]
			gpconfset.gcommander.files_sort.setValue(self.sortby)
			self.sortFiles()
		elif what[1].startswith("gcommanderlist_"):
			gpconfset.gcommander.files_skinname.setValue(what[1])
			self.KeyExitUp(True)

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		menu.append((_("Settings"), "settings"))
		item=self.getCurrentEntry()
		if item:
			#----hide-------
			if isinstance(item, CDirItem):
				menu.append((_("Hide folder"), "hideFolder", item))
			if isinstance(item, CFileItem):
				menu.append((_("Hide file"), "hideFile", item))
				if item.ext!="":
					menu.append((_("Hide all '.%s' files") %item.ext, "hideExt", item))
			if CHidefile.getHideEntrys():
				menu.append((_("Show hidden entries"), "showhide"))
			#----hide-end---
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gcommander.long_exit))
			clist.append(getConfigListEntry(_("Show System-Files"), gpconfset.gcommander.files_ssf))
			clist.append(getConfigListEntry(_("Duration in minutes?"), gpconfset.geminiGlobal.duration_inMin))
			clist.append(getConfigListEntry(_("Ask before delete, move or copy?"), gpconfset.gcommander.ask))
			clist.append(getConfigListEntry(_("Cache-Directory") + " " + _("in"), gpconfset.geminiGlobal.cachedir))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="hideFolder":
			#gpconfset.gcommander.files_lastpath.setValue(what[2].fullname)
			CHidefile.AddHideFolder(what[2].name)
			self.NowUpdateScreen()
		elif what[1]=="hideFile":
			#gpconfset.gcommander.files_lastpath.setValue(what[2].fullname)
			CHidefile.AddHideFile(what[2].name)
			self.NowUpdateScreen()
		elif what[1]=="hideExt":
			#gpconfset.gcommander.files_lastpath.setValue(what[2].fullname)
			CHidefile.AddHideExt(what[2].ext)
			self.NowUpdateScreen()
		elif what[1]=="showhide":
			menu=[]
			for x in CHidefile.getHideFolder():
				menu.append(("%s - %s" %(_("Folder"),x), x, 1))
			for x in CHidefile.getHideFile():
				menu.append(("%s - %s" %(_("File"),x), x, 2))
			for x in CHidefile.getHideExt():
				menu.append(("%s - %s" %(_("Extension"),x), x, 3))
			self.session.openWithCallback(self.__ShowHideSelCallback, GeminiCBox, text=_("Press ok for visible"), list=menu)
			
	def __readSettings(self, what=None, firstread=False):
		if what:
			self.ssf=gpconfset.gcommander.files_ssf.getValue()
			self.sortby=gpconfset.gcommander.files_sort.getValue()
			self.UseLongExit=gpconfset.gcommander.long_exit.getValue()
			CheckCacheDir()
			if not firstread:
				self.NowUpdateScreen()
			
	def __ShowHideSelCallback(self, what=None):
		if what:
			if what[2]==1:
				CHidefile.RemoveHideFolder(what[1])
			elif what[2]==2:
				CHidefile.RemoveHideFile(what[1])
			elif what[2]==3:
				CHidefile.RemoveHideExt(what[1])
			self.NowUpdateScreen()
	
#-------------------------------Green------------------------------

	def KeyGreen(self):
		item=self.getCurrentEntry()
		if item:
			menu=[]
			if isinstance(item, CDirItem) or isinstance(item, CFileItem):
				#gpconfset.gcommander.files_lastpath.setValue(item.fullname)
				menu.append((_("Delete"), "delete",None))
				menu.append((_("Copy"), "copy",item))
				menu.append((_("Move"), "move",item))
				menu.append((_("Permission"), "chmod",item))
				menu.append((_("Rename"), "rename",item))
			#menu.append((_("Create symlink"), "symlink",item))
			menu.append((_("Create new directory"), "newdir",getDirName(item.fullname)))
			menu.append((_("Create new file"), "newfile",getDirName(item.fullname)))
			menu.append((" ", "----"))
			self.fillCommandList(item,menu,self.markedlist,"gcommanderlist_icon0")

	def InternCommand(self,what,item):
		if what[1]=="copy":
			self.session.openWithCallback(self.__callbackSmallFileBrowserCopy, SmallFileBrowser, getDirName(item.fullname)+"/", showFiles=False, title=_("Select a folder"), custom_animation=searchAnimation("gcomm_file_browser"))
		elif what[1]=="move":
			self.session.openWithCallback(self.__callbackSmallFileBrowserMove, SmallFileBrowser, getDirName(item.fullname)+"/", showFiles=False, title=_("Select a folder"), custom_animation=searchAnimation("gcomm_file_browser"))
		elif what[1]=="markallfiles":
			self.markedlist=[]
			for key, data in self.WidgetList.items():
				titem=data["item"]
				if isinstance(titem, CFileItem):
					titem.marked=True
					self.markedlist.append(titem)
			self.fillScreen()
		elif what[1]=="markallext":
			self.markedlist=[]
			for key, data in self.WidgetList.items():
				titem=data["item"]
				if isinstance(titem, CFileItem) and titem.ext==item.ext:
					titem.marked=True
					self.markedlist.append(titem)
			self.fillScreen()
		elif what[1]=="removemarks":
			self.markedlist=[]
			for key, data in self.WidgetList.items():
				titem=data["item"]
				if isinstance(titem, CFileItem) and titem.marked:
					titem.marked=False
			self.fillScreen()
			
	def __callbackSmallFileBrowserCopy(self,destdir=None):
		if destdir:
			filelist, cfile, cdir = self.getMarketList()
			if filelist:
				kwargs={'func': "BGcopy", 'filelist': findhelpfiles(filelist), 'destdir' : destdir[:-1]}
				if gpconfset.gcommander.ask.value:
					text = _("Are you sure?\n")
					if cfile>0:
						text += "\n" + _("Copy %d files(s)?") %cfile
					if cdir>0:
						text += "\n" + _("Copy %d directory(s)?") %cdir
					self.session.openWithCallback(boundFunction(self.StartDeleteCopyMove, kwargs), MessageBox, text)
				else:
					self.StartDeleteCopyMove(kwargs,True)
	
	def __callbackSmallFileBrowserMove(self,destdir=None):
		filelist, cfile, cdir = self.getMarketList()
		if filelist:
			kwargs={'func': "BGmove", 'filelist': findhelpfiles(filelist), 'destdir' : destdir[:-1]}
			if gpconfset.gcommander.ask.value:
				text = _("Are you sure?\n")
				if cfile>0:
					text += "\n" + _("Move %d files(s)?") %cfile
				if cdir>0:
					text += "\n" + _("Move %d directory(s)?") %cdir
				self.session.openWithCallback(boundFunction(self.StartDeleteCopyMove, kwargs), MessageBox, text)
			else:
				self.StartDeleteCopyMove(kwargs,True)
				
	def KeyUpdate(self):#Für copy
		pass

#-------------------------------Red-und-Info---------------------------------

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and (isinstance(item,CFileItem) or isinstance(item,CStreamItem)):
			if item.mediatype == "picture" or item.mediatype == "music" or item.mediatype == "movie" or item.mediatype == "iso" or item.mediatype == "pdf":
				self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self.itemlist)
			elif item.size < VIEWMAXSIZE and (item.mediatype == "txt" or item.mediatype == "pythonscript" or item.mediatype == "shellscript" or item.mediatype == "playlist"):
				self.session.open(gFileList, item.fullname, titlename=item.name, skindef="big", custom_animation=searchAnimation("gcommander_file_info"))
			elif item.mediatype == "debpackage":
				self.session.open(gFileList, item.fullname, cmdlist = ["opkg info %s" %item.fullname], titlename=_("Info"), extraExit="info", custom_animation=searchAnimation("gcommander_package_info"))
				
		elif isinstance(item,CDirItem):
			self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self.itemlist)

	def KeyRed(self):
		item=self.getCurrentEntry()
		if item and (isinstance(item, CDirItem) or isinstance(item, CFileItem)):
			if item.marked:
				#erst loeschen dann aendern
				try:
					self.markedlist.remove(item)
				except Exception as e:
					Log.e(e)
				item.marked=False
			else:
				item.marked=True
				self.markedlist.append(item)
			self.UpdateCurrEntry()
	
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None):
		if isinstance(item, CDirItem):#Dir
			if widget_title:
				self[widget_title].setText(item.name)
				self.setLCDWidgets("LabelLCDTitle",item.name)
			if widget_text_list:
				self[widget_text_list].setText(item.name)
				self[widget_text_list].show()
			if widget_pic:
				self[widget_pic].setPixmap(self.folderIcon)
				self[widget_pic].show()
			if widget_info:
				self["IconInfo"].show()
				if item.fullname is not None:
					self[widget_info].setText(getDirName(item.fullname))
					self[widget_info].show()
				else:
					self[widget_info].hide()
			if widget_symbol:
				if item.marked:
					self[widget_symbol].setPixmap(self.marketIcon)
					self[widget_symbol].show()
				else:
					self[widget_symbol].hide()
			if widget_desc_list:
				text="%s, %s" %(getHumanDate(item.date,5), getPermission(item))
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
		elif isinstance(item, CFileItem):
			if widget_title:
				self[widget_title].setText(item.name)
				self.setLCDWidgets("LabelLCDTitle",item.name)
			if widget_text_list:
				self[widget_text_list].setText(item.name)
				self[widget_text_list].show()
			if widget_pic:
				self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
				self[widget_pic].show()
			if widget_symbol:
				if item.marked:
					self[widget_symbol].setPixmap(self.marketIcon)
					self[widget_symbol].show()
				else:
					if item.mediatype=="music" or item.mediatype=="picture" or item.mediatype=="movie" or item.mediatype == "txt" or item.mediatype == "pythonscript" or item.mediatype == "shellscript" or item.mediatype == "kml" or item.mediatype == "package" or item.mediatype == "playlist" or item.mediatype == "debpackage" or item.mediatype == "iso":
							self[widget_symbol].setPixmap(self.okIcon)
							self[widget_symbol].show()
					elif GEMINIPDFFOUND and item.mediatype=="pdf":
						self[widget_symbol].setPixmap(self.okIcon)
						self[widget_symbol].show()
					else:
						self[widget_symbol].hide()
			if widget_info:
				#InfoSymbol
				if item.mediatype == "picture" or item.mediatype == "music" or item.mediatype == "movie" or item.mediatype == "iso" or item.mediatype == "debpackage" or item.mediatype == "pdf":
					self["IconInfo"].show()
				elif item.size < VIEWMAXSIZE and (item.mediatype == "txt" or item.mediatype == "pythonscript" or item.mediatype == "shellscript" or item.mediatype == "playlist"):
					self["IconInfo"].show()
				#Text
				text=""
				if item.fullname is not None:
					text+=getDirName(item.fullname)
					text+="\n%s, %s, %s" %(getHumanSize(item.size), getHumanDate(item.date,5), getPermission(item))
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_desc_list:
				text=""
				if item.fullname is not None:
					text="%s, %s, %s" %(getHumanSize(item.size), getHumanDate(item.date,5), getPermission(item))
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
				
			
#-------------------------------------ok---------------------------

	def KeyOk(self):
		item=self.getCurrentEntry()
		if item:
			if isinstance(item,CBackItem):
				self.itemlistIsPlaylist=False
				self.itemlist=getDirTree(item.parentDir, sort=self.sortby, ssf=self.ssf)
				self.setWatching(item.parentDir)
				self.WidgetList.clear()
				self.fillWidgetList(setnew_fillScreen=False)
				self.SetBackPositionPath(item.currPath)
			elif isinstance(item,CDirItem):
				self.itemlist=getDirTree(item.fullname, sort=self.sortby, ssf=self.ssf)
				self.setWatching(item.fullname)
				self.WidgetList.clear()
				self.NaviIndex=[0,0,0,-1]#auf Position 0 da neuer Ordner
				self.fillWidgetList()
			elif isinstance(item,CFileItem):
				if item.size < VIEWMAXSIZE and item.mediatype == "txt":#Text-File
					self.commandCallback((None,"showfile",item))
				elif item.mediatype == "pythonscript":#PY-Scripte
					self.commandCallback((None,"pythonscript",item))
				elif item.mediatype == "shellscript":#SH-Script
					self.commandCallback((None,"shellscript",item))
				elif item.mediatype == "kml":#KML in GoogleMaps starten
					self.commandCallback((None,"showkml",item))
				elif item.mediatype == "url":#Im Enigma-Browser starten
					self.commandCallback((None,"starthtml",item))
				elif item.mediatype == "package":#Pakete
					self.commandCallback((None,"extractpackage",item))
				elif item.mediatype == "playlist":#Playlisten
					self.commandCallback((None,"parsePlaylist",item))
				elif item.mediatype == "pdf":#PDF
					self.commandCallback((None,"showpdf",item))
				elif item.mediatype == "debpackage":
					from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
					startPackageInstall(self.session,item.fullname,True,True)
				elif item.mediatype == "picture":
					ilist=[]
					for key, data in self.WidgetList.items():
						if isinstance(data["item"], CFileItem) and data["item"].mediatype=="picture":
							ilist.append(data["item"])
					GEMINIPLAYERRUNNING["PicPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiPicPlayer, item, ilist)
				elif item.mediatype == "movie" or item.mediatype == "iso":#Movies
					ilist=[]
					for key, data in self.WidgetList.items():
						if isinstance(data["item"], CFileItem) and (data["item"].mediatype=="movie" or data["item"].mediatype=="iso"):
							ilist.append(data["item"])
					GEMINIPLAYERRUNNING["MoviePlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiMoviePlayer, item, ilist)
				elif item.mediatype == "music":#Sound
					ilist=[]
					for key, data in self.WidgetList.items():
						if isinstance(data["item"], CFileItem) and data["item"].mediatype=="music":
							ilist.append(data["item"])
					GEMINIPLAYERRUNNING["SoundPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, item, ilist)
