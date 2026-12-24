# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .GeminiHelpScreens import GeminiCBox, GeminiSpinner, GPSummary2LabelPic, CharJump
from .readTSFiles import CutList

from Screens.Screen import Screen
from Tools.LoadPixmap import LoadPixmap
from Tools.BoundFunction import boundFunction
from Components.Pixmap import Pixmap
from Components.Label import Label, MultiColorLabel
from Components.Sources.List import List
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap, NumberActionMap
from Components.config import config
from Components.AVSwitch import AVSwitch
from Components.ProgressBar import ProgressBar

from enigma import ePicLoad, eTimer, eRCInput, getPrevAsciiCode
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

class GPTileListScreen(Screen):
	def __init__(self, session, skinname):
		Screen.__init__(self, session)
		self.skinName = skinname#Screen

		rcinput = eRCInput.getInstance()
		rcinput.setKeyboardMode(rcinput.kmAscii)

		val = ast.literal_eval(skinGlobals[skinname])
		self.MAX_Y=val['lines']
		self.MAX_X=val['columns']
		
		self.SUM_XY = self.MAX_Y * self.MAX_X
		#Log.e("x=%d y=%s" %(self.MAX_X,self.MAX_Y))

		self["actions"] = NumberActionMap(["GActions","InputAsciiActions"],
		{
			"gotAsciiCode": self.__keyAsciiCode,
			"ok": self.KeyOk,
			"menu": self.KeyMenu,
			"blue": self.KeyBlue,
			"exit": self.KeyExit,
			"exit_long": self.KeyExitLong,
			"exit_up": self.KeyExitUp,
			"info": self.KeyInfo,
			"green": self.KeyGreen,
			"red": self.KeyRed,
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"up": self.KeyUp,
			"down": self.KeyDown,
			"nextBouquet": self.KeyPageUp,
			"prevBouquet": self.KeyPageDown,
			"yellow": self.KeyYellow,
			"log": self.KeyInfo,
			"1": self.__onKeyChar,
			"2": self.__onKeyChar,
			"3": self.__onKeyChar,
			"4": self.__onKeyChar,
			"5": self.__onKeyChar,
			"6": self.__onKeyChar,
			"7": self.__onKeyChar,
			"8": self.__onKeyChar,
			"9": self.__onKeyChar,
			"0": self.__onKeyChar
		}, 0)

		for y in range(self.MAX_Y):
			for x in range(self.MAX_X):
				self["List%dSel%d" %(y,x)] = Label()
				self["List%dSel%d" %(y,x)].hide()
				self["List%dPic%d" %(y,x)] = Pixmap()
				self["List%dPic%d" %(y,x)].hide()
				self["List%dSym%d" %(y,x)] = Pixmap()
				self["List%dSym%d" %(y,x)].hide()
				self["List%dText%d" %(y,x)] = MultiColorLabel()
				self["List%dText%d" %(y,x)].hide()
				if self.skinName=="gcommanderlist_list_4Line":
					self["List%dTextExt%d" %(y,x)] = MultiColorLabel()
					self["List%dTextExt%d" %(y,x)].hide()
				if self.MAX_X==1:
					self["List%dDesc%d" %(y,x)] = MultiColorLabel()
				else:
					self["List%dBack%d" %(y,x)] = Label()
					self["List%dBack%d" %(y,x)].hide()
		
		self["PageLabel"] = Label()
		self["HighlightTitle"] = Label()
		self["HighlightInfo"] = Label()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["Icon2"] = Pixmap()
		self["Icon3"] = Pixmap()
		#self["backdrop"] = Pixmap()
		self["IconInfo"] = Pixmap()
		self["IconInfo"].hide()
		self["LogoSpinner"] = Pixmap()
		self["VideoProgress"] = ProgressBar()
		self["VideoProgress"].hide()

		if self.MAX_X>1:
			self["Rating_on"] = ProgressBar()
			self["Rating_on"].hide()
			self["Rating_bg"] = Pixmap()
			self["Rating_bg"].hide()

		self.skinname = skinname
		self.itemlist=[]
		self.__LastWidget=[None,None,None,None]
		self.NaviIndex=[0,0,0,-1]#Counter,Page,MaxPage,ID
		self.WidgetList = {}
		self.ListHistory=[]
		self.ListCache = {}
		self.picLoads=None
		self.menuLevel="main"
		self.__lastbeforExit=None
		self.FileWatch=None
		self.itemlistIsPlaylist=False
		self.genrefilter=None
		self.DownloadCounter=[0,0,0]
		self.__decodeRunning=False
		self.markedlist=[]
		self.genrelist=set()
		self.genrefilter=None
		self.sortby=None
		self.__ExitBlocking=False
		self.UseLongExit=False
		self.UseShortExit=False
		self.CacheDir=gpconfset.geminiGlobal.cachedir.getValue()
		if self.CacheDir=="none":
			self.CacheDir=GEMINICACHEDIR
		self.PictureLCD=False
		
		self.picLoads = ePicLoad()
		self.picLoads_conn = self.picLoads.PictureData.connect(self.__paintListPic)

		self.__timer = eTimer()
		self.__timer.callback.append(self.__prevStart) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__prevStart))
		if ArchBox=="armhf":
			self.__timer.start(250,True)
		elif ArchBox=="mipsel":
			self.__timer.start(300,True)
		else:
			self.__timer.start(100,True)
		
		self.UpdateTimer = eTimer()
		self.UpdateTimer.callback.append(self.NowUpdateScreen) if hasattr(self.UpdateTimer, 'callback') else setattr(self, '_tconn', self.UpdateTimer.timeout.connect(self.NowUpdateScreen))
		self.onClose.append(self.__onClose)
		
	def __onClose(self):
		rcinput = eRCInput.getInstance()
		rcinput.setKeyboardMode(rcinput.kmNone)

	def __prevStart(self):
		if isinstance(self.session.summary.get("PictureLCD"),Pixmap):
			self.PictureLCD=True
		self.__timer.callback.append(self.__UpdateSelWidgetNow) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__UpdateSelWidgetNow))
		self.firstStart()

#-----------------------------JumpChar---------------------------

	def __keyAsciiCode(self):
		unichar = unichr(getPrevAsciiCode())
		charstr = unichar.encode("utf-8")
		if len(charstr):
			if charstr=="0":
				self.NaviIndex=[0,0,self.NaviIndex[2],self.NaviIndex[3]]
				self.fillScreen()
			else:
				self.JumpToCharPos(charstr.upper())

	def __onKeyChar(self,number):
		if number==0:
			self.NaviIndex=[0,0,self.NaviIndex[2],self.NaviIndex[3]]
			self.fillScreen()
		else:
			if len(self.itemlist)>1:
				if isinstance(self.itemlist[1],CDirItem) or isinstance(self.itemlist[1],CFileItem) or isinstance(self.itemlist[1],CStreamItem):
					self.__CharMess=self.session.openWithCallback(self.JumpToCharPos,CharJump,number)

	def JumpToCharPos(self,char):
		for item in self.itemlist:
			if hasattr(item, "name") and len(item.name):
				if item.name[0].upper()==char:
					self.SetBackPositionPath(item)
					return

#------------------------------Exit---------------------------

	def KeyExitUp(self,restart=False,force=False):
		if self.__ExitBlocking:
			return
		if restart==False and self.itemlistIsPlaylist and len(self.WidgetList):#Bei Playlisten nicht raus gehen
			item=self.WidgetList.get(0)
			if item:
				if isinstance(item["item"],CBackItem):
					self.NaviIndex[0]=0
					self.KeyOk()
					return

		self.ListCache.clear()
		
		self.genrelist.clear()
		self.genrefilter=None
		self.__lastbeforExit=self.getCurrentEntry()
		self.InternExit(restart,force)
		
	def KeyExit(self):
		self.__ExitBlocking=False
		
	def KeyExitLong(self):
		if self.itemlistIsPlaylist or self.UseLongExit==False:
			return
		self.__ExitBlocking=True
		item=self.WidgetList.get(0)
		if item:
			if isinstance(item["item"],CBackItem):
				self.NaviIndex[0]=0
				self.KeyOk()

#------------------------------LCD---------------------------

	def createSummary(self):
		return GPSummary2LabelPic
		
	def setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
			if isinstance(self.session.summary.get(what),Pixmap) and value:
				self.session.summary[what].setPixmap(value)
		except:
			pass

#------------------------------Watching-------------------------
	
	def FileWatchStart(self):
		watch=eFileEvent.CREATE | eFileEvent.DELETE | eFileEvent.CLOSE_WRITE | eFileEvent.MOVE
		self.FileWatch = eFileWatch("/tmp", False, watch);
		if hasattr(self.FileWatch, 'fileChanged'): self.FileWatch_conn = self.FileWatch.fileChanged.connect(self.__UpdateScreen)
		self.FileWatch.startWatching()

	def setWatching(self,path):
		if self.FileWatch:
			self.FileWatch.stopWatching()
			self.FileWatch.setDirectory(path)
			self.FileWatch.startWatching()
			
	def __UpdateScreen(self, watch=None, event=None):
		if event.getName()!="":
			if GCOMM_DEBUG:
				if event.getMask() & eFileEvent.ISDIR:
					Log.e("dir %r" %event.getName())
				else:
					Log.e("file %r" %event.getName())
			self.UpdateTimer.start(400,True)
			
	def NowUpdateScreen(self):
		path = self.FileWatch.getDirectory()
		item = self.getCurrentEntry()
		if item and path:
			try:
				from Plugins.GP5.geminifilebrowser.gcommandertools import getDirTree
				self.itemlist=getDirTree(path, sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
				self.WidgetList.clear()
				self.fillWidgetList(setnew_fillScreen=False)
				self.SetBackPositionPath(item.fullname)
			except Exception as e:
				Log.e(e)

#------------------------------Picture-Warteschlange--------------------------
	
	def ListPicDownloaded(self,data):
		self.DownloadCounter[1]+=1
		if data[0]=="error":
			item=data[2]
			item.PicLoaded=1#Fehler
			Log.e("%s %s" %(item.dynPicUrl, data[1]))
		else:
			item=data[0]
			item.PicLoaded=2#Download ok
		if self.DownloadCounter[1]==self.DownloadCounter[0]:
			self.DownloadCounter[2]=1
			self.CheckForNewPage()
		
	def __paintListPic(self, info):
		ptr = self.picLoads.getData()
		if ptr != None:
			for key, data in self.WidgetList.items():
				if data["p"]==self.NaviIndex[1]:
					if data['status']==2:
						data['status']=3
						self[data['Picwidget']].setPixmap(ptr)
						self[data['Picwidget']].show()
						break
			self.NewPage()
		else:
			Log.e("ptrData")
	
	def createPicPages(self,item,widget_pic,makeSmallPicThread=None):
		if item.dynPicPath:
			for key, data in self.WidgetList.items():
				if data["p"]==self.NaviIndex[1]:
					if data['Picwidget']==widget_pic and pathExists(item.dynPicPath):
						data['path']=item.dynPicPath
						data['status']=1
						
						cachpath=None
						if makeSmallPicThread and isinstance(item, CFileItem):
							if item.mediatype=="movie" or item.mediatype=="iso":
								if getFileSize(item.dynPicPath)>MAXPICTURESIZE:
									cachpath=self.CacheDir + "/motv_" + item.getMD5Cache(item.dynPicPath) + getUrlExtension(item.dynPicPath)
							elif item.mediatype=="picture":
								if getFileSize(item.dynPicPath)>MAXPICTURESIZE:
									cachpath=self.CacheDir + "/pics_" + item.getMD5Cache(item.dynPicPath) + getUrlExtension(item.dynPicPath)
						elif makeSmallPicThread and isinstance(item, CDirItem):
							if getFileSize(item.dynPicPath)>MAXPICTURESIZE:
								cachpath=self.CacheDir + "/dirs_" + item.getMD5Cache(item.dynPicPath) + getUrlExtension(item.dynPicPath)
								
						if cachpath:#Im Hintergrund kleinere Bilder erstellen
							data["cachpath"]=cachpath
							if pathExists(cachpath)==False and item.CreateCacheFile==False:
								item.CreateCacheFile=True
								kwargs={'func':"BGcreateSmallPic",'path':item.dynPicPath, 'cachpath':cachpath, 'size':self.ListPicSize}
								makeSmallPicThread.add(ThreadItem(kwargs,self.setSpinnerLogo()))
						return True
		return False
		
	def NewPage(self,page=0):
		self.__decodeRunning=False
		for key, data in self.WidgetList.items():
			if data["p"]==self.NaviIndex[1]:
				item=data['item']
				if data['status']==1:
					if data["cachpath"] and pathExists(data["cachpath"]):
						self.__decodeRunning=True
						val=self.picLoads.startDecode(data['cachpath'])
						data['status']=2
						if val!=0:#Bild defekt, static Bild laden
							if hasattr(item, 'staticPicFolder') and item.staticPicFolder:
								self[data['Picwidget']].setPixmap(myLoadPixmap(item.staticPic,item.staticPicFolder))
								self[data['Picwidget']].show()
							data['status']=3
							#Log.e("load cachpath")
							self.NewPage()
					elif data["path"] and pathExists(data["path"]):
						self.__decodeRunning=True
						val=self.picLoads.startDecode(data['path'])
						data['status']=2
						if val!=0:#Bild defekt, static Bild laden
							if hasattr(item, 'staticPicFolder') and item.staticPicFolder:
								self[data['Picwidget']].setPixmap(myLoadPixmap(item.staticPic,item.staticPicFolder))
								self[data['Picwidget']].show()
							data['status']=3
							Log.e("load path %s" %data['path'])
							self.NewPage()
					break

		self.CheckForNewPage()
	
	def CheckForNewPage(self):
		if not self.__decodeRunning and self.DownloadCounter[2]==1:
			self.DownloadCounter=[0,0,0]
			newpaint=0
			for key, data in self.WidgetList.items():
				if data["p"]==self.NaviIndex[1]:
					item=data['item']
					#if isinstance(item, CFileItem) or isinstance(item, CStreamItem) or isinstance(item, CDirItem):
					if hasattr(item, 'PicLoaded') and item.PicLoaded==2:
						newpaint+=1
						self.createPicPages(item,item.widget_name)
			if GCOMM_DEBUG:
				Log.e(newpaint)
			if newpaint>0:
				self.NewPage()

	def getDecodeRunning(self):
		return self.__decodeRunning

#------------------------------Picture-Warteschlange-END-----------------------
		
	def afterMakeScreen(self):
		sc = AVSwitch().getFramebufferScale()
		self.ListPicSize = self["List0Pic0"].instance.size()
		#self.picLoads.setPara((self.ListPicSize.width(),self.ListPicSize.height(),sc[0],sc[1], 0, 1, "#ffffff"))
		self.picLoads.setParameters(self.ListPicSize,eSize(sc[0],sc[1]),False,0,0xffffff)
		
		self.bookmarkIcon=myLoadPixmap("bookmark.svg", GCOMM_IMAGES)
		self.starIcon=myLoadPixmap("star.svg", GCOMM_IMAGES)
		self.marketIcon=myLoadPixmap("marked.svg", GCOMM_IMAGES)
		self.okIcon=myLoadPixmap("ok_neutral.svg", GCOMM_IMAGES)
		self.newIcon=myLoadPixmap("new.svg", GCOMM_IMAGES)
		self.goupIcon=myLoadPixmap("goup.svg", GCOMM_IMAGES)
		self.folderIcon=myLoadPixmap("folder.svg", GCOMM_IMAGES)
		
		self["Icon0"].setPixmap(myLoadPixmap("marked_red.svg", GCOMM_IMAGES))
		self["Icon1"].setPixmap(myLoadPixmap("command_green.svg", GCOMM_IMAGES))
		self["Icon2"].setPixmap(myLoadPixmap("skin_tile_yellow.svg" if (self.MAX_X==1) else "skin_list_yellow.svg", GCOMM_IMAGES))
		self["Icon3"].setPixmap(myLoadPixmap("menu_blue.svg", GCOMM_IMAGES))
		self["IconInfo"].hide()

#----------------------------Yellow-Key------------------------------------

	def getMenueButtonSkin(self):
		if self.skinname=="gcommanderlist_list_8_1" or self.skinname=="gcommanderlist_list_listinfo":
			return "%s_key_big_list"
		elif self.skinname=="gcommanderlist_tile_3_7" or self.skinname=="gcommanderlist_tile_2_6":
			return "%s_key_big_tile"
		elif self.skinname=="gcommanderlist_tile_1_7":
			return "%s_key_small_tile"
		elif self.skinname=="gcommanderlist_list_small":
			return "%s_key_small_list"
		return "%s_key_big_tile"
		
	def KeyYellow(self):
		menu=[]
		icon="skin_tile_yellow.svg"
		if self.itemlistIsPlaylist==False:
			if self.skinname=="gcommanderlist_list_8_1":
				icon="skin_tile_yellow.svg"
				menu.append((_("Change to tile mode (%s)") %_("small icons"),"gcommanderlist_tile_3_7"))
				menu.append((_("Change to tile mode (%s)") %_("big icons") ,"gcommanderlist_tile_2_6"))
				menu.append((_("Change to tile mode (%s)") %_("one line") ,"gcommanderlist_tile_1_7"))
				#menu.append((_("Change to small list mode"),"gcommanderlist_list_small"))
			elif self.skinname=="gcommanderlist_tile_3_7":
				menu.append((_("Change to list mode"),"gcommanderlist_list_8_1"))
				menu.append((_("Change to tile mode (%s)") %_("big icons") ,"gcommanderlist_tile_2_6"))
				menu.append((_("Change to tile mode (%s)") %_("one line") ,"gcommanderlist_tile_1_7"))
				#menu.append((_("Change to small list mode"),"gcommanderlist_list_small"))
			elif self.skinname=="gcommanderlist_tile_2_6":
				menu.append((_("Change to list mode"),"gcommanderlist_list_8_1"))
				menu.append((_("Change to tile mode (%s)") %_("small icons") ,"gcommanderlist_tile_3_7"))
				menu.append((_("Change to tile mode (%s)") %_("one line") ,"gcommanderlist_tile_1_7"))
				#menu.append((_("Change to small list mode"),"gcommanderlist_list_small"))
			elif self.skinname=="gcommanderlist_tile_1_7":
				menu.append((_("Change to list mode"),"gcommanderlist_list_8_1"))
				menu.append((_("Change to tile mode (%s)") %_("small icons") ,"gcommanderlist_tile_3_7"))
				menu.append((_("Change to tile mode (%s)") %_("big icons") ,"gcommanderlist_tile_2_6"))
				#menu.append((_("Change to small list mode"),"gcommanderlist_list_small"))
			#elif self.skinname=="gcommanderlist_list_small":
			#	menu.append((_("Change to list mode"),"gcommanderlist_list_8_1"))
			#	menu.append((_("Change to tile mode (%s)") %_("small icons"),"gcommanderlist_tile_3_7"))
			#	menu.append((_("Change to tile mode (%s)") %_("big icons") ,"gcommanderlist_tile_2_6"))
			#	menu.append((_("Change to tile mode (%s)") %_("one line") ,"gcommanderlist_tile_1_7"))
				
			if self.sortby:
				if len(menu):
					menu.append((" ", "----"))
				menu.append((("* " if (self.sortby == "sortname_a_z") else "") + _("Sort by ") + _("Name") + " (a-z)","sortname_a_z"))
				menu.append((("* " if (self.sortby == "sortname_z_a") else "") + _("Sort by ") + _("Name") + " (z-a)","sortname_z_a"))
				menu.append((("* " if (self.sortby == "sortdate_0_9") else "") + _("Sort by ") + _("Date") + " (0-9)","sortdate_0_9"))
				menu.append((("* " if (self.sortby == "sortdate_9_0") else "") + _("Sort by ") + _("Date") + " (9-0)","sortdate_9_0"))
				menu.append((("* " if (self.sortby == "sortsize_0_9") else "") + _("Sort by ") + _("Size") + " (0-9)","sortsize_0_9"))
				menu.append((("* " if (self.sortby == "sortsize_9_0") else "") + _("Sort by ") + _("Size") + " (9-0)","sortsize_9_0"))

		self.ExternSort(menu,icon)
		if len(menu):
			skinname=self.getMenueButtonSkin() %"yellow"
			self.session.openWithCallback(self.sortCallback, GeminiCBox, list=menu, BorderColor="yellow", SelectionPicture="cursor_yellow.svg", extraExit="yellow", iconPic=myLoadPixmap(icon, GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))
	
	def sortCallback(self, what=None):
		if what is None:
			return
		self.ExtSortCallback(what)
			
	def ExtSortCallback(self, what=None):
		pass
		
	def ExternSort(self,menu,icon):
		pass
		
	def ExternNewPage(self,pageid):
		pass

#----------------------------Blue-Key------------------------------------

	def KeyMenu(self):
		self.KeyBlue()

	def KeyBlue(self):
		menu=[]
		self.ExternMenu(menu)
		if len(menu):
			skinname=self.getMenueButtonSkin() %"blue"
			#Log.e(skinname)
			self.session.openWithCallback(self.menuCallback, GeminiCBox, list=menu, BorderColor="blue", SelectionPicture="cursor_blue.svg", extraExit="blue", skinname=skinname, custom_animation=searchAnimation(skinname))

	def ExternMenu(self,menu):
		pass
		
	def menuCallback(self, what=None):
		if what is None:
			return
		self.ExtMenuCallback(what)
		
	def ExtMenuCallback(self, what=None):
		pass
		
#----------------------------------------------------------------
	
	def KeyGreen(self):
		pass

	def KeyRed(self):
		pass
	
	def KeyOk(self):
		pass
		
	def KeyInfo(self):
		pass
	
	def setScreenIcons(self,item):
		pass
		
	def InternBGAction(self,msg):
		pass
		
	def InternCommand(self,what,item):
		pass
		
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=True):
		pass

#---------------------------------Navigation-------------------------------

	def KeyLeft(self):
		if len(self.WidgetList)==0:
			return
			
		if self.MAX_X==1:
			self.KeyPageUp()
			return

		self.NaviIndex[0]-=1
		self.__CheckMinus()

	def KeyUp(self):
		if len(self.WidgetList)==0:
			return
		self.__MakeUp(self.MAX_X)
		
	def KeyPageUp(self):
		if len(self.WidgetList)==0:
			return
		self.__MakeUp(self.MAX_X*self.MAX_Y)
		
	def __MakeUp(self,offset):
		if len(self.WidgetList)==0:
			return
			
		if self.NaviIndex[0]==0:
			self.NaviIndex[0]=len(self.WidgetList)-1
			self.NaviIndex[1]=self.NaviIndex[2]
			self.fillScreen()
		else:
			self.NaviIndex[0]-=offset
			
		if self.NaviIndex[0]<0:#Anfang erreicht
			self.NaviIndex[0]=0
		
		self.__CheckMinus()

	def __CheckMinus(self):
		if self.NaviIndex[0]<0:
			self.NaviIndex[0]=len(self.WidgetList)-1
			self.NaviIndex[1]=self.NaviIndex[2]
			if len(self.WidgetList)>self.SUM_XY:
				self.fillScreen()

		page=self.NaviIndex[0] / self.SUM_XY
		if self.NaviIndex[1]>page:#Seite verringern
			self.NaviIndex[1]-=1
			if self.NaviIndex[1]<0:#Erste Seite erreicht
				self.NaviIndex[1]=self.NaviIndex[2]
			self.fillScreen()

		self.__UpdateSelWidget()
#------------------------------------

	def KeyRight(self):
		if len(self.WidgetList)==0:
			return
			
		if self.MAX_X==1:
			self.KeyPageDown()
			return
		
		self.NaviIndex[0]+=1
		self.__CheckPlus()
		
	def KeyDown(self):
		if len(self.WidgetList)==0:
			return
		self.__MakeDown(self.MAX_X)
		
	def KeyPageDown(self):
		if len(self.WidgetList)==0:
			return
		self.__MakeDown(self.MAX_X*self.MAX_Y)
		
	def __MakeDown(self,offset):
		if len(self.WidgetList)==0:
			return
		if self.NaviIndex[0]==len(self.WidgetList)-1:#Steh auf Ende
			self.NaviIndex[0]=0
			self.NaviIndex[1]=0
			self.fillScreen()
		else:
			self.NaviIndex[0]+=offset

		if self.NaviIndex[0]>len(self.WidgetList)-1:#Ende erreicht
			self.NaviIndex[0]=len(self.WidgetList)-1
		self.__CheckPlus()
		
	def __CheckPlus(self):
		if self.NaviIndex[0] > len(self.WidgetList)-1:#Ende erreicht
			self.NaviIndex[0]=0
			self.NaviIndex[1]=0
			if len(self.WidgetList)>self.SUM_XY:
				self.fillScreen()
			
		page=self.NaviIndex[0] / self.SUM_XY
		if self.NaviIndex[1]<page:#Seite erhöhen
			self.NaviIndex[1]+=1
			if self.NaviIndex[1]>self.NaviIndex[2]:#letzte Seite erreicht
				self.NaviIndex[1]=0
			self.fillScreen()
		self.__UpdateSelWidget()

#--------------------------------------------------------------

	def fillWidgetList(self,setnew_fillScreen=True):
		count=y=x=p=0
		for item in self.itemlist:
			if self.genrefilter and isinstance(item,CFileItem):
				if item.mediatype != "playlist":#Playlisten immer anzeigen
					metagenre=GetMovieGenre(item.fullname)
					if metagenre==None:
						continue
					elif self.genrefilter not in metagenre:
						continue
			
			self.WidgetList[count]={}
			self.WidgetList[count]["y"]=y
			self.WidgetList[count]["x"]=x
			self.WidgetList[count]["p"]=p
			self.WidgetList[count]["item"]=item
			self.WidgetList[count]['Picwidget']="List%dPic%d" %(y,x)
			self.WidgetList[count]['path']=None
			self.WidgetList[count]['status']=0
			self.WidgetList[count]['cachpath']=None
			count+=1
			x+=1
			if x>self.MAX_X-1:
				y+=1
				x=0
				if y>self.MAX_Y-1:
					y=0
					p+=1
					
		#Anzahl der Seiten ermitteln, beim letzen dict auslesen
		#Log.e("len %r" %len(self.WidgetList))
		
		if len(self.WidgetList):
			lastitem=self.WidgetList.keys()[-1]
			self.NaviIndex[2]=self.WidgetList[lastitem]["p"]
		if setnew_fillScreen:
			self.fillScreen()
			
	def __UpdateSelWidgetNow(self):#Aktuelles Item
		self["IconInfo"].hide()
		self["VideoProgress"].hide()
		entry=self.WidgetList.get(self.NaviIndex[0])
		if entry:
			item=entry['item']
			#LCD
			if self.NaviIndex[0]>=0:
				self.setLCDWidgets("LabelLCDInfo","%d/%d" %(self.NaviIndex[0]+1,len(self.WidgetList)))
			else:
				self.setLCDWidgets("LabelLCDInfo","")

			if self.PictureLCD:
				pic=None
				if hasattr(item, 'staticPic') and item.staticPic:
					if hasattr(item, 'staticPicFolder') and item.staticPicFolder:
						pic=myLoadPixmap(item.staticPic,item.staticPicFolder)
					else:
						pic=myLoadPixmap(item.staticPic,GCOMM_IMAGES)
				if pic:
					self.setLCDWidgets("PictureLCD",pic)

			if item and (isinstance(item, CBackItem) or isinstance(item, CNextItem)):#Back
				self["HighlightTitle"].setText(item.name)
				self.setLCDWidgets("LabelLCDTitle",item.name)
				if self.MAX_X>1:
					self["Rating_on"].hide()
					self["Rating_bg"].hide()
				if hasattr(item, 'capacity') and item.capacity and item.available:
					text = _("%s free of %s") %(getHumanSize(item.available), getHumanSize(item.capacity))
					if item.capacity >= item.available:
						proz = (100 * item.available) / item.capacity
						if proz >= 0 and proz <= 100:
							text += " (%d%%)" %proz
					self["HighlightInfo"].setText(text)
				else:
					self["HighlightInfo"].setText("")
			else:
				if item and not isinstance(item, str):
					self.setTitleListProgressSym(item,"HighlightTitle","HighlightInfo",None,None,None,None)
			#Videoprogress
			if (isinstance(item, CFileItem) or isinstance(item, CStreamItem)) and item.dynCutPath:
				#Log.e(item.dynCutPath)
				endPos=lastPos=None
				_cut = CutList(item.dynCutPath)
				if _cut:
					for (pts, what) in _cut.getCutList():
						if what == _cut.CUT_TYPE_LAST:
							lastPos = pts // 90000
						elif what == _cut.CUT_TYPE_OUT:
							endPos = pts // 90000
							
				if endPos>0 and lastPos>0:
					proz = lastPos * 100 // endPos
					if proz>0 and proz<100:
						self["VideoProgress"].setValue(proz)
						self["VideoProgress"].show()
			#für subclass
			if item and not isinstance(item, str):
				self.setScreenIcons(item)
			
	def fillScreen(self):
		for y in range(self.MAX_Y):#Alles verstecken
			for x in range(self.MAX_X):
				self["List%dSel%d" %(y,x)].hide()
				self["List%dPic%d" %(y,x)].hide()
				self["List%dSym%d" %(y,x)].hide()
				self["List%dText%d" %(y,x)].hide()
				if self.MAX_X==1:
					self["List%dDesc%d" %(y,x)].hide()
					if self.skinName=="gcommanderlist_list_4Line":
						self["List%dTextExt%d" %(y,x)].hide()
				else:
					self["List%dBack%d" %(y,x)].hide()

		self.DownloadCounter=[0,0,0]
		self.NaviIndex[3]=str(uuid.uuid4())#UUID über Page
		#Log.e(self.NaviIndex)
		for key, data in self.WidgetList.items():
			if data["p"]==self.NaviIndex[1]:
				item=data["item"]
				x=data["x"]
				y=data["y"]
				Picwidget=data['Picwidget']
				
				if hasattr(item, 'widget_pos'):
					item.widget_pos=(x,y,self.NaviIndex[3])
				
				if item and isinstance(item, CBackItem):#Back
					self[Picwidget].setPixmap(self.goupIcon)
					self[Picwidget].show()
					self["List%dText%d" %(y,x)].setText(item.name)
					self["List%dText%d" %(y,x)].show()

				if self.MAX_X==1:#Sofort alles einlesen
					if self.skinName=="gcommanderlist_list_4Line":
						self.setTitleListProgressSym(item,None,None,"List%dText%d" %(y,x),"List%dDesc%d" %(y,x),Picwidget,"List%dSym%d" %(y,x),widget_text_ext_list="List%dTextExt%d" %(y,x))
					else:
						self.setTitleListProgressSym(item,None,None,"List%dText%d" %(y,x),"List%dDesc%d" %(y,x),Picwidget,"List%dSym%d" %(y,x))
				else:
					self.setTitleListProgressSym(item,None,None,"List%dText%d" %(y,x),None,Picwidget,"List%dSym%d" %(y,x))
					self["List%dBack%d" %(y,x)].show()#Back gibt es nur bei Tile-Screen
			#else:
			#	item=data["item"]
			#	if hasattr(item, 'widget_page'):
			#		item.widget_page=None
			#	if hasattr(item, 'widget_pos'):
			#		item.widget_pos=None

		self["PageLabel"].setText(_("Page") + " %d/%d" %(self.NaviIndex[1]+1,self.NaviIndex[2]+1))
		self.__UpdateSelWidget()
		self.NewPage(self.NaviIndex[3])
		self.ExternNewPage(self.NaviIndex[3])
		
	def __UpdateSelWidget(self):
		if len(self.WidgetList)==0:
			if self.MAX_X>1:#Wenn keine Kacheln, löschen
				self["HighlightTitle"].setText("")
			self.setLCDWidgets("LabelLCDTitle","")#LCD
			self["HighlightInfo"].setText("")
			return

		if self.__LastWidget[0]:
			self[self.__LastWidget[0]].hide()#Rahmen
			self[self.__LastWidget[1]].setBackgroundColorNum(0)
			self[self.__LastWidget[1]].setForegroundColorNum(0)
			self[self.__LastWidget[1]].instance.invalidate()
			if self.MAX_X==1:
				if len(self[self.__LastWidget[2]].foreColors)>0:
					self[self.__LastWidget[2]].setBackgroundColorNum(0)
					self[self.__LastWidget[2]].setForegroundColorNum(0)
					self[self.__LastWidget[2]].instance.invalidate()
				if self.skinName=="gcommanderlist_list_4Line":
					if len(self[self.__LastWidget[3]].foreColors)>0:
						self[self.__LastWidget[3]].setBackgroundColorNum(0)
						self[self.__LastWidget[3]].setForegroundColorNum(0)
						self[self.__LastWidget[3]].instance.invalidate()

		entry=self.WidgetList.get(self.NaviIndex[0])
		if entry:
			self.__LastWidget[0]="List%dSel%d" %(entry["y"],entry["x"])
			self.__LastWidget[1]="List%dText%d" %(entry["y"],entry["x"])
			self.__LastWidget[2]="List%dDesc%d" %(entry["y"],entry["x"])
			self.__LastWidget[3]="List%dTextExt%d" %(entry["y"],entry["x"])
			
			self[self.__LastWidget[0]].show()#Rahmen
			self[self.__LastWidget[1]].setBackgroundColorNum(1)
			self[self.__LastWidget[1]].setForegroundColorNum(1)
			self[self.__LastWidget[1]].instance.invalidate()
			if self.MAX_X==1:
				if len(self[self.__LastWidget[2]].foreColors)>0:
					self[self.__LastWidget[2]].setBackgroundColorNum(1)
					self[self.__LastWidget[2]].setForegroundColorNum(1)
					self[self.__LastWidget[2]].instance.invalidate()
				if self.skinName=="gcommanderlist_list_4Line":
					if len(self[self.__LastWidget[3]].foreColors)>0:
						self[self.__LastWidget[3]].setBackgroundColorNum(1)
						self[self.__LastWidget[3]].setForegroundColorNum(1)
						self[self.__LastWidget[3]].instance.invalidate()
				

		self.__timer.start(400,True)
		
	def getCurrentPage(self):
		return self.NaviIndex[3]
		
	def getCurrentPosition(self):
		entry=self.WidgetList.get(self.NaviIndex[0])
		if entry:
			return (entry["x"], entry["y"])
		return None

	def getCurrentEntry(self):
		try:
			entry=self.WidgetList.get(self.NaviIndex[0])
			if entry:
				return entry["item"]
		except Exception as e:
			pass
		return None
	
	def getLastbeforExit(self):
		return self.__lastbeforExit

	def setPositionUp(self):#eins höher z.B. nach löschen
		if self.NaviIndex[0]>1:
			self.NaviIndex[0]-=1
		else:
			self.NaviIndex=[0,0,0,-1]
		self.WidgetList.clear()
		self.fillWidgetList()
		
	def UpdateCurrEntry(self):
		pos=self.getCurrentPosition()
		item=self.getCurrentEntry()
		if pos and item:
			if self.MAX_X==1:
				self.setTitleListProgressSym(item,"HighlightTitle","HighlightInfo","List%dText%d" %(pos[1],pos[0]),"List%dDesc%d" %(pos[1],pos[0]),"List%dPic%d" %(pos[1],pos[0]),"List%dSym%d" %(pos[1],pos[0]))
			else:
				self.setTitleListProgressSym(item,"HighlightTitle","HighlightInfo","List%dText%d" %(pos[1],pos[0]),None,"List%dPic%d" %(pos[1],pos[0]),"List%dSym%d" %(pos[1],pos[0]))
			self.setScreenIcons(item)
				
	def SetBackPositionIndex(self,index):
		for key, data in self.WidgetList.items():
			if key==index:
				self.NaviIndex=[key,data["p"],self.NaviIndex[2],self.NaviIndex[3]]
				break
		self.fillScreen()

	def SetBackPositionPath(self,backval=None):
		if backval:
			#Log.e("start %r" %self.NaviIndex)
			for key, data in self.WidgetList.items():
				item=data["item"]
				if isinstance(backval,str):#Einfacher Dateiname
					#Log.e("fullname=%s backval=%s" %(item.fullname,backval))
					if item.fullname is not None:
						search=item.fullname
					else:
						search=item.name
					if search==backval:
						self.NaviIndex=[key,data["p"],self.NaviIndex[2],self.NaviIndex[3]]
						self.fillScreen()
						return
				else:#Item
					#Log.e("fullname=%s backval.fullname=%s" %(item.fullname,backval.fullname))
					if item.fullname and item.fullname==backval.fullname:#Test nach gleichen namen
						self.NaviIndex=[key,data["p"],self.NaviIndex[2],self.NaviIndex[3]]
						self.fillScreen()
						return
					elif item.name==backval.name:#Test nach gleichen namen
						self.NaviIndex=[key,data["p"],self.NaviIndex[2],self.NaviIndex[3]]
						self.fillScreen()
						return
			#Log.e("notfound %r %r" %(self.NaviIndex, backval))
		self.fillScreen()
