# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiPicPlayer import GeminiPicPlayer
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from .gcommanderhelp import CommanderHelpClass

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry

#----------------------------------------------------------------------------------

class GcommanderListPicture(GPTileListScreen,GeminiSpinner,CommanderHelpClass):
	def __init__(self, session):
		self.skinname=gpconfset.gcommander.picture_skinname.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommanderthread,myLoadPixmap("gpicon_picplayer.svg", GBROWSER_IMAGES))
		gcommanderthread.addCallback(self.CheckBGAction)
		
	def firstStart(self):
		self.__readSettings(True,True)
		self.setLCDWidgets("LabelLCDTitle",_("Pictures"))
		self.FileWatchStart()
		self.setSpinnerLogo()
		self.geoIcon=myLoadPixmap("erd.svg", GBROWSER_IMAGES)
		self.filefilter="picture"
		self.ssf=False
		
		path = getDirName(gpconfset.gcommander.picture_lastpath.getValue())
		for favo in CHidefile.PictureFavo:
			favoval=ast.literal_eval(favo)
			if len(favoval)==3:
					if favoval.get('start'):
						path = favoval.get('path')
		
		self.itemlist=getDirTree(path, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
		self.setWatching(path)
		self.afterMakeScreen()
		self["Icon0"].setPixmap(myLoadPixmap("favo_red.svg", GCOMM_IMAGES))
		self.WidgetList.clear()
		self.fillWidgetList(setnew_fillScreen=False)
		self.SetBackPositionPath(gpconfset.gcommander.picture_lastpath.getValue())
		
	def InternExit(self,restart=False,force=False):
		item=self.getCurrentEntry()
		if item:
			gpconfset.gcommander.picture_lastpath.setValue(item.fullname)

		gcommanderthread.removeCallback(self.CheckBGAction)
		if self.FileWatch:
			self.FileWatch.stopWatching()

		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul("Plugins.GP5.geminifilebrowser.gcommanderhelp",GBROWSER_DEBUG)
		#cleanModul("Plugins.GP5.geminicomm.GPTileListScreen",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)
		
#-------------------------------Green------------------------------

	def KeyGreen(self):
		item=self.getCurrentEntry()
		if item:
			menu=[]
			if isinstance(item, CDirItem) or isinstance(item, CFileItem):
				gpconfset.gcommander.picture_lastpath.setValue(item.fullname)
				menu.append((_("Delete"), "delete",None))
				self.fillCommandList(item,menu,self.markedlist,"gcommanderlist_icon0",True)
				
#-------------------------------Yellow------------------------------

	def ExtSortCallback(self, what=None):
		if what[1].startswith("sort"):
			self.sortby=what[1]
			gpconfset.gcommander.picture_sort.setValue(self.sortby)
			self.sortFiles()
		elif what[1].startswith("gcommanderlist_"):
			gpconfset.gcommander.picture_skinname.setValue(what[1])
			self.KeyExitUp(True)

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		menu.append((_("Settings"), "settings"))
		menu.append((_("Remove Cachefiles"), "removecache"))
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gcommander.picture_long_exit))
			clist.append(getConfigListEntry(_("Cut extensions"), gpconfset.gcommander.picture_cut_ext))
			clist.append(getConfigListEntry(_("Read metadata (e.g. GPS-Data)"), gpconfset.gcommander.picture_read_metadata))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="removecache":
			err=RemoveCacheFiles("pics")
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
				
	def __readSettings(self, newsetting=None, firstread=False):
		if newsetting:
			self.sortby=gpconfset.gcommander.picture_sort.getValue()
			self.cutExt=gpconfset.gcommander.picture_cut_ext.getValue()
			self.read_metadata=gpconfset.gcommander.picture_read_metadata.getValue()
			self.UseLongExit=gpconfset.gcommander.picture_long_exit.getValue()
			if not firstread:
				self.NowUpdateScreen()

#-------------------------------Red------------------------------

	def KeyRed(self):
		self.FavoMenu(CHidefile.PictureFavo)
		
	def ExtFavoCallback(self,what):
		item=what[2]
		if what[1]=="add":
			CHidefile.AddPictureFavo("{'name':'%s','path':'%s','start':0}" %(item.name, item.fullname))
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].setPixmap(self.bookmarkIcon)
				self[widget_symbol].show()
		elif what[1]=="remove":
			CHidefile.RemovePictureFavo(item)
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].hide()
		elif what[1]=="removeall":
			CHidefile.PictureFavo=[]
			self.WidgetList.clear()
			self.fillWidgetList()
		elif what[1]=="SetStartFolder":
			newlist=[]
			for favo in CHidefile.PictureFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					if item.fullname==favoval.get('path'):
						newlist.append("{'name':'%s','path':'%s','start':1}" %(favoval.get('name'), favoval.get('path')))
					else:
						newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.PictureFavo=newlist[:]
		elif what[1]=="RemoveStartFolder":
			newlist=[]
			for favo in CHidefile.PictureFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.PictureFavo=newlist[:]

#-------------------------------

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CFileItem):
			if item.mediatype == "picture":
				self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self.itemlist)

	def KeyOk(self):
		item=self.getCurrentEntry()
		if item:
			if isinstance(item,CBackItem):
				self.itemlistIsPlaylist=False
				self.itemlist=getDirTree(item.parentDir, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
				self.setWatching(item.parentDir)
				self.WidgetList.clear()
				self.fillWidgetList(setnew_fillScreen=False)
				self.SetBackPositionPath(item.currPath)
			elif isinstance(item,CDirItem):
				self.itemlist=getDirTree(item.fullname, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
				self.setWatching(item.fullname)
				self.WidgetList.clear()
				self.NaviIndex=[0,0,0,-1]#auf Position 0 da neuer Ordner
				self.fillWidgetList()
			elif isinstance(item,CFileItem):
				GEMINIPLAYERRUNNING["PicPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiPicPlayer, item, self.itemlist)
	
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None):
		if isinstance(item, CDirItem):
			if widget_symbol:
				for favo in CHidefile.PictureFavo:
					favoval=ast.literal_eval(favo)
					if len(favoval)==3 and item.fullname==favoval.get('path'):
						self[widget_symbol].setPixmap(self.bookmarkIcon)
						self[widget_symbol].show()
						break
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
				if item.fullname is not None:
					self[widget_info].setText(getDirName(item.fullname))
					self[widget_info].show()
				else:
					self[widget_info].hide()
		elif isinstance(item, CFileItem):
			if len(item.metadata)==0 and self.read_metadata:
				getPicInfoData(item)
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
			if widget_symbol:
				if 'GPS-Altitude' in item.metadata:
					self[widget_symbol].setPixmap(self.geoIcon)
					self[widget_symbol].show()
			if widget_desc_list:
				text="%s: %s    " %(_("Size"), getHumanSize(item.size))
				if 'width' in item.metadata and 'height' in item.metadata:
					text+="%s: %dx%d    " %(_("Resolution"),item.metadata['width'], item.metadata['height'])
				if 'Date' in item.metadata:
					text+="%s: %s" %(_("Created"),item.metadata['Date'])
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
			if widget_info:
				self["IconInfo"].show()
				text=getDirName(item.fullname)
				if self.MAX_X>1:
					text+="\n%s: %s    " %(_("Size"), getHumanSize(item.size))
					if 'width' in item.metadata and 'height' in item.metadata:
						text+="%s: %dx%d    " %(_("Resolution"),item.metadata['width'], item.metadata['height'])
					if 'Date' in item.metadata:
						text+="%s: %s" %(_("Created"),item.metadata['Date'])
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_text_list:
				titletext=item.name
				if self.cutExt:
					titletext=cutExtension(titletext)
				self[widget_text_list].setText(titletext)
				self[widget_text_list].show()
			if widget_title:
				titletext=item.name
				if self.cutExt and isinstance(item, CFileItem):
					titletext=cutExtension(titletext)
				self[widget_title].setText(titletext)
				self.setLCDWidgets("LabelLCDTitle",titletext)
				
	def setScreenIcons(self,item):
		if item.staticPic and len(item.staticPic):
			self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
		else:
			self.setLCDWidgets("PictureLCD",myLoadPixmap("unknown.svg", GBROWSER_IMAGES))
