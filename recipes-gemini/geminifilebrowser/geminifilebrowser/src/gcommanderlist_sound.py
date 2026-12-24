# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
#from Plugins.GP5.lib.playlistparser import ParseFilesPlaylist

from .gcommanderhelp import CommanderHelpClass

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry

#----------------------------------------------------------------------------------

class GcommanderListSound(GPTileListScreen,GeminiSpinner,CommanderHelpClass):
	def __init__(self, session):
		self.skinname=gpconfset.gcommander.sound_skinname.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommanderthread,myLoadPixmap("gpicon_musicplayer.svg", GBROWSER_IMAGES))
		gcommanderthread.addCallback(self.CheckBGAction)
		
	def firstStart(self):
		self.__readSettings(True,True)
		self.setLCDWidgets("LabelLCDTitle",_("Music"))
		self.FileWatchStart()
		self.setSpinnerLogo()
		#self["Icon0"].hide()
		self.filefilter=("music","playlist")
		self.ssf=False
		
		path = getDirName(gpconfset.gcommander.sound_lastpath.getValue())
		for favo in CHidefile.MucicFavo:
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
		self.SetBackPositionPath(gpconfset.gcommander.sound_lastpath.getValue())
		
	def InternExit(self,restart=False,force=False):
		item=self.getCurrentEntry()
		if item:
			gpconfset.gcommander.sound_lastpath.setValue(item.fullname)
		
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
		if msg and len(msg)>1 and msg[0]['func']=="BGmusicpic":
			self.DownloadCounter[1]+=1
			item=msg[0].get('item')
			if msg[1]:
				item.PicLoaded=2
			else:
				item.PicLoaded=1
			#self.createPicPages(item,item.widget_name)
			if self.DownloadCounter[1]==self.DownloadCounter[0]:
				self.DownloadCounter[2]=1
				self.CheckForNewPage()
		if msg and len(msg)>1 and (msg[0]['func']=="createnewplaylist" or msg[0]['func']=="addtoplaylist"):
			if msg[1]==True:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_INFO, timeout=5)
			else:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_ERROR, timeout=5)

#-------------------------------Green------------------------------

	def KeyGreen(self):
		item=self.getCurrentEntry()
		if item:
			menu=[]
			if isinstance(item, CDirItem) or isinstance(item, CFileItem):
				gpconfset.gcommander.sound_lastpath.setValue(item.fullname)
				menu.append((_("Delete"), "delete",None))
				self.fillCommandList(item,menu,self.markedlist,"gcommanderlist_icon0",True)

#-------------------------------Yellow------------------------------

	def ExtSortCallback(self, what=None):
		if what[1].startswith("sort"):
			self.sortby=what[1]
			gpconfset.gcommander.sound_sort.setValue(self.sortby)
			self.sortFiles()
		elif what[1].startswith("gcommanderlist_"):
			gpconfset.gcommander.sound_skinname.setValue(what[1])
			self.KeyExitUp(True)

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		menu.append((_("Settings"), "settings"))
		menu.append((_("Remove Cachefiles"), "removecache"))
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gcommander.sound_long_exit))
			clist.append(getConfigListEntry(_("Cut extensions"), gpconfset.gcommander.sound_cut_ext))
			clist.append(getConfigListEntry(_("Load cover from Internet"), gpconfset.gcommander.sound_load_inet))
			self.session.openWithCallback(self.__readSettings,GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="removecache":
			err=RemoveCacheFiles("sound")
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)

	def __readSettings(self, newsetting=None, firstread=False):
		if newsetting:
			self.sortby=gpconfset.gcommander.sound_sort.getValue()
			self.cutExt=gpconfset.gcommander.sound_cut_ext.getValue()
			self.loadInetCover=gpconfset.gcommander.sound_load_inet.getValue()
			self.UseLongExit=gpconfset.gcommander.sound_long_exit.getValue()
			if not firstread:
				self.NowUpdateScreen()
	
#-------------------------------Red------------------------------

	def KeyRed(self):
		self.FavoMenu(CHidefile.MucicFavo)
		
	def ExtFavoCallback(self,what):
		item=what[2]
		if what[1]=="add":
			CHidefile.AddMucicFavo("{'name':'%s','path':'%s','start':0}" %(item.name, item.fullname))
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].setPixmap(self.bookmarkIcon)
				self[widget_symbol].show()
		elif what[1]=="remove":
			CHidefile.RemoveMucicFavo(item)
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].hide()
		elif what[1]=="removeall":
			CHidefile.MucicFavo=[]
			self.WidgetList.clear()
			self.fillWidgetList()
		elif what[1]=="SetStartFolder":
			newlist=[]
			for favo in CHidefile.MucicFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					if item.fullname==favoval.get('path'):
						newlist.append("{'name':'%s','path':'%s','start':1}" %(favoval.get('name'), favoval.get('path')))
					else:
						newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.MucicFavo=newlist[:]
		elif what[1]=="RemoveStartFolder":
			newlist=[]
			for favo in CHidefile.MucicFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.MucicFavo=newlist[:]

#-------------------------------

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CFileItem):
			if item.mediatype == "music":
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
				if item.mediatype == "music":#Sound
					#from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
					GEMINIPLAYERRUNNING["SoundPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, item, self.itemlist)
				elif item.mediatype == "playlist":#Playlisten
					print("aaaaaaaaaaaaaaaaaaaaaaaa",item.ext)
				#	plist = ParseFilesPlaylist(item,None,self.filefilter)
				#	if len(plist):
				#		plist.insert(0,CBackItem(item.fullname))
				#		self.itemlist=plist
				#		self.afterMakeScreen()
				#		self["Icon0"].setPixmap(myLoadPixmap("favo_red.svg", GCOMM_IMAGES))
				#		self.WidgetList.clear()
				#		self.NaviIndex=[0,0,0,-1]
				#		self.fillWidgetList()
				#		self.itemlistIsPlaylist=True
				#	else:
				#		self.session.open(MessageBox, _("No files found."), MessageBox.TYPE_ERROR, timeout=5)

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None):
		if isinstance(item, CDirItem):
			if widget_symbol:
				for favo in CHidefile.MucicFavo:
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
				if len(item.metadata)==0 and item.dynPicPath==None:
					SearchFolderPics(item)#erst im Ordner suchen
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
			if widget_info:
				if item.fullname is not None:
					self[widget_info].setText(getDirName(item.fullname))
					self[widget_info].show()
				else:
					self[widget_info].hide()
		elif isinstance(item, CFileItem) or isinstance(item, CStreamItem):#File und Stream
			if widget_desc_list:
				if len(item.metadata)==0:
					getMovieSoundInfoData(item,read_help_files=True, use_ffmpeg=False)
				text="%s: %s" %(_("Size"), getHumanSize(item.size))
				if 'Date' in item.metadata:
					text+="    %s: %s" %(_("Date"),item.metadata['Date'])
				if 'Album' in item.metadata:
					text+="    %s: %s" %(_("Album"),item.metadata['Album'])
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
			if widget_info:
				text=""
				if item.mediatype=="music":
					self["IconInfo"].show()
					if item.fullname is not None:
						text=getDirName(item.fullname)
					else:
						text=item.name
					if self.MAX_X>1:
						text+="\n%s: %s" %(_("Size"), getHumanSize(item.size))
						if 'Date' in item.metadata:
							text+="    %s: %s" %(_("Date"),item.metadata['Date'])
						if 'Album' in item.metadata:
							text+="    %s: %s" %(_("Album"),item.metadata['Album'])
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_title:
				titletext=item.name
				if self.cutExt and isinstance(item, CFileItem):
					titletext=cutExtension(titletext)
				self[widget_title].setText(titletext)
				self.setLCDWidgets("LabelLCDTitle",titletext)
			if widget_text_list:
				titletext=item.name
				if self.cutExt and isinstance(item, CFileItem):
					titletext=cutExtension(titletext)
				self[widget_text_list].setText(titletext)
				self[widget_text_list].show()
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if len(item.metadata)==0 and item.dynPicPath==None:
					SearchFolderPics(item)#erst im Ordner suchen
				getMovieSoundInfoData(item,read_help_files=True, use_ffmpeg=False)
				
				if self.loadInetCover and not item.dynPicPath and not item.PicLoaded:#dann im Inet suchen
					item.PicLoaded=1
					item.widget_name=widget_pic
					self.DownloadCounter[0]+=1
					gcommanderthread.add(ThreadItem({'func': "BGmusicpic", 'item': item}, self.setSpinnerLogo()))
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
			
	def setScreenIcons(self,item):
		if item.staticPic and len(item.staticPic):
			self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
		else:
			self.setLCDWidgets("PictureLCD",myLoadPixmap("unknown.svg", GBROWSER_IMAGES))
