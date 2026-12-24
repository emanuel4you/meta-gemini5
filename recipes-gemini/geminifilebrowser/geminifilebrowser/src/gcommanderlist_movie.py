# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, startPackageInstall, GeminiSetupSmall, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from .gcommanderhelp import CommanderHelpClass

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import config, ConfigSubsection, getConfigListEntry

class GcommanderListMovie(GPTileListScreen,GeminiSpinner,CommanderHelpClass):
	def __init__(self, session):
		self.skinname=gpconfset.gcommander.movie_skinname.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommanderthread,myLoadPixmap("gpicon_movieplayer.svg", GBROWSER_IMAGES))
		gcommanderthread.addCallback(self.CheckBGAction)
		
	def firstStart(self):
		self.__readSettings(True,True)
		self.setLCDWidgets("LabelLCDTitle",_("Videos"))
		self.FileWatchStart()
		self.setSpinnerLogo()
		self.filefilter=("movie","iso","playlist","videobroadcast_enigma","videobroadcast")
		self.read_metadata=True
		self.ssf=False

		path = getDirName(gpconfset.gcommander.movie_lastpath.getValue())
		for favo in CHidefile.VideoFavo:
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
		self.SetBackPositionPath(gpconfset.gcommander.movie_lastpath.getValue())
		
	def InternExit(self,restart=False,force=False):
		item=self.getCurrentEntry()
		if item and self.itemlistIsPlaylist==False:
			gpconfset.gcommander.movie_lastpath.setValue(item.fullname)
		
		gcommanderthread.removeCallback(self.CheckBGAction)
		if gcommanderthread.getRunning():
			gcommanderthread.stop()
			
		if self.FileWatch:
			self.FileWatch.stopWatching()

		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul("Plugins.GP5.geminifilebrowser.gcommanderhelp",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)

	def InternBGAction(self,msg):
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
				gpconfset.gcommander.movie_lastpath.setValue(item.fullname)
				menu.append((_("Delete"), "delete",None))
			self.fillCommandList(item,menu,self.markedlist,"gcommanderlist_icon0",True)

#-------------------------------Yellow------------------------------

	def ExternSort(self,menu,icon):
		if len(menu):
			menu.append((" ", "----"))
		if self.genrefilter:
			menu.append((_("Delete genre filters"), "removegenre"))
			menu.append((_("Set new genre filter"), "setgenre"))
		else:
			menu.append((_("View movies by genre"), "setgenre"))
		
	def ExtSortCallback(self, what=None):
		if what[1].startswith("sort"):
			self.sortby=what[1]
			gpconfset.gcommander.movie_sort.setValue(self.sortby)
			self.sortFiles()
		elif what[1].startswith("gcommanderlist_"):
			gpconfset.gcommander.movie_skinname.setValue(what[1])
			self.KeyExitUp(True)
		elif what[1]=="setgenre":
			if len(self.genrelist)==0:
				for item in self.itemlist:
					if isinstance(item,CFileItem):
						if item.metadata.get('Genre')==None:
							metagenre=GetMovieGenre(item.fullname)
							if metagenre:
								for x in metagenre.split(','):
									if x and x[0]==' ' and len(x)>1:
										x=x[1:]
									self.genrelist.add((x,x))
						else:
							for x in item.metadata.get('Genre').split(','):
								if x and x[0]==' ' and len(x)>1:
									x=x[1:]
								self.genrelist.add((x,x))
			#Log.e(self.genrelist)
			if len(self.genrelist):
				self.session.openWithCallback(self.genreCallback, GeminiCBox, list=self.genrelist, custom_animation=searchAnimation("gcommanderlist_icon3"))
			else:
				self.session.open(MessageBox, _("No genre infos found"), MessageBox.TYPE_ERROR, timeout=8)
		elif what[1]=="removegenre":
			self.genrelist.clear()
			self.genrefilter=None
			self.NaviIndex=[0,0,0,-1]
			self.WidgetList.clear()
			self.fillWidgetList()
			
	def genreCallback(self, what=None):
		if what is None:
			return
			
		self.genrefilter=what[0]
		self.NaviIndex=[0,0,0,-1]
		self.WidgetList.clear()
		self.fillWidgetList()

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		menu.append((_("Settings"), "settings"))
		menu.append((_("Remove Cachefiles"), "removecache"))

	def ExtMenuCallback(self, what=None):
		if what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gcommander.movie_long_exit))
			clist.append(getConfigListEntry(_("Show title only at ts-files"), gpconfset.geminiGlobal.onlyTitlebyTS))
			clist.append(getConfigListEntry(_("Cut extensions"), gpconfset.gcommander.movie_cut_ext))
			clist.append(getConfigListEntry(_("Replace old *.info-files with *.nfo-files"), gpconfset.geminiGlobal.removeInfoFile))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="removecache":
			err=RemoveCacheFiles("motv")
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)

	def __readSettings(self, newsetting=None, firstread=False):
		if newsetting:
			self.sortby=gpconfset.gcommander.movie_sort.getValue()
			self.cutExt=gpconfset.gcommander.movie_cut_ext.getValue()
			self.UseLongExit=gpconfset.gcommander.movie_long_exit.getValue()
			if not firstread:
				self.NowUpdateScreen()

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and (isinstance(item,CFileItem) or isinstance(item,CStreamItem)):
			if item.mediatype == "movie" or item.mediatype == "iso":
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
				if item.fullname:#Bei Dateibrowser
					if pathExists(item.fullname+"/VIDEO_TS"):
						self.__startDVD(item.fullname)
						return
					if pathExists(item.fullname+"/BDMV"):
						self.__startBR(item.fullname)
						return
					self.itemlist=getDirTree(item.fullname, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
					self.setWatching(item.fullname)
					self.WidgetList.clear()
					self.NaviIndex=[0,0,0,-1]#auf Position 0 da neuer Ordner
					self.fillWidgetList()
			elif isinstance(item,CFileItem):
				self.FileWatch.stopWatching()
				if item.ext=="iso":
					if isMount(GEMINIMOUNTDIR):#Wenn Mountpoint schon benutzt wird unmount
						ret=UnMountCommand(GEMINIMOUNTDIR)
						if ret[0]!=0 and ret[1]!="":
							self.session.open(MessageBox, ret[1], MessageBox.TYPE_ERROR, timeout=8)
					if isMount(GEMINIMOUNTDIR)==False:
						isotyp = self.checkIsoTyp(item.fullname)#was ist das für ein ISO-File
						Log.i("ISO-Typ=%s" %isotyp)
						if isotyp=="DATA":
							self.session.open(MessageBox, _("ISO-File is not a DVD or Blueray"), MessageBox.TYPE_ERROR, timeout=8)
						elif isotyp=="DVD":
							self.__startDVD(GEMINIMOUNTDIR,self.__UmountIso)
						elif isotyp=="BR":
							self.__startBR(GEMINIMOUNTDIR,self.__UmountIso)
				elif item.mediatype == "movie":
					from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
					GEMINIPLAYERRUNNING["MoviePlayer"]=self.session.openWithCallback(self.__callBackMovie, GeminiMoviePlayer, item, self.itemlist)
				elif item.mediatype == "playlist":#Playlisten
					gpconfset.gcommander.movie_lastpath.setValue(item.fullname)
					from Plugins.GP5.geminicomm.gcommplaylist import PlayListParser
					plist=PlayListParser(CreateFileToBytes(item.fullname),item,onlymediatype=("movie","iso"))[0]
					#for x in plist:
					#	CheckEnigmaBrodcast(x)
					if len(plist):
						plist.insert(0,CBackItem(item.fullname))
						self.itemlist=plist
						self.afterMakeScreen()
						self["Icon0"].setPixmap(myLoadPixmap("favo_red.svg", GCOMM_IMAGES))
						self.WidgetList.clear()
						self.NaviIndex=[0,0,0,-1]
						self.fillWidgetList()
						self.itemlistIsPlaylist=True
					else:
						self.session.open(MessageBox, _("No files found."), MessageBox.TYPE_ERROR, timeout=5)
			elif isinstance(item,CStreamItem):
				if item.mediatype.find("videobroadcast")==0:
					from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
					GEMINIPLAYERRUNNING["MoviePlayer"]=self.session.openWithCallback(self.__callBackMovie, GeminiMoviePlayer, item, self.itemlist)
		
	def __callBackMovie(self,backval=None):
		GEMINIPLAYERRUNNING["MoviePlayer"]=None
		self.FileWatch.startWatching()
		self.SetBackPositionPath(backval)
		
	def __startDVD(self,path,callback=None):
		if ENIGMADVDPLAYER:
			if callback:
				self.session.openWithCallback(callback, DVDPlayer, dvd_filelist = [path])
			else:
				self.session.open(DVDPlayer, dvd_filelist = [path])
		else:
			self.session.openWithCallback(boundFunction(startPackageInstall, self.session, ENIGMADVDPLAYERPACKAGE), MessageBox, _("Install package") + "\n%s?" %ENIGMADVDPLAYERNAME)

	def __startBR(self,path,callback=None):
		if ENIGMABLUDISC:
			if callback:
				self.session.openWithCallback(callback, BludiscMenu, path)
			else:
				self.session.open(BludiscMenu, path)
		else:
			self.session.openWithCallback(boundFunction(startPackageInstall, self.session, ENIGMABLUDISCPACKAGE), MessageBox, _("Install package") + "\n%s?" %ENIGMABLUDISCNAME)
			
	def checkIsoTyp(self,path):
		err = CreateDir(GEMINIMOUNTDIR)
		if err==None:
			ret = MountCommand(path, GEMINIMOUNTDIR, "-o loop")
			if ret[0]==0:
				try:
					for name in os.listdir(GEMINIMOUNTDIR):
						val = name.lower()
						if val=="video_ts":
							return "DVD"
						elif val=="bdmv":
							return "BR"
					return "DATA"
				except Exception as e:
					Log.e(e)
			else:
				err=ret[1]
		if err:
			self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
		return ""
		
	def __UmountIso(self):
		self.FileWatch.startWatching()
		ret=UnMountCommand(GEMINIMOUNTDIR)
		if ret[0]!=0 and ret[1]!="":
			self.session.open(MessageBox, ret[1], MessageBox.TYPE_ERROR, timeout=8)

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=True):
		#Log.e("%s %s %s %s %s %r" %(widget_title,widget_info,widget_text_list,widget_desc_list,widget_symbol,widget_rating))
		if self.MAX_X>1:
			self["Rating_on"].hide()
			self["Rating_bg"].hide()
			
		if isinstance(item, CDirItem):#Dir
			if widget_symbol:#Ist Dir ein Favo
				for favo in CHidefile.VideoFavo:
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
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(self.folderIcon)
					self[widget_pic].show()
			if widget_info:
				if item.fullname is not None:
					self[widget_info].setText(getDirName(item.fullname))
					self[widget_info].show()
				else:
					self[widget_info].hide()
		elif isinstance(item, CFileItem) or isinstance(item, CStreamItem):#File und Stream
			if widget_desc_list:
				text=""
				if item.mediatype=="movie" or item.mediatype=="iso":
					if 'Rating' not in item.metadata:
						getMovieSoundInfoData(item, read_help_files=True, use_ffmpeg=False)
					if 'Rating' in item.metadata:
						text+="%s: %s     " %(_("Rating"),item.metadata['Rating'])
					
					text+="%s: %s     %s: %s     " %(_("Size"), getHumanSize(item.size), _("Date"), getHumanDate(item.date,5))
					if 'LastSeen' in item.metadata and item.metadata['LastSeen']>0:
						text+="%s: %s     " %(_("last seen"),getHumanDate(item.metadata['LastSeen'],5))
					if 'Length' in item.metadata and item.metadata['Length']>0:
						text+="%s: %s" %(_("Duration"),item.metadata['Duration'])
						
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
			if widget_info:
				text=""
				if item.mediatype=="movie" or item.mediatype=="iso":
					self["IconInfo"].show()
					if item.fullname is not None:
						if 'Description' in item.metadata and self.MAX_X==1:
							text=item.metadata['Description']
						else:
							text=getDirName(item.fullname)
					else:
						text=item.name
					if self.MAX_X>1:
						text+="\n"
						if 'Rating' in item.metadata:
							text+="%s: %s     " %(_("Rating"),item.metadata['Rating'])
						text+="%s: %s     " %(_("Size"), getHumanSize(item.size))
						if 'LastSeen' in item.metadata and item.metadata['LastSeen']>0:
							text+="%s: %s     " %(_("last seen"),getHumanDate(item.metadata['LastSeen'],5))
						if 'Length' in item.metadata and item.metadata['Length']>0:
							text+="%s: %s" %(_("Duration"),item.metadata['Duration'])
					
				if item.mediatype and item.mediatype.find("videobroadcast")==0:
					if 'TVG-Group' in item.metadata:
						text+="%s: %s" %(_("Bouquet"),item.metadata['TVG-Group'])
					
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_title:
				titletext=item.name
				if isinstance(item, CFileItem) and item.ext=="ts":
					titletext=CreateTSName(item)
			
				if self.cutExt and isinstance(item, CFileItem):
					titletext=cutExtension(titletext)

				self[widget_title].setText(titletext)
				self.setLCDWidgets("LabelLCDTitle",titletext)
			if widget_text_list:
				titletext=item.name
				if isinstance(item, CFileItem) and item.ext=="ts":
					titletext=CreateTSName(item)
				if self.cutExt and isinstance(item, CFileItem):
					titletext=cutExtension(titletext)
				self[widget_text_list].setText(titletext)
				self[widget_text_list].show()
			if widget_symbol:
				if item.mediatype=="movie" and pathExists(item.fullname+".cuts")==False:
					self[widget_symbol].setPixmap(self.newIcon)
					self[widget_symbol].show()
			if widget_rating:
				if 'Rating' not in item.metadata:
					getMovieSoundInfoData(item, read_help_files=True, use_ffmpeg=False)
				if 'Rating' in item.metadata:
					try:
						prozvalue = int(10*round(float(item.metadata['Rating']),1))
					except:
						prozvalue = 0
					if prozvalue >= 0 and prozvalue <= 100:
						if self.MAX_X>1:
							self["Rating_on"].setValue(prozvalue)
							self["Rating_on"].show()
							self["Rating_bg"].show()
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if item.mediatype=="movie" or item.mediatype=="iso":#Videos
					if not pathExists(item.dynPicPath):
						SearchFolderPics(item)
				else:
					if isinstance(item, CStreamItem) and item.dynPicUrl and item.dynPicPath:
						if not pathExists(item.dynPicPath):
							if not item.PicLoaded:
								item.PicLoaded=1
								item.widget_name=widget_pic
								#Log.e("start Download url=%s file=%s" %(item.dynPicUrl, item.dynPicPath))
								self.DownloadCounter[0]+=1
								gpDownloader().start(item.dynPicUrl,self.ListPicDownloaded,item,item.dynPicPath)
				if not self.createPicPages(item, widget_pic, gcommanderthread):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()

#-------------------------------Red------------------------------

	def KeyRed(self):
		self.FavoMenu(CHidefile.VideoFavo)
				
	def ExtFavoCallback(self,what):
		item=what[2]
		if what[1]=="add":
			CHidefile.AddVideoFavo("{'name':'%s','path':'%s','start':0}" %(item.name, item.fullname))
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].setPixmap(self.bookmarkIcon)
				self[widget_symbol].show()
		elif what[1]=="remove":
			CHidefile.RemoveVideoFavo(item)
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].hide()
		elif what[1]=="removeall":
			CHidefile.VideoFavo=[]
			self.WidgetList.clear()
			self.fillWidgetList()
		elif what[1]=="SetStartFolder":
			newlist=[]
			for favo in CHidefile.VideoFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					if item.fullname==favoval.get('path'):
						newlist.append("{'name':'%s','path':'%s','start':1}" %(favoval.get('name'), favoval.get('path')))
					else:
						newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.VideoFavo=newlist[:]
		elif what[1]=="RemoveStartFolder":
			newlist=[]
			for favo in CHidefile.VideoFavo:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					newlist.append("{'name':'%s','path':'%s','start':0}" %(favoval.get('name'), favoval.get('path')))
			CHidefile.VideoFavo=newlist[:]
			
	def setScreenIcons(self,item):
		if item.staticPic and len(item.staticPic):
			self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
		else:
			self.setLCDWidgets("PictureLCD",myLoadPixmap("unknown.svg", GBROWSER_IMAGES))
