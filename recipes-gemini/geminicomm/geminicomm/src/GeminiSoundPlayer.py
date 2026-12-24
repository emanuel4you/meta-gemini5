# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .gcommbackground import *
from .GeminiHelpScreens import GeminiCBox, GPSummarySound, GeminiSetupSmall, StopEnigmaPlayback, GPMessagebox
from .GeminiInfoScreen import GeminiInfoScreen
from Plugins.GP5.lib.libgeminiplayer import Cplayer

from Plugins.GP5.geminilocale.gLocale import ArchBox

from Screens.Screen import Screen
from Screens.HelpMenu import HelpableScreen
from Screens.InfoBarGenerics import InfoBarNotifications

from Components.ServiceEventTracker import ServiceEventTracker
from enigma import iPlayableService, iRdsDecoder, eDVBVolumecontrol, eTimer, eEPGCache, eServiceReference

from Components.ActionMap import ActionMap, NumberActionMap
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.Sources.Progress import Progress
from Components.Pixmap import Pixmap, MultiPixmap
from Components.Sources.List import List
from Components.ProgressBar import ProgressBar
from Components.config import getConfigListEntry
from Components.SystemInfo import SystemInfo

from random import shuffle
from time import time as getTime, localtime

try:
	from Plugins.GP5.geminifilebrowser.gcommandertools import gcommanderthread, ThreadItem
	GBROWSERFOUND=True
except:
	GBROWSERFOUND=False
	
try:
	from Plugins.GP5.gemininetcast.ripper import GSripper
	RIPPERFOUND=True
except:
	RIPPERFOUND=False

#--------------------------Player------------------------------------

class GeminiSoundPlayer(Screen,InfoBarNotifications,HelpableScreen,gBackGround,LibPlayerEvent, StopEnigmaPlayback):
	def __init__(self, session, item, itemlist=[], EOFcallback=None, isPlayList=False, serverFunctionList={}):
		#AC3-Downmix an
		if ArchBox=="aarch64":
			try:
				from enigma import eAudioManager
			except ImportError:
				eAudioManager = None
			self.__currAC3Mode=eAudioManager.getInstance().getMode(eAudioManager.OUTPUT_HDMI, eAudioManager.FMT_AC3)
			if gpconfset.geminiGlobal.sound_ac3downmixbystart.getValue() and SystemInfo["CanDownmixAC3"]:
				Log.i("AC3-Downmix by start")
				eAudioManager.getInstance().setMode(eAudioManager.OUTPUT_HDMI, eAudioManager.MODE_DOWNMIX, eAudioManager.FMT_AC3)
		
		Screen.__init__(self, session)
		self.skinName = "GeminiSoundPlayer_v1"
		HelpableScreen.__init__(self)
		InfoBarNotifications.__init__(self)
		StopEnigmaPlayback.__init__(self, session, True)
		
		gBackGround.__init__(self, session, self.lasteservice)
		LibPlayerEvent.__init__(self)
		
		self.__readConfig(True)

		self["actions"] = ActionMap(["GActions"],
		{
			"instantRecord": self.KeyRec,
			"red": self.KeyRec,
			"green": self.KeyGreen,
			"yellow": self.KeyYellow,
			"blue": self.KeyMenu,
			"playpause": self.KeyPlayPause,
			"stop": self.dummyKey,
			"historyBack": self.dummyKey,
			"historyNext": self.dummyKey,
			"1": self.dummyKey,
			"3": self.dummyKey,
			"4": self.dummyKey,
			"6": self.dummyKey,
			"7": self.dummyKey,
			"9": self.dummyKey,
			"volumeUp": self.KeyVolumeUp,
			"volumeDown": self.KeyVolumeDown,
			"mute": self.dummyKey,
			"seekBack": self.dummyKey,
			"seekFwd": self.dummyKey,
			"right": self.KeyRight,
			"left": self.KeyLeft,
			"down": self.KeyDown,
			"up": self.KeyUp,
			"exit": self.KeyExit,
			"info": self.KeyInfo,
			"menu": self.KeyMenu,
			"ok": self.KeyOk
		}, -1)
		
		self["Cover_Pic"] = Pixmap()
		self["Infobar_BG"] = Pixmap()
		self["MainPic"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["IconRec"] = MultiPixmap()
		self["Icon1"] = MultiPixmap()
		self["IconDevice"] = MultiPixmap()
		self["IconAudio"] = MultiPixmap()
		self["Icon2"] = Pixmap()
		self["IconInfo"] = Pixmap()
		self["LabelTitle"] = Label()
		self["LabelArtist"] = Label()
		self["LabelInfo"] = Label()
		self["LabelCount"] = Label()
		self["LabelTime"] = Label()
		self["SlideShowCount"] = Label()
		self["Progress"] = ProgressBar()
		self["List"] = List()
		self["List_BG"] = Label()
		self["LabelClock"] = Label()
		
		self["List_BG"].hide()
		self["List"].hide()
		
		self["VolumeMute"] = MultiPixmap()
		self["VolumeBG"] = Pixmap()
		self["VolumeProgress"] = Progress()
		self["VolumeLabel"] = StaticText()

		self.__item=item
		self.__itemlist=itemlist
		self.LastStatus=self.GPLAYER_STAT_STOPPED
		self.__EOFcallback=EOFcallback
		self.__isPlayList=isPlayList
		gpconfset.geminiGlobal.sound_random.setValue(False)
		self.__epgTitleFound=False
		self.__lastIndex = 0
		self.__ExternScreen=None
		self.__StreamURI=None
		self.__serverFunctionList=serverFunctionList
		
		#Icons2Pictures
		self.__icon2PicNeutral=myLoadPixmap("circle.svg", GCOMM_IMAGES)
		self.__icon2PicShuffle=myLoadPixmap("circle_shuffle.svg", GCOMM_IMAGES)
		self.__icon2PicRepeat=myLoadPixmap("circle_repeat.svg", GCOMM_IMAGES)
		self.__icon2PicShuffleRepeat=myLoadPixmap("circle_shuffle_repeat.svg", GCOMM_IMAGES)

		#Alsa ausschalten bei ONE
		if ArchBox=="aarch64":
			try:
				from enigma import eAlsaOutput
			except ImportError:
				eAlsaOutput = None
			eAlsaOutput.getInstance(eAlsaOutput.HDMI).close()
			eAlsaOutput.getInstance(eAlsaOutput.SPDIF).close()
			
		#Volume
		self.__volctrl=eDVBVolumecontrol.getInstance()
		self.CurrVolume=gpconfset.geminiGlobal.sound_volumelast.getValue()

		self.CurrMute=int(self.__volctrl.isMuted())
		if self.CurrMute:
			from GlobalActions import globalActionMap
			globalActionMap.actions["volumeMute"]()
			self.CurrMute=0

		#Lib
		self.__libgplayer = Cplayer(self.CurrVolume,self.CurrMute)
		self.__libgplayer.callback = self.LPEvent
		
		#Audio-Devices
		self.__CurrDevice=gpconfset.geminiGlobal.sound_lastdev.getValue()
		savedDevFound=False
		self.__AudioDevices=self.AudioDevices()
		for x in self.__AudioDevices:
			if x['addr']==self.__CurrDevice:
				savedDevFound=True
		if savedDevFound==False:
			self.__CurrDevice="hw:0,0"
			gpconfset.geminiGlobal.sound_lastdev.setValue(self.__CurrDevice)
			
		
		#Uhrzeit
		self.__poll_timer = eTimer()
		self.__poll_timer.callback.append(self.__ClockPoll) if hasattr(self.__poll_timer, 'callback') else setattr(self, '_tconn', self.__poll_timer.timeout.connect(self.__ClockPoll))
		self.__poll_timer.start(2000,True)
		
		#HideTimer und Start
		self.__timer = eTimer()
		self.__timer.callback.append(self.__HideInfobar) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__HideInfobar))
		
		if GBROWSERFOUND:
			gcommanderthread.addCallback(self.__CheckBGAction)
		self.onFirstExecBegin.append(self.__firstStart)

	def createSummary(self):
		return GPSummarySound
		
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
		if force==False and self["List_BG"].getVisible() and len(self.__itemlist)>2:
			self["List_BG"].hide()
			self["List"].hide()
			return
		if force==False and self["Progress"].getVisible():
			self.__HideInfobar()
			return

		pathRemove(GEMINICACHEDIR + "/tmppic")
		gpconfset.geminiGlobal.sound_volumelast.setValue(self.CurrVolume)
		if GBROWSERFOUND:
			gcommanderthread.removeCallback(self.__CheckBGAction)
		self.__libgplayer.stop()
		del self.__libgplayer
		self.ExitBackground()
		gpconfset.geminiGlobal.save()
		self.RestartEnigmaService()
		#AC3 Downmix
		if ArchBox=="aarch64":
			try:
				from enigma import eAudioManager
			except ImportError:
				eAudioManager = None
			if gpconfset.geminiGlobal.sound_ac3downmixbystart.getValue() and SystemInfo["CanDownmixAC3"]:
				eAudioManager.getInstance().setMode(eAudioManager.OUTPUT_HDMI, self.__currAC3Mode, eAudioManager.FMT_AC3)

		if self.__isPlayList:
			self.close(None)
		else:
			self.close(self.__item)
		cleanModul("Plugins.GP5.geminicomm.gcommbackground",GCOMM_DEBUG)
		cleanModul(__name__,GCOMM_DEBUG)

	def __ClockPoll(self):
		#Uhr
		currtime=getTime()
		t = localtime(currtime)
		self["LabelClock"].setText("%02d:%02d" % (t.tm_hour, t.tm_min))
		self.__poll_timer.start(1000,True)


#------------------------Externe-Funktionen----------------------------
	
	def extNextTitle(self,item,itemlist=[]):
		if GCOMM_DEBUG:
			Log.e(len(itemlist))
		if self.__ExternScreen:
			self.__ExternScreen.close()
		self.__item=item
		self.__itemlist=itemlist
		self.PlaySound()
		
	def getCurrentVolume(self):
		return self.CurrVolume
		
	def getCurrentMute(self):
		return bool(self.CurrMute)
		
	def pauseService(self):
		self.KeyPlayPause()
		
	def unPauseService(self):
		self.KeyPlayPause()

	def getPosition(self):
		return self.PlayTime
		
	def getLength(self):
		return self.TotalTime
		
	def seekTo(self,pos):
		if self.LastStatus==self.GPLAYER_STAT_PLAYING:
			jump=pos-self.PlayTime
			if GCOMM_DEBUG:
				Log.e("%d %d" %(pos,jump))

			if jump<0:
				if ArchBox=="aarch64" or ArchBox=="mipsel":
					self.__libgplayer.seek(str(jump))
			elif jump>0:
				if ArchBox=="aarch64" or ArchBox=="mipsel":
					self.__libgplayer.seek(str(jump))
				else:
					self.__libgplayer.seek("10")
		
	def getPlayerState(self):
		if self.LastStatus==self.GPLAYER_STAT_STOPPED:
			return "stop"
		elif self.LastStatus==self.GPLAYER_STAT_EOF:
			return "eof"
		elif self.LastStatus==self.GPLAYER_STAT_PLAYING:
			return "play"
		elif self.LastStatus==self.GPLAYER_STAT_PAUSED:
			return "pause"
		return "none"
	
	def getCounterPlayer(self):
		count=self["List"].count()
		if count:
			return "%d/%d" %(self["List"].getIndex()+1,count)
		return "none"
		
	def getPlayerItem(self):
		return self.__item

#------------------------------Keys----------------------------------------

	def KeyGreen(self):
		menu=[]
		index=0
		if len(self.__item.AudioStreams)>1:
			for x in self.__item.AudioStreams:
				text="%s %02d %s" %(("* " if (x.selected) else ""),x.id+1, x.quality)
				if x.selected:
					index=x.id
				menu.append((text,x))

		if len(menu):
			skinname="gcomm_player_icon_audio"
			self.__ExternScreen=self.session.openWithCallback(self.__GreenCallback, GeminiCBox, list=menu, text="%s-%s" %(_("Audio"),_("Streams")), BorderColor="green", SelectionPicture="cursor_green.svg", iconPic=myLoadPixmap("audio_green.svg", GCOMM_IMAGES), extraExit="green", skinname=skinname, setIndex=index, custom_animation=searchAnimation(skinname))
			
	def __GreenCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return

		newtrack = what[1]
		isequal=False
		for x in self.__item.AudioStreams:
			if x.selected and x==newtrack:
				isequal=True
		if not isequal:
			Log.e(newtrack)
			for x in self.__item.AudioStreams:
				x.selected=False
				if x==newtrack:
					x.selected=True
			self.__selectStream()

	def KeyYellow(self):#Playback on the device
		menu=[]
		index=0
		count=0
		for x in self.__AudioDevices:
			issel=""
			if x['addr']==self.__CurrDevice:
				index=count
				issel="(*) "
			menu.append((_("%sPlayback on device '%s'") %(issel, x['name']), x['addr']))
			count+=1
				
		if len(menu):
			skinname="gcomm_player_icon_sub"
			self.__ExternScreen=self.session.openWithCallback(self.__YellowCallback, GeminiCBox, list=menu, text=_("Audio Devices"), BorderColor="yellow", SelectionPicture="cursor_yellow.svg", iconPic=myLoadPixmap("sub_yellow.svg", GCOMM_IMAGES), extraExit="yellow", skinname=skinname, setIndex=index, custom_animation=searchAnimation(skinname))

	def __YellowCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return
		newDevice=what[1]
		
		if self.LastStatus==self.GPLAYER_STAT_STOPPED or self.LastStatus==self.GPLAYER_STAT_NONE or self.LastStatus==self.GPLAYER_STAT_PLAYING:
			if self.__CurrDevice!=newDevice:
				self.__CurrDevice=newDevice
				gpconfset.geminiGlobal.sound_lastdev.setValue(self.__CurrDevice)
				Log.i("new CurrDevice=%s lastState=%d" %(self.__CurrDevice,self.LastStatus))
				if self.LastStatus==self.GPLAYER_STAT_PLAYING:
					if isinstance(self.__item, CFileItem):
						if self.__libgplayer.start(self.__item.fullname, self.__CurrDevice)==1:#Wenn schon ein Stück läuft
							self.__libgplayer.nextplay()
					else:
						self.__selectStream()

	def KeyInfo(self):
		self.__ExternScreen=self.session.openWithCallback(self.__MediaInfoExit, GeminiInfoScreen, self.__item, self.__itemlist, canPlay=True)
			
	def __MediaInfoExit(self,val=None):
		self.__ExternScreen=None
		if val and hasattr(val,"playnow") and val.playnow:
			val.playnow=False
			count=0
			for x in self["List"].list:
				if val==x[0]:
					self.__item=x[0]
					self["List"].setIndex(count)
					break
				count+=1
			self.PlaySound()
			
	def KeyOk(self):
		if len(self.__itemlist)<1:
			return

		if self["List_BG"].getVisible():
			sel = self["List"].getCurrent()
			if sel:
				self.__item=sel[0]
				self.PlaySound()
		#else:
		#	if self.timeout==0:
		#		self.__HideInfobar()
	
	def KeyPlayPause(self):
		if self.LastStatus==self.GPLAYER_STAT_STOPPED or self.LastStatus==self.GPLAYER_STAT_NONE:
			self.PlaySound()
		else:
			self.__libgplayer.pause()
		
	def KeyLeft(self):
		if len(self.__itemlist)<1:
			return
			
		if self["List_BG"].getVisible():
			self["List"].pageUp()
		else:
			self["List"].selectPrevious()
			sel = self["List"].getCurrent()
			if sel:
				self.__item=sel[0]
				self.PlaySound()
			
	def KeyRight(self):
		if len(self.__itemlist)<1:
			return

		if self["List_BG"].getVisible():
			self["List"].pageDown()
		else:
			self["List"].selectNext()
			sel = self["List"].getCurrent()
			if sel:
				self.__item=sel[0]
				self.PlaySound()
				
	def KeyRec(self):
		if isinstance(self.__item, CStreamItem) and RIPPERFOUND:
			if self.__StreamURI and getUrlExtension(self.__StreamURI)==".mp3":
				self.session.open(GSripper,self.__StreamURI)
			else:
				self.session.open(GPMessagebox, _("URL cannot be used"), timeout=5, iserror=True)
			
	def KeyVolumeUp(self):
		self.__libgplayer.setVolume(gpconfset.geminiGlobal.sound_volumestep.getValue())
		
	def KeyVolumeDown(self):
		self.__libgplayer.setVolume(-gpconfset.geminiGlobal.sound_volumestep.getValue())

	def KeyPressed(self,key):#gBackGround
		#Log.e(key)
		if key==174:#Exit
			return
		elif key==116:#Power
			from Screens.Standby import inStandby
			if inStandby is None:
				from Screens.Standby import Standby
				self.session.open(Standby)
				Log.i("Power off")
				self.KeyExit(True)
				return
		
		if self.execing:#Fenster aktiv?
			if key==352 and self["Progress"].getVisible():#OK
				if self["List_BG"].getVisible() and self.timeout==0:
					self["List_BG"].hide()
					self["List"].hide()
				else:
					if self["Progress"].getVisible():
						self.__HideInfobar()
				return

			if key==113:#mute
				if self.__SoftMute:
					self.__libgplayer.setMute()
			#elif key==114:#volume-
			#	self.KeyVolumeDown()
			#elif key==115:#volume+
			#	self.KeyVolumeUp()
			elif key==128:#Stop
				self.__libgplayer.stop()
			elif key==407:
				self.KeyRight()
			elif key==412:
				self.KeyLeft()
			elif key==163:#Sprung vorwärts variable
				if gpconfset.geminiGlobal.sound_seekasnext.getValue():#Spulen als Sprung
					self.KeyRight()
				else:
					if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
						if self.LastStatus==self.GPLAYER_STAT_PLAYING:
							self.__libgplayer.seek(str(self.__JumpTime))
			elif key==165:#Sprung zurück variable
				if gpconfset.geminiGlobal.sound_seekasnext.getValue():#Spulen als Sprung
					self.KeyLeft()
				else:
					if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
						if self.LastStatus==self.GPLAYER_STAT_PLAYING:
							self.__libgplayer.seek(str(-self.__JumpTime))
			elif key==2:#ist die 1
				if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
					if self.LastStatus==self.GPLAYER_STAT_PLAYING:
						self.__libgplayer.seek("-10")
			elif key==4:#ist die 3
				if self.LastStatus==self.GPLAYER_STAT_PLAYING:
					self.__libgplayer.seek("10")
			elif key==5:#ist die 4
				if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
					if self.LastStatus==self.GPLAYER_STAT_PLAYING:
						self.__libgplayer.seek("-30")
			elif key==7:#ist die 6
				if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
					if self.LastStatus==self.GPLAYER_STAT_PLAYING:
						self.__libgplayer.seek("30")
			elif key==8:#ist die 7
				if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
					if self.LastStatus==self.GPLAYER_STAT_PLAYING:
						self.__libgplayer.seek("-60")
			elif key==10:#ist die 9
				if ArchBox=="aarch64" or ArchBox=="mipsel":#Sprung zurück nicht beim armhf
					if self.LastStatus==self.GPLAYER_STAT_PLAYING:
						self.__libgplayer.seek("60")
			
			self.__HideInfobar(True)
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
			
	def NextTitelPlay(self):
		if self.LastStatus==self.GPLAYER_STAT_EOF:
			if self.__EOFcallback:
				self.__EOFcallback()
			self["List"].selectNext()
		sel = self["List"].getCurrent()
		if sel:#nächsten aus der Liste
			self.__item=sel[0]
			self.PlaySound()
		else:
			if isinstance(self.__item, CStreamItem):#Stream
				self.PlaySound()

	def KeyDown(self):
		if len(self.__itemlist)<2:
			return
		
		if self["List_BG"].getVisible():
			self["List"].selectNext()
		else:
			self["List_BG"].show()
			self["List"].show()
			self["List"].setIndex(self.__lastIndex)

	def KeyUp(self):
		if len(self.__itemlist)<2:
			return
			
		if self["List_BG"].getVisible():
			self["List"].selectPrevious()
		else:
			self["List_BG"].show()
			self["List"].show()
			self["List"].setIndex(self.__lastIndex)

#------------------------------------------------------------

	def __fillWidgetList(self):
		itemlist=self.__itemlist[:]
		if gpconfset.geminiGlobal.sound_random.getValue():
			shuffle(itemlist)

		if len(itemlist)>1:
			mlist=[]
			count=0
			index=0
			for x in itemlist:
				if (isinstance(x,CFileItem) or isinstance(x,CStreamItem)) and x.mediatype.find("music")==0:
					if x==self.__item:
						index=count
					mlist.append((x,str(count+1),x.name))
					count+=1
			self["List"].setList(mlist)
			self["List"].setIndex(index)
			self["List"].enableWrapAround=True
			self["List"].hide()
		
	def __firstStart(self):
		if len(self.__AudioDevices)>1:
			self["IconDevice"].setPixmapNum(1)

		self.__setLCDWidgets("LabelLCDTitle",_("Sound"))
		#self["IconInfo"].hide()

		self.helpList.append((self["actions"], "GActions", [("menu", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("blue", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("yellow", _("Audio Devices"))]))
		self.helpList.append((self["actions"], "GActions", [("green", _("Audio Streams"))]))
		if RIPPERFOUND:
			self.helpList.append((self["actions"], "GActions", [("red", _("Download Streams"))]))
			self.helpList.append((self["actions"], "GActions", [("instantRecord", _("Download Streams"))]))
		self.helpList.append((self["actions"], "GActions", [("info", _("Information"))]))
		self.helpList.append((self["actions"], "GActions", [("playpause", _("Pause / Resume"))]))
		self.helpList.append((self["actions"], "GActions", [("stop", _("Stop"))]))
		self.helpList.append((self["actions"], "GActions", [("historyNext", _("next title"))]))
		self.helpList.append((self["actions"], "GActions", [("right", _("next title"))]))
		self.helpList.append((self["actions"], "GActions", [("historyBack", _("prev title"))]))
		self.helpList.append((self["actions"], "GActions", [("left", _("prev title"))]))
		self.helpList.append((self["actions"], "GActions", [("down", _("List"))]))
		self.helpList.append((self["actions"], "GActions", [("up", _("List"))]))
		if ArchBox=="aarch64" or ArchBox=="mipsel":
			self.helpList.append((self["actions"], "GActions", [("1", _("Jump %s sec.") %10)]))
		self.helpList.append((self["actions"], "GActions", [("3", _("Jump %s sec.") %10)]))
		if ArchBox=="aarch64" or ArchBox=="mipsel":
			self.helpList.append((self["actions"], "GActions", [("4", _("Jump %s sec.") %30)]))
			self.helpList.append((self["actions"], "GActions", [("6", _("Jump %s sec.") %30)]))
			self.helpList.append((self["actions"], "GActions", [("7", _("Jump %s sec.") %60)]))
			self.helpList.append((self["actions"], "GActions", [("9", _("Jump %s sec.") %60)]))
		
		self.defPicture()
		self.StartBackground()
		self.__fillWidgetList()

		if self.__infobar_onstart:
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
		else:
			self.__HideInfobar()
		
		if gpconfset.geminiGlobal.sound_random.getValue() and gpconfset.geminiGlobal.sound_repeat.getValue():
			self["Icon2"].setPixmap(self.__icon2PicShuffleRepeat)
		elif gpconfset.geminiGlobal.sound_random.getValue():
			self["Icon2"].setPixmap(self.__icon2PicShuffle)
		elif gpconfset.geminiGlobal.sound_repeat.getValue():
			self["Icon2"].setPixmap(self.__icon2PicRepeat)
		else:
			self["Icon2"].setPixmap(self.__icon2PicNeutral)

		self.__setVolumeWidgets()
		self.PlaySound()

	def __readConfig(self,ret=False):
		self.__ExternScreen=None
		if ret:
			self.timeout = gpconfset.geminiGlobal.sound_hidetimer.getValue()
			self.__infobar_onstart = gpconfset.geminiGlobal.gbackground_infobar_onstart.getValue()
			self.__showRestTime = gpconfset.geminiGlobal.sound_showresttime.getValue()
			self.__JumpTime = gpconfset.geminiGlobal.sound_jumptime.getValue()
			self.__SoftMute = gpconfset.geminiGlobal.sound_software_mute.getValue()
			
	def __setVolumeWidgets(self):
		self["VolumeMute"].setPixmapNum(self.CurrMute)
		self["VolumeProgress"].setValue(self.CurrVolume)
		self["VolumeLabel"].setText(str(self.CurrVolume))

	def __HideInfobar(self,show=False):
		if self.BGFunction=="loop_movie" or self.BGFunction=="tv_channel":
			self.ShowHideWidgets(show,True)
		else:
			self.ShowHideWidgets(show,False)
				
	def ShowHideWidgets(self,what,full):
		#Log.e("what=%r full=%r" %(what,full))
		if what:#mach sichtbar
			self["Cover_Pic"].show()
			self["Infobar_BG"].show()
			self["Icon0"].show()
			self["Icon1"].show()
			self["Icon2"].show()
			self["IconAudio"].show()
			self["IconDevice"].show()
			self["IconRec"].show()
			self["IconInfo"].show()
			self["Progress"].show()
			self["LabelTitle"].show()
			self["LabelArtist"].show()
			self["LabelInfo"].show()
			self["LabelCount"].show()
			self["LabelClock"].show()
			self["LabelTime"].show()
			self["VolumeMute"].show()
			self["VolumeBG"].show()
			self["VolumeProgress"].master.show()
			self["VolumeLabel"].master.show()
			if self.BGFunction=="slideshow":
				self["SlideShowCount"].show()
			if full==False:
				self["MainPic"].show()
				
			self.show()
		else:
			self["List_BG"].hide()
			self["List"].hide()
			self["Cover_Pic"].hide()
			self["Infobar_BG"].hide()
			self["Icon0"].hide()
			self["Icon1"].hide()
			self["Icon2"].hide()
			self["IconAudio"].hide()
			self["IconDevice"].hide()
			self["IconRec"].hide()
			self["IconInfo"].hide()
			self["Progress"].hide()
			self["LabelTitle"].hide()
			self["LabelArtist"].hide()
			self["LabelInfo"].hide()
			self["LabelCount"].hide()
			self["LabelClock"].hide()
			self["LabelTime"].hide()
			self["VolumeMute"].hide()
			self["VolumeBG"].hide()
			self["VolumeProgress"].master.hide()
			self["VolumeLabel"].master.hide()
			if self.BGFunction!="slideshow":
				self["SlideShowCount"].hide()

			if full:
				self["MainPic"].hide()
				self["LabelCount"].hide()
				self.hide()
			
	def KeyMenu(self):
		menu=[]
		if gpconfset.geminiGlobal.sound_random.getValue():
			menu.append((_("Shuffle") + ": " + _("activated"), "switchRandom_off"))
		else:
			menu.append((_("Shuffle") + ": " + _("deactivated"), "switchRandom_on"))
		if gpconfset.geminiGlobal.sound_repeat.getValue():
			menu.append((_("Repeat") + ": " + _("activated"), "switchRepeat_off"))
		else:
			menu.append((_("Repeat") + ": " + _("deactivated"), "switchRepeat_on"))

		if len(menu):
			menu.append((" ", "----"))
		menu.append((_("Background") + " " + _("Settings"), "backgroundsetting"))
		menu.append((_("Settings"), "settings"))
		skinname="gcomm_player_icon_menu"
		self.__ExternScreen=self.session.openWithCallback(self.__MenuCallback, GeminiCBox, list=menu,  skinname=skinname, custom_animation=searchAnimation(skinname))

	def __MenuCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return
			
		if what[1]=="switchRandom_off":
			gpconfset.geminiGlobal.sound_random.setValue(False)
			if gpconfset.geminiGlobal.sound_repeat.getValue():
				self["Icon2"].setPixmap(self.__icon2PicRepeat)
			else:
				self["Icon2"].setPixmap(self.__icon2PicNeutral)
			self.__fillWidgetList()
		elif what[1]=="switchRandom_on":
			gpconfset.geminiGlobal.sound_random.setValue(True)
			if gpconfset.geminiGlobal.sound_random.getValue() and gpconfset.geminiGlobal.sound_repeat.getValue():
				self["Icon2"].setPixmap(self.__icon2PicShuffleRepeat)
			else:
				self["Icon2"].setPixmap(self.__icon2PicShuffle)
			self.__fillWidgetList()
		elif what[1]=="switchRepeat_off":
			gpconfset.geminiGlobal.sound_repeat.setValue(False)
			if gpconfset.geminiGlobal.sound_random.getValue():
				self["Icon2"].setPixmap(self.__icon2PicShuffle)
			else:
				self["Icon2"].setPixmap(self.__icon2PicNeutral)
		elif what[1]=="switchRepeat_on":
			gpconfset.geminiGlobal.sound_repeat.setValue(True)
			if gpconfset.geminiGlobal.sound_random.getValue() and gpconfset.geminiGlobal.sound_repeat.getValue():
				self["Icon2"].setPixmap(self.__icon2PicShuffleRepeat)
			else:
				self["Icon2"].setPixmap(self.__icon2PicRepeat)
		elif what[1]=="backgroundsetting":
			clist = []
			clist.append(getConfigListEntry(_("function"), gpconfset.geminiGlobal.gbackground_func))
			clist.append(getConfigListEntry(" "))
			clist.append(getConfigListEntry("%s-%s (mp4,mkv)" %(_("Movie"), _("File")), gpconfset.geminiGlobal.gbackground_movie, True, "^.*\.(mp4|mkv)"))
			clist.append(getConfigListEntry("%s-%s (jpg,png)" %(_("Static"), _("Picture")), gpconfset.geminiGlobal.gbackground_staticpic, True, "^.*\.(jpg|jpeg|png)"))
			clist.append(getConfigListEntry(" "))
			clist.append(getConfigListEntry("%s-%s" %(_("Slideshow"),_("Folder")), gpconfset.geminiGlobal.gbackground_slideshow, False))
			clist.append(getConfigListEntry(_("Slideshow Interval (sec.)"), gpconfset.geminiGlobal.gbackground_slidetimer))
			clist.append(getConfigListEntry(_("Slideshow Picture Animation"), gpconfset.geminiGlobal.gbackground_slideshowani))
			clist.append(getConfigListEntry("%s-%s" %(_("Slideshow"),_("Random")), gpconfset.geminiGlobal.gbackground_sliderandom))
			
			self.__ExternScreen=self.session.openWithCallback(self.__settingsCallbackBackground, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Hide Infobar after x seconds"), gpconfset.geminiGlobal.sound_hidetimer))
			clist.append(getConfigListEntry(_("Infobar by player start"), gpconfset.geminiGlobal.gbackground_infobar_onstart))
			clist.append(getConfigListEntry(" "))
			clist.append(getConfigListEntry(_("Show played time"), gpconfset.geminiGlobal.sound_showresttime))
			clist.append(getConfigListEntry(_("Start with systemvolume"), gpconfset.geminiGlobal.sound_systemvolume))
			clist.append(getConfigListEntry(_("Volume step size (%)"), gpconfset.geminiGlobal.sound_volumestep))
			clist.append(getConfigListEntry(_("Keys (<<) as (|<) and (>>) as (>|)"), gpconfset.geminiGlobal.sound_seekasnext))
			clist.append(getConfigListEntry(_("Jump step size 5-300sec."), gpconfset.geminiGlobal.sound_jumptime))
			clist.append(getConfigListEntry(_("Software Mute"), gpconfset.geminiGlobal.sound_software_mute))
			if ArchBox=="aarch64":
				clist.append(getConfigListEntry(_("AC3 Downmix by start"), gpconfset.geminiGlobal.sound_ac3downmixbystart))
			self.__ExternScreen=self.session.openWithCallback(self.__readConfig, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
	
	def __settingsCallbackBackground(self,val=None):
		self.__ExternScreen=None
		self.loadConfigBG(val)
		if val:
			self.StartBackground()

	def CleanWidgets(self):
		self["Progress"].setValue(0)
		self.__setLCDWidgets("Progress",0)
		self["LabelTime"].setText("")
		self.__setLCDWidgets("LabelLCDTime","")
		self["LabelTitle"].setText("")
		self.__setLCDWidgets("LabelLCDTitle","")
		self["LabelArtist"].setText("")
		self.__setLCDWidgets("LabelLCDInfo","")
		self["LabelInfo"].setText("")

	def EventUpdate(self, func):
		#Log.e("func=%d laststate=%d" %(func,self.LastStatus))
		if func==self.GPLAYER_STATUS:
			if self.LastStatus==self.GPLAYER_STAT_PLAYING:
				self["Icon1"].setPixmapNum(0)
			elif self.LastStatus==self.GPLAYER_STAT_PAUSED:
				self["Icon1"].setPixmapNum(1)
			elif self.LastStatus==self.GPLAYER_STAT_STOPPED:
				self["Icon1"].setPixmapNum(2)
			elif self.LastStatus==self.GPLAYER_STAT_SEEKFF:
				self["Icon1"].setPixmapNum(3)
			elif self.LastStatus==self.GPLAYER_STAT_SEEKREV:
				self["Icon1"].setPixmapNum(4)
		elif func==self.GPLAYER_TIME_URL:
			#Log.e("%d %d" %(self.PlayTime,self.TotalTime))
			if self.__showRestTime==False:
				text=getHumanDate(self.TotalTime-self.PlayTime,6)
			else:
				text=getHumanDate(self.PlayTime,6)
			self["Progress"].setValue(self.Percent)
			self.__setLCDWidgets("Progress",self.Percent)
			if self.TotalTime!=self.PlayTime:
				text+="/"+getHumanDate(self.TotalTime,6)
				self["LabelTime"].setText(text)
				self.__setLCDWidgets("LabelLCDTime",text)
			else:
				self["LabelTime"].setText(text)
				self.__setLCDWidgets("LabelLCDTime",text)
		elif func==self.GPLAYER_TITLE:
			self["LabelTitle"].setText("%s: %s" %(_("Title"),self.PlayTitle))
			self.__setLCDWidgets("LabelLCDTitle",self.PlayTitle)
		elif func==self.GPLAYER_ARTIST:
			self["LabelArtist"].setText("%s: %s" %(_("Artist"),self.PlayArtist))
			self.__setLCDWidgets("LabelLCDInfo",self.PlayArtist)
		elif func==self.GPLAYER_ALBUM or func==self.GPLAYER_GENRE or func==self.GPLAYER_BITRATE:
			text=""
			if self.PlayerBitrate!="":
				text="%s: %s  " %(_("BitRate"),self.PlayerBitrate)
			if self.PlayGenre!="":
				text+="%s: %s  " %(_("Genre"),self.PlayGenre)
			if self.PlayAlbum!="":
				text+="%s: %s" %(_("Album"),self.PlayAlbum)
			self["LabelInfo"].setText(text)
		elif func==self.GPLAYER_ERROR:
			if not self.__ExternScreen:
				self.__ExternScreen=self.session.open(GPMessagebox, self.LastError, timeout=5, iserror=True)
				
		elif func==self.GPLAYER_MUTE:
			self.__setVolumeWidgets()
		elif func==self.GPLAYER_VOLUME:
			self.__setVolumeWidgets()

	def __CheckBGAction(self,msg):
		if msg and len(msg)>1 and msg[0]['func']=="BGmusicpic" and msg[1]==True:
			item=msg[0].get('item')
			item.PicLoaded=False
			if self.__item.fullname==item.fullname  and item.dynPicPath and pathExists(item.dynPicPath):
				if self.BGFunction=="cover":
					self.picload.startDecode(item.dynPicPath)
				self.coverload.startDecode(item.dynPicPath)
				#self.__setLCDWidgets("PictureLCD",myLoadPixmap(self.__item.dynPicPath, "/"))

#--------------------------------------Play----------------------------------

	def PlaySound(self):
		self.__StreamURI=None
		self["IconAudio"].setPixmapNum(0)
		if GCOMM_DEBUG:
			Log.e("name='%s' device='%s'" %(self.__item.name, self.__CurrDevice))
		
		if len(self.__itemlist)>1:
			count=self["List"].count()
			if count:
				self.__lastIndex = self["List"].getIndex()
				text = "%d/%d" %(self.__lastIndex+1,count)
				self["LabelCount"].setText(text)
				self.__setLCDWidgets("LabelLCDCount",text)
		
		if isinstance(self.__item, CFileItem):#Normales File
			if self.__libgplayer.start(self.__item.fullname, self.__CurrDevice)==1:#Wenn schon ein Stück läuft
				self.__libgplayer.nextplay()
		elif isinstance(self.__item, CStreamItem):#Stream
			self.__setLCDWidgets("LabelLCDInfo",self.__item.name)
			self["LabelArtist"].setText("%s: %s" %(_("Name"),self.__item.name))
			if RIPPERFOUND:
				self["IconRec"].setPixmapNum(1)

			if len(self.__item.AudioStreams):
				self.SearchCover(self.__item)
				self.__selectStream(0)
				return

			GetResolverFunc=None
			if "Server-ID" in self.__item.metadata:
				importclass=self.__item.metadata["Server-ID"].split("_")[1]
				GetResolverFunc=self.__serverFunctionList.get(importclass)

			if GetResolverFunc:
				result=GetResolverFunc.GetResolver(item=self.__item,callback=self.__getStreamUrls)
				if isinstance(result,CSubStreams):
					self.__item.AudioStreams=[]
					self.__item.AudioStreams.append(result)
					self.__selectStream(0)
			else:
				if len(self.__item.AudioStreams)==0:#CSubStream aus url erstellen
					self.__item.AudioStreams=[]
					stream=CSubStreams()
					stream.url=self.__item.url
					stream.selected=True
					self.__item.AudioStreams.append(stream)
					self.__selectStream(0)

		#Bild suchen
		self.SearchCover(self.__item)
		
	def __getStreamUrls(self,rawdata):
		#Log.e(rawdata)
		if isinstance(rawdata,tuple) and rawdata[0]=="error":
			self.session.open(GPMessagebox, rawdata[1], timeout=5, iserror=True)
		else:
			kwargs=rawdata[0]
			Streams=rawdata[1]
			kwargs.get('item').AudioStreams=Streams[:]
			if len(kwargs.get('item').AudioStreams):
				self.__selectStream(0)
		
	def __selectStream(self, aStreamNumber=None):
		if aStreamNumber==None:
			for x in self.__item.AudioStreams:
				if x.selected:
					aStreamNumber=x.id

		if aStreamNumber!=None and len(self.__item.AudioStreams)>aStreamNumber:
			if len(self.__item.AudioStreams)>1:
				self["IconAudio"].setPixmapNum(1)
			aTrack=self.__item.AudioStreams[aStreamNumber]
			if aTrack.typ=="Playlist":#z.B. bei TuneIn
				gpDownloader().start(aTrack.url, self.__getPlaylistStreamUrls, None)#Playliste holen
			else:
				#Log.e(aTrack.url)
				self.__StreamURI=aTrack.url
				if self.__libgplayer.start(aTrack.url, self.__CurrDevice)==1:
					self.__libgplayer.nextplay()
			if 'Genre' in self.__item.metadata:
				self["LabelInfo"].setText("%s: %s"%(_("Genre"),self.__item.metadata['Genre']))
				
	def __getPlaylistStreamUrls(self,data):
		if data[0]=="error":
			Log.e(data[1])
		else:
			self.__StreamURI=str(data[1])
			if self.__libgplayer.start(self.__StreamURI, self.__CurrDevice)==1:
				self.__libgplayer.nextplay()

	def SearchCover(self,item):
		#Log.e(item.dynPicPath)
		if item.dynPicPath==None and isinstance(item, CFileItem):#Normales File
			md5 = item.getMD5Cache(item.fullname)
			if md5:
				item.dynPicPath=GetGeminiCachdir() + "/sound_" + md5 + ".jpg"
			if len(item.metadata)==0 and item.dynPicPath and not pathExists(item.dynPicPath):
				SearchFolderPics(item)#erst im Ordner suchen
		
		if item.dynPicPath and pathExists(item.dynPicPath):
			self.coverload.startDecode(item.dynPicPath)
			if self.BGFunction=="cover":
				self.picload.startDecode(item.dynPicPath)
		else:
			self["Cover_Pic"].setPixmap(self.NoCoverFound)
			self.__setLCDWidgets("PictureLCD",self.NoCoverFound)
			if self.BGFunction=="cover":
				self.picload.startDecode(self.StaticPic)
			
			#bei dateien und der Browser ist installiert
			if isinstance(item, CFileItem) and item.PicLoaded==False and GBROWSERFOUND:#Bilddaten suchen
				item.PicLoaded=True
				gcommanderthread.add(ThreadItem({'func': "BGmusicpic", 'item': item}, None))
			
			if isinstance(item, CStreamItem): #Nichts gefunden starte Download
				if item.dynPicUrl and item.dynPicPath and not item.PicLoaded:
					#Log.e("start pic download %s to %s" %(item.dynPicUrl,item.dynPicPath))
					gpDownloader().start(item.dynPicUrl,self.__PictureDownloaded,item,item.dynPicPath)
				
	def __PictureDownloaded(self,data):
		if data[0]=="error":
			item=data[2]
			item.PicLoaded=1#Fehler
			Log.e("%s %s" %(item.dynPicUrl, data[1]))
		else:
			item=data[0]
			if pathExists(item.dynPicPath):
				if self.BGFunction=="cover":
					self.picload.startDecode(item.dynPicPath)
				self.coverload.startDecode(item.dynPicPath)
