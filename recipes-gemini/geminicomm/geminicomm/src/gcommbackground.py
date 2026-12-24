# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.lib.libgeminiplayer import Cplayer

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Sources.StaticText import StaticText
from Components.Pixmap import Pixmap
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.AVSwitch import AVSwitch
from Components.config import config, ConfigSubsection, ConfigInteger, ConfigSelection, ConfigText, getConfigListEntry, NoSave, ConfigNothing
from enigma import eActionMap, eTimer, eServiceReference, ePicLoad

class LibPlayerEvent(object):
	GPLAYER_NOLOOP=0
	GPLAYER_LOOP=1

	GPLAYER_STATUS=0
	GPLAYER_ERROR=1
	GPLAYER_TIME_URL=2
	GPLAYER_TITLE=3
	GPLAYER_ARTIST=4
	GPLAYER_COVER=5
	GPLAYER_MUTE=6
	GPLAYER_VOLUME=7
	GPLAYER_ALBUM=8
	GPLAYER_GENRE=9
	GPLAYER_BITRATE=10
	
	GPLAYER_STAT_NONE=0
	GPLAYER_STAT_PLAYING=1
	GPLAYER_STAT_SEEKFF=2
	GPLAYER_STAT_SEEKREV=3
	GPLAYER_STAT_EOF=4
	GPLAYER_STAT_STOPPED=5
	GPLAYER_STAT_PAUSED=6
	GPLAYER_STAT_PLAYINGNEXT=7
	GPLAYER_STAT_READY=8
	
	def __init__(self):
		self.clean()
		self.CurrVolume=0
		self.CurrMute=0
		
		self.NextPlayTimer = eTimer()
		self.NextPlayTimer.callback.append(self.__NextPlayCallback) if hasattr(self.NextPlayTimer, 'callback') else setattr(self, '_tconn', self.NextPlayTimer.timeout.connect(self.__NextPlayCallback))
		
	#def getDMMAlsaDevice(self):
	#	return "hw:0,0"
		
	def clean(self):
		self.PlayTitle=""
		self.PlayArtist=""
		self.PlayAlbum=""
		self.PlayGenre=""
		self.PlayerBitrate=""
		self.Coverfile=""
		self.LastError=""
		self.LastStatus=self.GPLAYER_STAT_NONE
		self.CurrSource=""
		self.TotalTime=0
		self.PlayTime=0
		self.Percent=0
		
	def LPEvent(self, func, value):
		if func==self.GPLAYER_STATUS:
			if value=="PLAYING":
				self.LastStatus=self.GPLAYER_STAT_PLAYING
			elif value=="SEEKFF":
				self.LastStatus=self.GPLAYER_STAT_SEEKFF
			elif value=="SEEKREV":
				self.LastStatus=self.GPLAYER_STAT_SEEKREV
			elif value=="EOF":
				self.LastStatus=self.GPLAYER_STAT_EOF
				self.NextPlayTimer.start(400,True)
			elif value=="STOPPED":
				self.clean()
				self.CleanWidgets()
				self.LastStatus=self.GPLAYER_STAT_STOPPED
			elif value=="PAUSED":
				self.LastStatus=self.GPLAYER_STAT_PAUSED
			elif value=="NEXTPLAY":
				self.NextPlayTimer.start(400,True)
			elif value=="READY":
				self.LastStatus=self.GPLAYER_STAT_READY
			else:
				self.LastStatus=self.GPLAYER_STAT_NONE
				
		elif func==self.GPLAYER_TIME_URL:
			val = value.split(' ',2)
			if len(val)==3:
				self.Percent=0
				self.TotalTime = int(val[0])
				self.PlayTime = int(val[1])
				self.CurrSource = val[2]
				
				if self.TotalTime > 0 and self.PlayTime >= 0:
					prozvalue = self.PlayTime*100/self.TotalTime
					if prozvalue >= 0 and prozvalue <= 100:
						self.Percent=prozvalue
		elif func==self.GPLAYER_TITLE:
			self.PlayTitle=value
		elif func==self.GPLAYER_ARTIST:
			self.PlayArtist=value
		elif func==self.GPLAYER_ALBUM:
			self.PlayAlbum=value
		elif func==self.GPLAYER_GENRE:
			self.PlayGenre=value
		elif func==self.GPLAYER_COVER:
			self.Coverfile=value
		elif func==self.GPLAYER_BITRATE:
			self.PlayerBitrate=value
		elif func==self.GPLAYER_VOLUME:
			self.CurrVolume=int(value)
		elif func==self.GPLAYER_MUTE:
			self.CurrMute=int(value)
		elif func==self.GPLAYER_ERROR:
			self.LastError=value

		self.EventUpdate(func)
		
	def __NextPlayCallback(self):
		self.CleanWidgets()
		self.NextTitelPlay()

#--------------------------------------------Background--------------------------------------------

class gBackGround(object):
	def __init__(self,session,lastservice):
		self.session = session
		self.__lastservice=lastservice
		self.__slotActionMap = eActionMap.getInstance().bindAction('', -0x1FFFFFFF, self.__keyPressed)
		self.__libbgplayer = Cplayer()
		self.loadConfigBG(True)
		
		self.SlideshowFiles=[]
		self.SlideshowIndex=0
		self.SlideshowCounter=0
		
		self.SlideShowTimer = eTimer()
		self.SlideShowTimer.callback.append(self.__NextPicture) if hasattr(self.SlideShowTimer, 'callback') else setattr(self, '_tconn', self.SlideShowTimer.timeout.connect(self.__NextPicture))
		
		self.__NextPlay_Timer = eTimer()
		self.__NextPlay_Timer.callback.append(self.__playNextBackgroundPath) if hasattr(self.__NextPlay_Timer, 'callback') else setattr(self, '_tconn', self.__NextPlay_Timer.timeout.connect(self.__playNextBackgroundPath))
		
	def AudioDevices(self):
		alist=[]
		for x in self.__libbgplayer.getAlsaDevices():
			name=x[2]
			if name=="SPDIF-B-dummy-alsaPORT-HDMI dummy-0":
				name="HDMI"
			elif name=="SPDIF-dummy-alsaPORT-spdif dummy-1":
				name="SPDIF"
			elif name=="TDM-B-dummy-alsaPORT-btpcm multicodec-2":
				continue
			#	name="Box-Bluetooth"
			elif name=="BCM PCM":
				name="HDMI/SPDIF"
			typ="Card"
			if x[3]==0:
				typ="Virtual"
			alist.append({'addr':x[0], 'devname': x[1], 'name': name, 'type': typ})
		return alist
		
	def StartBackground(self):
		if GCOMM_DEBUG:
			Log.e(self.BGFunction)
		self.SlideShowTimer.stop()
		self.__libbgplayer.stop()
		self["SlideShowCount"].hide()
		self["MainPic"].hide()

		if self.BGFunction=="tv_channel":
			self.__nextPlayPath=None
			if config.plugins.Webinterface.http.enabled.value == True:
				self.__nextPlayPath="http://127.0.0.1:8001/%s"%self.__lastservice.toString()
			elif config.plugins.Webinterface.https.enabled.value == True:
				if config.plugins.Webinterface.https.auth == "":
					self.__nextPlayPath="https://127.0.0.1:8001/%s"%self.__lastservice.toString()
				else:
					self.__nextPlayPath="https://%s@127.0.0.1:8001/%s"%(config.plugins.Webinterface.https.auth.value, self.__lastservice.toString())
			else:
				self.session.open(MessageBox, _("Please enable Webinterface streaming server!"), MessageBox.TYPE_ERROR, timeout=5)

			if self.__nextPlayPath:
				Log.i("Channel '%s'" %self.__nextPlayPath)
				if self.__libbgplayer.start_noaudio(self.__nextPlayPath, LibPlayerEvent.GPLAYER_NOLOOP)==1:#Läuft schon
					self.__NextPlay_Timer.start(2000,True)
					
		elif self.BGFunction=="loop_movie":
			self.__nextPlayPath=self.__MovieFile
			if pathExists(self.__nextPlayPath):
				Log.i("Movie '%s'" %self.__nextPlayPath)
				if self.__libbgplayer.start_noaudio(self.__nextPlayPath, LibPlayerEvent.GPLAYER_LOOP)==1:#Läuft schon
					self.__NextPlay_Timer.start(2000,True)
			else:
				self.session.open(MessageBox, _("file '%s' was not found") %self.__nextPlayPath, MessageBox.TYPE_ERROR, timeout=5)
		elif self.BGFunction=="cover":
			try:
				commands.getstatusoutput("showiframe '%s'" %self.__RadioMVI)
				self.picload.startDecode(self.StaticPic)
			except Exception as e:
				Log.e(e)
		elif self.BGFunction=="slideshow":
			try:
				commands.getstatusoutput("showiframe '%s'" %self.__RadioMVI)
				for name in os.listdir(self.__SlideshowDir):
					full_name = os.path.join(self.__SlideshowDir, name)
					if pathExists(full_name):
						if os.path.isdir(full_name)==False:
							extension = os.path.splitext(name)
							if len(extension)>1:
								extension = extension[-1].lower()
								if extension in EXTENSIONS:
									if EXTENSIONS[extension]=='picture':
										self.SlideshowFiles.append(full_name)
			except Exception as e:
				Log.e(e)
			Log.i("slideshow pictures %d" %len(self.SlideshowFiles))
			if len(self.SlideshowFiles)>0:
				if gpconfset.geminiGlobal.gbackground_sliderandom.getValue():
					random.shuffle(self.SlideshowFiles)
				else:
					self.SlideshowFiles.sort()
				self.SlideshowIndex=0
				self.picload.startDecode(self.SlideshowFiles[self.SlideshowIndex])
				self.SlideshowCounter=self.__SlideshowTime
				self.SlideShowTimer.start(1000,True)
		else:
			commands.getstatusoutput("showiframe '%s'" %self.__RadioMVI)
			self.picload.startDecode(self.StaticPic)
			
	def __playNextBackgroundPath(self):
		if self.__libbgplayer.start_noaudio(self.__nextPlayPath, LibPlayerEvent.GPLAYER_NOLOOP)==1:#Läuft schon
			Log.e("player running1")
		
	def loadConfigBG(self,val):
		if val:
			self.NoCoverFound = myLoadPixmap("no_picture.svg", GCOMM_IMAGES)
			self.BGFunction = gpconfset.geminiGlobal.gbackground_func.getValue()
			self.__MovieFile = gpconfset.geminiGlobal.gbackground_movie.getValue()
			self.StaticPic = gpconfset.geminiGlobal.gbackground_staticpic.getValue()
			if pathExists(self.StaticPic)==False:
				self.StaticPic = "/usr/lib/enigma2/python/Plugins/GP5/geminicomm/images/sound_back.jpg"
			self.__SlideshowDir = gpconfset.geminiGlobal.gbackground_slideshow.getValue()
			self.__SlideshowTime = gpconfset.geminiGlobal.gbackground_slidetimer.getValue()
			
			self.__RadioMVI=resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml","/radio.mvi"))
			if pathExists(self.__RadioMVI)==False:
				self.__RadioMVI="/usr/share/enigma2/gp4radio.mvi"
		
	def __keyPressed(self, key=None, flag=None):
		if flag is not None and flag==1:
			self.KeyPressed(key)
		return 0

	def ExitBackground(self):
		self.SlideShowTimer.stop()
		self.__slotActionMap = None
		self.__libbgplayer.stop()
		del self.__libbgplayer
		del self.picload
		del self.picload_conn
		del self.coverload
		del self.coverload_conn
		
	def defPicture(self):
		sc = AVSwitch().getFramebufferScale()
		
		self.picload = ePicLoad()
		self.picload_conn = self.picload.PictureData.connect(self.__decodePicture)
		#self.picload.setPara([self["MainPic"].instance.size().width(), self["MainPic"].instance.size().height(), sc[0], sc[1], 0, 1, "#ff000000"])
		self.picload.setParameters(self["MainPic"].instance.size(),eSize(sc[0],sc[1]),False,0,0xff000000)
		
		if gpconfset.geminiGlobal.gbackground_slideshowani.getValue():
			self["MainPic"].instance.setShowHideAnimation(searchAnimation("gcomm_splayer_slideshow"))
		
		self.coverload = ePicLoad()
		self.coverload_conn = self.coverload.PictureData.connect(self.__decodeCover)
		#self.coverload.setPara([self["Cover_Pic"].instance.size().width(), self["Cover_Pic"].instance.size().height(), sc[0], sc[1], 0, 1, "#ff000000"])
		self.coverload.setParameters(self["Cover_Pic"].instance.size(),eSize(sc[0],sc[1]),False,0,0xff000000)
		
	def __decodeCover(self, picInfo=""):
		ptr = self.coverload.getData()
		if ptr != None:
			self["Cover_Pic"].setPixmap(ptr)
			try:
				if isinstance(self.session.summary.get("PictureLCD"),Pixmap):
					self.session.summary["PictureLCD"].setPixmap(ptr)
			except:
				pass
			
	def __decodePicture(self, picInfo=""):
		ptr = self.picload.getData()
		if ptr != None:
			self["MainPic"].setPixmap(ptr)
			if self.BGFunction=="slideshow" or self.BGFunction=="cover" or self.BGFunction=="staticpic":
				self["MainPic"].show()
			else:
				self["MainPic"].hide()

	def dummyKey(self):
		pass
		
	def __NextPicture(self):
		if self.BGFunction=="slideshow":
			if self.SlideshowCounter>0:
				self["SlideShowCount"].setText(str(self.SlideshowCounter))
				self["SlideShowCount"].show()
			self.SlideshowCounter-=1
			if self.SlideshowCounter<0:
				self.SlideshowCounter=self.__SlideshowTime
				self.SlideshowIndex+=1
				if self.SlideshowIndex>=len(self.SlideshowFiles):
					self.SlideshowIndex=0
				self.picload.startDecode(self.SlideshowFiles[self.SlideshowIndex])
			
			self.SlideShowTimer.start(1000,True)
		else:
			self["MainPic"].hide()
