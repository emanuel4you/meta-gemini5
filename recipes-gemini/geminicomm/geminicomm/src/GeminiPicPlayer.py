# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .GeminiHelpScreens import GeminiCBox, GPSummaryPicture, GeminiSetupSmall, StopEnigmaPlayback
from .GeminiInfoScreen import GeminiInfoScreen

from Screens.Screen import Screen
from Screens.HelpMenu import HelpableScreen
from Components.ActionMap import ActionMap, NumberActionMap
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.Sources.Progress import Progress
from Components.Pixmap import Pixmap, MultiPixmap
from Components.AVSwitch import AVSwitch
from Components.Sources.List import List
from Components.ProgressBar import ProgressBar
from Components.ConfigList import ConfigListScreen
from Components.config import config, ConfigSubsection, getConfigListEntry

from enigma import eTimer, ePicLoad
from Screens.InfoBarGenerics import InfoBarNotifications

class GeminiPicPlayer(Screen,InfoBarNotifications,HelpableScreen,StopEnigmaPlayback):
	PICPLAYERTMPFILE="/tmp/.GeminiPicPlayer"
	def __init__(self, session, item, itemlist=[]):
		#self.skin = tskin
		Screen.__init__(self, session)
		HelpableScreen.__init__(self)
		InfoBarNotifications.__init__(self)
		StopEnigmaPlayback.__init__(self, session, gpconfset.geminiGlobal.pic_stop_plaback.getValue())
		self.skinName = self.__class__.__name__
		self.__readConfig(True)
		
		self["actions"] = ActionMap(["GActions"],
		{
			"playpause": self.KeyPlayPause,
			"stop": self.KeyStop,
			"left": self.KeyLeft,
			"historyBack": self.KeyLeft,
			"right": self.KeyRight,
			"historyNext": self.KeyRight,
			"down": self.KeyDown,
			"up": self.KeyUp,
			"exit": self.KeyExit,
			"info": self.KeyInfo,
			"menu": self.KeyMenu,
			"ok": self.KeyOk
		}, -1)
		
		self["IconWait"] = Pixmap()
		self["Infobar_BG"] = Pixmap()
		self["Pic"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = MultiPixmap()
		self["Icon2"] = Pixmap()
		self["LabelTitle"] = Label(item.name)
		self["LabelCount"] = Label()
		self["SlideShowCount"] = Label()
		self["Progress"] = ProgressBar()
		self["List"] = List()
		self["List_BG"] = Label()
		self["List_BG"].hide()
		
		if self.__infobar_onstart==False:
			self["Progress"].hide()
			self["Icon0"].hide()
			self["Icon1"].hide()
			self["Icon2"].hide()
			self["LabelTitle"].hide()
			self["LabelCount"].hide()
			self["SlideShowCount"].hide()
			self["Infobar_BG"].hide()
		
		self.timeout=int(config.usage.infobar_timeout.getValue())
		self.__item=item
		self.__itemlist=itemlist
		self.__slideshowCounter = 0
		self.__ShowPicNow=False
		self.__ExternScreen=None
		self.CacheDir=gpconfset.geminiGlobal.cachedir.getValue()
		
		self.__timer = eTimer()
		self.__timer.callback.append(self.__HideInfobar) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__HideInfobar))
		
		self.__rotatetimer = eTimer()
		self.__rotatetimer.callback.append(self.__startRotate) if hasattr(self.__rotatetimer, 'callback') else setattr(self, '_tconn', self.__rotatetimer.timeout.connect(self.__startRotate))
		
		self.__slideshowtimer = eTimer()
		self.__slideshowtimer.callback.append(self.__startSlideshowtimer) if hasattr(self.__slideshowtimer, 'callback') else setattr(self, '_tconn', self.__slideshowtimer.timeout.connect(self.__startSlideshowtimer))

		#self.__starttimer = eTimer()
		#self.__starttimer_conn = self.__starttimer.timeout.connect(self.__firstStart)
		#self.__starttimer.start(100,True)
		self.onFirstExecBegin.append(self.__firstStart)
		
	def createSummary(self):
		return GPSummaryPicture
		
	def __setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
			if isinstance(self.session.summary.get(what),Pixmap):
				self.session.summary[what].setPixmap(value)
			if isinstance(self.session.summary.get(what),Progress):
				self.session.summary[what].setValue(value)
		except:
			pass
		
	def KeyExit(self,force=False):
		if self.shown:
			if self.__ExternScreen:
				Log.e("close Extern-Screen")
				self.__ExternScreen.close()
		
		if force==False and self["List_BG"].getVisible() and len(self.__itemlist):
			self["List_BG"].hide()
			self["List"].hide()
			return
			
		if force==False and self["Progress"].getVisible():
			self["Progress"].hide()
			self["Icon0"].hide()
			self["Icon1"].hide()
			self["Icon2"].hide()
			self["LabelTitle"].hide()
			self["LabelCount"].hide()
			self["Infobar_BG"].hide()
			return

		del self.picload
		del self.picload_conn
		self.RestartEnigmaService()
		pathRemove(self.PICPLAYERTMPFILE)
		gpconfset.geminiGlobal.save()
		self.close(self.__item)
		cleanModul(__name__,GCOMM_DEBUG)
		
#------------------------Externe-Funktionen----------------------------
	
	def getCounterPlayer(self):
		count=self["List"].count()
		if count:
			return "%d/%d" %(self["List"].getIndex()+1,count)
		return "none"

	def getPlayerItem(self):
		return self.__item
	
	def getPlayerState(self):
		if self.__slideshowtimer.isActive():
			return "play"
		return "stop"

	def ExtNextPic(self,item,itemlist=[]):
		if GCOMM_DEBUG:
			Log.e(len(itemlist))
		if self.__ExternScreen:
			self.__ExternScreen.close()
		self.__item=item
		self.__itemlist=itemlist
		self.showMainPic()
#----------------------------------------------------
	def __firstStart(self):
		self.__setLCDWidgets("LabelLCDTitle",_("Pictures"))

		self.helpList.append((self["actions"], "GActions", [("menu", _("Setup"))]))
		self.helpList.append((self["actions"], "GActions", [("info", _("Information"))]))
		self.helpList.append((self["actions"], "GActions", [("playpause", _("Pause / Resume") + " " + _("Slideshow"))]))
		self.helpList.append((self["actions"], "GActions", [("stop", _("Stop") + " " + _("Slideshow"))]))
		self.helpList.append((self["actions"], "GActions", [("historyNext", _("next picture"))]))
		self.helpList.append((self["actions"], "GActions", [("right", _("next picture"))]))
		self.helpList.append((self["actions"], "GActions", [("historyBack", _("prev picture"))]))
		self.helpList.append((self["actions"], "GActions", [("left", _("prev picture"))]))
		self.helpList.append((self["actions"], "GActions", [("blue", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("down", _("List"))]))
		self.helpList.append((self["actions"], "GActions", [("up", _("List"))]))

		sc = AVSwitch().getFramebufferScale()
		self.picload = ePicLoad()
		self.picload_conn = self.picload.PictureData.connect(self.__decodePicture)
		#self.picload.setPara([self["Pic"].instance.size().width(), self["Pic"].instance.size().height(), sc[0], sc[1], 0, 1, "#ff000000"])
		self.picload.setParameters(self["Pic"].instance.size(),eSize(sc[0],sc[1]),False,0,0xff000000)

		if len(self.__itemlist)>1:
			mlist=[]
			count=0
			index=0
			for x in self.__itemlist:
				if isinstance(x,CFileItem) or isinstance(x,CStreamItem):
					if x.mediatype and x.mediatype=="picture":
						if x==self.__item:
							index=count
						mlist.append((x,str(count+1),x.name))
						count+=1
			self["List"].setList(mlist)
			self["List"].setIndex(index)
			self["List"].enableWrapAround=True
			
		if self.__animations:
			self["Pic"].instance.setShowHideAnimation("slide_right_left")

		self["List_BG"].hide()
		self["List"].hide()
	
		if self.__infobar_onstart==False:
			self.__HideInfobar()
		else:
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
			
		self.showMainPic()
	
	def __readConfig(self,ret=False):
		self.__ExternScreen=None
		if ret:
			self.__canrotate = gpconfset.geminiGlobal.pic_rotate.getValue()
			self.__slidetimer = gpconfset.geminiGlobal.pic_slidetimer.getValue()
			self.__animations = gpconfset.geminiGlobal.pic_ani.getValue()
			self.__infobar_onstart = gpconfset.geminiGlobal.pic_infobar_onstart.getValue()
			
	def __setProgressPic(self):
		if len(self.__itemlist)>1:
			count=self["List"].count()
			if count:
				index= self["List"].getIndex()+1
				prozvalue = (index*100/count)
				#Log.e("%d %d %d" %(count,index,prozvalue))
				if prozvalue >= 0 and prozvalue <= 100:
					self["Progress"].setValue(prozvalue)
					self.__setLCDWidgets("Progress",prozvalue)
				text="%d/%d" %(index,count)
				self["LabelCount"].setText(text)
				self.__setLCDWidgets("LabelLCDInfo",text)
		else:
			self["Progress"].setValue(100)
		
	def __HideInfobar(self):
		if self["List_BG"].getVisible():
			self["List_BG"].hide()
			self["List"].hide()
			
		if self["Progress"].getVisible():
			self["Progress"].hide()
			self["Icon0"].hide()
			self["Icon1"].hide()
			self["Icon2"].hide()
			self["LabelTitle"].hide()
			self["LabelCount"].hide()
			self["Infobar_BG"].hide()
			
	def KeyOk(self):
		if self["List_BG"].getVisible():
			sel = self["List"].getCurrent()
			if sel:
				self.__item=sel[0]
				self.__HideInfobar()
				self.showMainPic()
			return
			
		if self.__timer.isActive():
			self.__timer.stop()
			self.__HideInfobar()
			return
			
		if self["Progress"].getVisible()==False:
			self["Progress"].show()
			self["LabelTitle"].show()
			self["Icon0"].show()
			self["Icon1"].show()
			self["Infobar_BG"].show()
			if isinstance(self.__item,CStreamItem) and self.__item.rawdata!=None:
				pass
			else:
				self["Icon2"].show()
				self["LabelCount"].show()
			
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
				
	def KeyRight(self):
		if len(self.__itemlist)<1:
			return

		if self["List_BG"].getVisible():
			self["List"].pageDown()
			return

		self["List"].selectNext()
		sel = self["List"].getCurrent()
		if sel:
			self.__item=sel[0]
			if self.__animations:
				self["Pic"].instance.setShowHideAnimation("slide_right_left")
			self.showMainPic()
		
		if self["Progress"].getVisible() and self.timeout:
			self.__timer.start(self.timeout*1000,True)
			
	def KeyLeft(self):
		if len(self.__itemlist)<1:
			return

		if self["List_BG"].getVisible():
			self["List"].pageUp()
			return

		self["List"].selectPrevious()
		sel = self["List"].getCurrent()
		if sel:
			self.__item=sel[0]
			if self.__animations:
				self["Pic"].instance.setShowHideAnimation("slide_left_right")
			self.showMainPic()
			
		if self["Progress"].getVisible() and self.timeout:
			self.__timer.start(self.timeout*1000,True)
		
	def KeyDown(self):
		if len(self.__itemlist)<1:
			return

		self.__showList_and_Progress()
		self["List"].selectNext()
			
	def KeyUp(self):
		if len(self.__itemlist)<1:
			return

		self.__showList_and_Progress()
		self["List"].selectPrevious()
		
	def __showList_and_Progress(self):
		if self["List_BG"].getVisible()==False:
			count=0
			index=0
			for x in self["List"].list:
				if self.__item==x[0]:
					index=count
				count+=1
			self["List"].setIndex(index)
			self["List_BG"].show()
			self["List"].show()
		
		if self["Progress"].getVisible()==False:
			self["Progress"].show()
			self["Icon0"].show()
			self["Icon1"].show()
			self["LabelTitle"].show()
			self["Infobar_BG"].show()
			if isinstance(self.__item,CStreamItem) and self.__item.rawdata!=None:
				pass
			else:
				self["Icon2"].show()
				self["LabelCount"].show()
		
		if self.timeout:
			self.__timer.start(self.timeout*1000,True)
		
	def KeyInfo(self):
		self.KeyStop()
		if isinstance(self.__item,CStreamItem) and self.__item.rawdata!=None:#Nicht bei Airplay bildern
			return
		self.__ExternScreen=self.session.openWithCallback(self.__MediaInfoExit, GeminiInfoScreen, self.__item, self.__itemlist, canPlay=True)
			
	def __MediaInfoExit(self,val=None):
		self.__ExternScreen=None
		if val and isinstance(val, CFileItem) and hasattr(val,"playnow") and val.playnow:
			val.playnow=False
			count=0
			for x in self["List"].list:
				if val==x[0]:
					self.__item=x[0]
					self["List"].setIndex(count)
					break
				count+=1
			self.showMainPic()
		
	def KeyMenu(self):
		self.KeyStop()
		clist = []
		clist.append(getConfigListEntry(_("Slideshow Picture Animation"), gpconfset.geminiGlobal.pic_ani))
		clist.append(getConfigListEntry(_("Slideshow Interval (sec.)"), gpconfset.geminiGlobal.pic_slidetimer))
		clist.append(getConfigListEntry(_("Automatically rotate images"), gpconfset.geminiGlobal.pic_rotate))
		clist.append(getConfigListEntry(_("Infobar by player start"), gpconfset.geminiGlobal.pic_infobar_onstart))
		clist.append(getConfigListEntry(_("Stop current Service"), gpconfset.geminiGlobal.pic_stop_plaback))
		self.__ExternScreen=self.session.openWithCallback(self.__readConfig, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))

#-----------------------------------SlideShow------------------------------------------------

	def KeyPlayPause(self):
		if self.__slideshowtimer.isActive():
			self["Icon1"].setPixmapNum(0)
			self.__slideshowtimer.stop()
			self["SlideShowCount"].hide()
		else:
			self["Icon1"].setPixmapNum(1)
			self["SlideShowCount"].show()
			self.__slideshowCounter=self.__slidetimer
			self.KeyRight()
			self.__slideshowtimer.start(1000,True)

	def KeyStop(self):
		if self.__slideshowtimer.isActive():
			self["Icon1"].setPixmapNum(0)
			self.__slideshowtimer.stop()
			self["SlideShowCount"].hide()

	def __startSlideshowtimer(self):	
		self["SlideShowCount"].setText("%d" %self.__slideshowCounter)

		self.__slideshowCounter-=1
		if self.__slideshowCounter<0:
			self.__slideshowCounter=self.__slidetimer
			self.KeyRight()
		self.__slideshowtimer.start(1000,True)

#--------------------------------Bild-drehen und decodieren-----------------------------

	def __decodePicture(self, picInfo=""):
		self["IconWait"].hide()
		self.__paintPicture()
			
	def __paintPicture(self):
		if self.__ShowPicNow:
			ptr = self.picload.getData()
			if ptr != None:
				self.__ShowPicNow=False
				self.__setLCDWidgets("PictureLCD",ptr)
				self["Pic"].instance.setPixmap(ptr)
				self["Pic"].instance.show()

	
	def __startRotate(self):
		try:
			if GCOMM_DEBUG:
				Log.e("start Rotate %s" %self.__item.fullname)
			img=None
			ori = self.__item.metadata.get('Orientation')
			if isinstance(self.__item, CFileItem):
				img=PILImage.open(self.__item.fullname)
			elif isinstance(self.__item, CStreamItem):
				if self.__item.rawdata:#Binar-Daten, z.B. von Airplay
					img=PILImage.open(self.__item.fullname)
				elif self.__item.upnpItem:#Upnp
					img=PILImage.open(self.__item.fullname)
				elif self.__item.url:#URL
					img=PILImage.open(self.__item.dynPicPath)
			
			if img:
				if ori==8:
					tmpimg = img.rotate(90,resample=PILImage.NEAREST)#BILINEAR, BICUBIC
				elif ori==6:
					tmpimg = img.rotate(-90,resample=PILImage.NEAREST)
				else:#3
					tmpimg = img.rotate(-180,resample=PILImage.NEAREST)

				tmpimg.save(self.PICPLAYERTMPFILE, "JPEG")
				self.picload.startDecode(self.PICPLAYERTMPFILE)
				self.__setProgressPic()
		except Exception as e:
			Log.e(e)

	def showMainPic(self):
		self["IconWait"].show()
		self.__ShowPicNow=True

		if isinstance(self.__item, CFileItem):#Normales File
			self["LabelTitle"].setText(self.__item.name)
			if self.__canrotate and self.__item.ext!="svg":#wenn drehen ok, dann exif lesen und drehen wenn nötig
				if len(self.__item.metadata)==0:
					getPicInfoData(self.__item)

				ori = self.__item.metadata.get('Orientation')
				if ori==8 or ori==6 or ori==3:
					self.__rotatetimer.start(100,True)
					return

			
			self.picload.startDecode(self.__item.fullname)
		elif isinstance(self.__item, CStreamItem):#Stream
			if self.__item.rawdata:#Binar-Daten, z.B. von Airplay
				self.__item.fullname=self.PICPLAYERTMPFILE
				with open(self.__item.fullname, "w") as f:
					f.write(self.__item.rawdata)
					
				if pathExists(self.__item.fullname):
					if self.__canrotate:
						getPicInfoData(self.__item)
						ori = self.__item.metadata.get('Orientation')
						#Log.e("Binary %r" %self.__item.metadata)
						if ori==8 or ori==6 or ori==3:
							self.__rotatetimer.start(100,True)
							return
					self.__item.dynPicPath=self.__item.fullname
					self.picload.startDecode(self.__item.fullname)
			elif self.__item.upnpItem:#Upnp
				if pathExists(self.__item.fullname):
					if len(self.__item.metadata)==0:
						getPicInfoData(self.__item)
					if self.__canrotate:
						#Log.e("Upnp %r" %self.__item.metadata)
						ori = self.__item.metadata.get('Orientation')
						if ori==8 or ori==6 or ori==3:
							self.__rotatetimer.start(100,True)
							return
					self.picload.startDecode(self.__item.fullname)
				else:
					gpDownloader().start(self.__item.url, self.__PictureDownloaded, self.__item, self.__item.fullname)
			elif self.__item.url:#URL
				if not self.__item.dynPicPath:
					self.__item.dynPicPath=self.CacheDir + "/pics_" + CreateMD5(md5str=self.__item.url) + getUrlExtension(self.__item.url)

				if pathExists(self.__item.dynPicPath):
					if len(self.__item.metadata)==0:
						getPicInfoData(self.__item)
					if self.__canrotate:
						Log.e("URL %r" %self.__item.metadata)
						ori = self.__item.metadata.get('Orientation')
						if ori==8 or ori==6 or ori==3:
							self.__rotatetimer.start(100,True)
							return
					self.picload.startDecode(self.__item.dynPicPath)
				else:
					gpDownloader().start(self.__item.url, self.__PictureDownloaded, self.__item, self.__item.dynPicPath)
		self.__setProgressPic()
		
	def __PictureDownloaded(self,data):
		if data[0]=="error":
			Log.e("%s %s" %(self.__item.url, data[1]))
		else:
			item=data[0]
			filename=data[1]
			if self.__canrotate:
				getPicInfoData(item)#Muss gedreht werden
				Log.e(self.__item.metadata)
				ori = item.metadata.get('Orientation')
				if ori==8 or ori==6 or ori==3:
					self.__rotatetimer.start(100,True)
					return
			self.picload.startDecode(filename)
