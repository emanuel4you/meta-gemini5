# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _
from .readTSFiles import CutList

#from Plugins.GP5.geminilocale.gLocale import _
from .GeminiHelpScreens import GeminiCBox, GPSummaryMovie, GeminiSetupSmall, StopEnigmaPlayback, GPMessagebox
from .SmallFileBrowser import SmallFileBrowser
from .GeminiInfoScreen import GeminiInfoScreen
from .GeminiBouquetClass import ServiceTypMenue

from Screens.EpgSelection import EPGSelection
from Screens.Screen import Screen
from Screens.HelpMenu import HelpableScreen
from Components.ActionMap import ActionMap, NumberActionMap
from Components.Label import Label
from Components.Pixmap import Pixmap, MultiPixmap
from Components.AVSwitch import AVSwitch
from Components.Sources.StaticText import StaticText
from Components.Sources.List import List
from Components.ServiceEventTracker import ServiceEventTracker
from Components.Renderer.Label import Label as CompLabel
from Components.Converter.ClockToText import ClockToText
from Components.Converter.RemainingToText import RemainingToText
from Components.Renderer.PositionGauge import PositionGauge
from Components.ProgressBar import ProgressBar
from Tools.BoundFunction import boundFunction
from Tools import Notifications
from Tools.Notifications import RemovePopup

#from Components.ConfigList import ConfigListScreen
from Components.config import config, ConfigSubsection, getConfigListEntry

import Screens.InfoBar
from Tools.ISO639 import LanguageCodes
from Screens.AudioSelection import SUB_FORMATS, GST_SUB_FORMATS, AUDIO_FORMATS

from Screens.InfoBarGenerics import InfoBarAudioSelection, InfoBarServiceErrorPopupSupport, InfoBarGstreamerErrorPopupSupport, InfoBarNotifications, InfoBarSubtitleSupport, InfoBarSeek, InfoBarCueSheetSupport

from enigma import eTimer, eServiceReference, iPlayableService, iServiceInformation, ePicLoad, eEPGCache
try:
    from enigma import eServiceMP3, iSubtitleType_ENUMS as iSt, iGstSubtitleType_ENUMS as iGSt, StringMap
except ImportError:
    eServiceMP3 = None
    iSt = None
    iGSt = None
    StringMap = dict

from time import time as getTime, localtime
from bisect import insort

if GEMININETCAST:
	from Plugins.GP5.gemininetcast.NetcastRec import RecordStreamSetup
	from Plugins.GP5.gemininetcast.netcasttools import *

tmpcutlist=None
def tmpcutlistchanged(self):
	if tmpcutlist and len(tmpcutlist):
		self.cutlist = tmpcutlist
	else:
		self.cutlist = self.source.cutlist or [ ]

#-----------------------------------Player-------------------------

class GeminiMoviePlayer(Screen, InfoBarAudioSelection, InfoBarServiceErrorPopupSupport, InfoBarGstreamerErrorPopupSupport, InfoBarNotifications, InfoBarSubtitleSupport, InfoBarSeek, HelpableScreen, InfoBarCueSheetSupport, StopEnigmaPlayback):
	def __init__(self, session, item=None, itemlist=[], isPlayList=False, EOFcallback=None, forceStop=False, serverFunctionList={}):
		#self.skin = tskin
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__+"_v2"
		
		for x in InfoBarSubtitleSupport, InfoBarAudioSelection, InfoBarServiceErrorPopupSupport, InfoBarGstreamerErrorPopupSupport, InfoBarNotifications, InfoBarSeek, HelpableScreen, InfoBarCueSheetSupport:
			x.__init__(self)
		StopEnigmaPlayback.__init__(self, session, gpconfset.geminiGlobal.movie_stop_plaback.getValue())
		
		#Wenn man Springen ausschalten will
		#del self["CueSheetActions"]
		self.ENABLE_RESUME_SUPPORT = False
		self.ALLOW_SUSPEND = True
		
		# Damit bei nicht TS auch die Gauge-Werte angezeigt werden
		self.downloadCuesheet = self.__readCutlist
		self.uploadCuesheet = self.__UpdateCutlist
		
		self.__org_cutlist_changed = PositionGauge.cutlist_changed
		PositionGauge.cutlist_changed = tmpcutlistchanged
		self.__org_showAfterSeek = InfoBarSeek.showAfterSeek
		InfoBarSeek.showAfterSeek=self.__showAfterSeek

		self["actions"] = ActionMap(["GActions"],
		{
			"instantRecord": self.KeyRec,
			"red": self.KeyRed,
			"green": self.KeyGreen,
			"yellow": self.KeyYellow,
			"stop": self.KeyStop,
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"down": self.KeyDown,
			"up": self.KeyUp,
			"info": self.KeyInfo,
			"menu": self.KeyMenu,
			"blue": self.KeyMenu,
			"ok": self.KeyOk,
			"exit": self.KeyExit
		}, -2)

		self["Cover_BG"] = Label()
		self["Cover_Pic"] = Pixmap()
		self["Icon_Res"] = MultiPixmap()
		self["Icon_Audio"] = MultiPixmap()
		self["Icon_Sub"] = MultiPixmap()
		self["Icon_Menu"] = Pixmap()
		self["Icon_Info"] = Pixmap()
		
		self["ProgressMyEPG"] = ProgressBar()
		
		self["List"] = List()
		self["List"].hide()
		self["List_BG"] = Label()
		self["List_BG"].hide()
		self["LabelVideoPara"] = Label()
		self["LabelVideoInfo"] = Label()
		self["LabelServiceName"] = Label()
		self["LabelServiceTime"] = Label()
		self["LabelClock"] = Label()
		
		self.__EOFcallback=EOFcallback
		self.lastState=self.SEEK_STATE_STOP
		self.__VideoSizeStr=""
		self.__Bitrate=0
		self.timeout=int(config.usage.infobar_timeout.getValue())
		self.__item=item
		self.__itemlist=itemlist
		self.__isPlayList=isPlayList
		self.__cut = None
		self.__ExternScreen=None
		self.ForcesRefType=None
		self.__OnPlayRunning=False
		self.__forceStop=forceStop
		#self.__blockInfos=False
		self.__ServerEpgList=None
		self.__ServerEPGNow=None
		self.__Buffertimer=0
		self.__PlayStarted=False
		self.__serverFunctionList=serverFunctionList
		self.__GetAPIFunc=None

		self.__timer = eTimer()
		self.__timer.callback.append(self.__HideInfobar) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__HideInfobar))
		#Uhr
		self.__poll_timer = eTimer()
		
		
		self.onPlayStateChanged.append(self.__newState)
		
		self.InfobarInstance = None
		if Screens.InfoBar.InfoBar.instance is not None:
			self.InfobarInstance = Screens.InfoBar.InfoBar.instance
		
		#Für Pause
		self.unlockShow=self.__HideInfobar
		
		self.__event_tracker = ServiceEventTracker(screen=self, eventmap={
			iPlayableService.evVideoSizeChanged: self.__evUpdateVideoSize,
			iPlayableService.evVideoProgressiveChanged: self.__evUpdateVideoSize,
			iPlayableService.evVideoFramerateChanged: self.__evUpdateVideoSize,
			eServiceMP3.evUpdatedBitrate: self.__evUpdatedBitrate,
			iPlayableService.evSubtitleListChanged: self.__evUpdatedSubtitle,
			iPlayableService.evAudioListChanged: self.__audioListChanged,
			iPlayableService.evUpdatedInfo: self.__audioListChanged,
			iPlayableService.evUpdatedEventInfo: self.__audioListChanged,
			iPlayableService.evPlay: self._onPlay,
			iPlayableService.evEOF: self._onEOF,
			iPlayableService.evStart: self.__serviceStarted,
			iPlayableService.evCuesheetChanged: self.__foundChangedCuesheet
			#iPlayableService.evBuffering: self.__Buffering,
			#iPlayableService.stateBuffering: self.__stateBuffering
			})
		
		CreateDir(GEMINICACHEDIR + "/tmppic/")
		self.__CacheDir=gpconfset.geminiGlobal.cachedir.getValue()
		if self.__CacheDir=="none":
			self.__CacheDir=GEMINICACHEDIR

		self.onFirstExecBegin.append(self.__firstStart)
		self.onClose.append(self.__onClose)

	#def __Buffering(self):
	#	self.__Buffertimer=0
		
	#def __stateBuffering(self):
	#	Log.e()
		
	def __serviceStarted(self):
		self.__PlayStarted=False#auf True über Bitrate

	def KeyExit(self,force=False):
		if force==False:
			if self["List_BG"].getVisible():
				 self["List_BG"].hide()
				 self["List"].hide()
				 return
				
			if self.shown:
				self.hide()
			else:
				self.KeyStop()
			return

		PositionGauge.cutlist_changed = self.__org_cutlist_changed
		InfoBarSeek.showAfterSeek=self.__org_showAfterSeek
		self.__StopMovie()
		del self.picload
		del self.picload_conn
		pathRemove(GEMINICACHEDIR + "/tmppic/")
		if self.__isPlayList:
			self.close(None)
		else:
			self.close(self.__item)
		cleanModul(__name__,GCOMM_DEBUG)
		
	def createSummary(self):
		return GPSummaryMovie

	def __setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),Pixmap):
				self.session.summary[what].setPixmap(value)
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
		except:
			pass
#----------------------------Callbacks------------------------------------------

	def __onClose(self):
		self.RestartEnigmaService()

	def _onPlay(self):
		self.__evUpdateVideoSize()
		#Name
		name=self.__item.name
		if self.__CutExtension:
			name=cutExtension(self.__item.name)
		self.__SetTitleAndLCD(name)
		#Beschreibung
		if 'Description' in self.__item.metadata:
			self["LabelVideoInfo"].setText(self.__item.metadata['Description'])
			self["LabelVideoInfo"].show()
		#Einmal selber nach Sub-Text schauen
		self.__evUpdatedSubtitle()

	def __jumpToPosition(self, position=None, isok=None):
		if isok:
			self.doSeek(position)

	def __selectNextListEntry(self):
		if self["List"].count()>1:
			self["List"].selectNext()
			sel = self["List"].getCurrent()
			if sel:
				self.__StopMovie()
				self.__item=sel[0]
				self.__PlayMovie()
	
	def _onEOF(self):
		if isinstance(self.__item,CStreamItem) and ('dashManifestUrl' in self.__item.metadata or self.__item.metadata.get('Live')):
			return
		
		if self.__EOFcallback:
			self.__EOFcallback()
			
		if (self.__ExitPlayer and isinstance(self.__item,CFileItem)) or self.__forceStop:
			self.KeyExit(True)
			return
		
		if isinstance(self.__item,CFileItem) or isinstance(self.__item,CStreamItem):
			if gpconfset.geminiGlobal.movie_loop.getValue():
				self.__selectNextListEntry()
			else:
				if self.__ExternScreen==None:
					self.KeyStop()

	def __showAfterSeek(self):
		if self.shown==False:
			self.show()
		if self.timeout:
			self.__timer.start(self.timeout*1000,True)

	def __newState(self,state):
		self.lastState=state

	def __pollTimer(self):
		currtime=int(getTime())
		t = localtime(currtime)
		#Autoreconnect
		#if self.__item.metadata.get("TVG-ID") or self.__item.metadata.get("Live"):
		#	Log.e("%d %r %d" %(self.__Buffertimer, self.__PlayStarted, self.__ReconnectAfter))
		#	self.__Buffertimer+=1
		#	if self.__ReconnectAfter and self.__PlayStarted and self.__Buffertimer>self.__ReconnectAfter:
		#		Log.e("reconnect stream after %d" %self.__ReconnectAfter)
				#ref=self.session.nav.getCurrentlyPlayingServiceReference()
				#self.session.nav.playService(ref,forceRestart=True)
					
		#Seek-Daten
		seek = self.getSeek()
		if seek:
			length=seek.getLength()
			pos=seek.getPlayPosition()
			if length and pos and len(length) and length[0]>=0 and len(pos) and pos[0]>=0:
				#Springen
				if self.__OnPlayRunning==False and len(self.cut_list) and (pos[1]//90000)>0 and (pos[1]//90000)<5:
					self.__OnPlayRunning=True
					last=None
					for (pts, what) in self.cut_list:
						if what == self.CUT_TYPE_LAST:
							last = pts
							break

					if last is not None:
						l = last // 90000
						if l > config.usage.resume_treshold.getValue():
							text=_("Do you want to resume this playback?") + "\n" + (_("Resume position at %s") % ("%d:%02d:%02d" % (l//3600, l%3600//60, l%60)))
							self.session.openWithCallback(boundFunction(self.__jumpToPosition, last), GPMessagebox, text, timeout=7, default=False)
				
				#Zeiten umwandeln
				length_sec=int(length[1]//90000)
				pos_sec=int(pos[1]//90000)
				if self.__ShowEndTime:
					endtime = localtime(currtime + int(length_sec-pos_sec))
				if not self.__ShowPlayedTime:
					pos_sec=length_sec-pos_sec
				
				if length_sec and pos_sec:
					#Log.e("%d %d" %(length_sec,pos_sec))
					if self.__ShowTimeFormat=="sec":
						text="-%d:%02d / %d:%02d" %(pos_sec/60,pos_sec%60,length_sec/60,length_sec%60)
					elif self.__ShowTimeFormat=="min":
						text="%dmin / %dmin" %(pos_sec/60,length_sec/60)
					elif self.__ShowTimeFormat=="hour":
						text = "-%02d:%02d / %02d:%02d" % (int((pos_sec / 60 / 60) % 24), int((pos_sec / 60) % 60), int((length_sec / 60 / 60) % 24), int((length_sec / 60) % 60))
					
					endtext=""
					if self.__ShowEndTime:
						endtext = " %s %02d:%02d" % (_("ends at"),endtime.tm_hour, endtime.tm_min)
					self.__SetTimeAndLCD(text,endtext)
		#Uhr
		self["LabelClock"].setText("%02d:%02d" % (t.tm_hour, t.tm_min))
		service = self.session.nav.getCurrentService()
		info = service and service.info()
		event = info and info.getEvent(0)#1 ist next
		if event and self.shown:#Auch bei Filmen auslesen, wegen TS-Dateien
			EventDesc=event.getExtendedDescription()
			EventName=event.getEventName()
			if EventDesc:
				EventName+=": " + EventDesc
			self["LabelVideoInfo"].setText(EventName)
			if not seek:
				text="%s-%s" %(getHumanDate(event.getBeginTime(),2),getHumanDate(event.getBeginTime()+event.getDuration(),2))
				self.__SetTimeAndLCD(text,"")
		elif isinstance(self.__item, CStreamItem):
			if event:
				#Time
				pos_sec=0
				length_sec=event.getDuration()
				starttime=event.getBeginTime()
				endtime=starttime + length_sec
				if self.__ShowPlayedTime:
					if currtime>=starttime:
						pos_sec = int(currtime-starttime)
						if pos_sec>length_sec:
							pos_sec=length_sec
				else:
					if starttime <= currtime <= endtime:
						pos_sec = int(endtime - currtime)
				if length_sec and pos_sec:
					#Log.e("%d %d" %(length_sec,pos_sec))
					text=""
					if self.__ShowTimeFormat=="sec":
						text="%d:%02d / %d:%02d" %(pos_sec/60,pos_sec%60,length_sec/60,length_sec%60)
					elif self.__ShowTimeFormat=="min":
						text="%dm / %dm" %(pos_sec/60,length_sec/60)
					elif self.__ShowTimeFormat=="hour":
						text = "%02d:%02d / %02d:%02d" % (int((pos_sec / 60 / 60) % 24), int((pos_sec / 60) % 60), int((length_sec / 60 / 60) % 24), int((length_sec / 60) % 60))
				
					endtext=""
					if self.__ShowEndTime:
						t = localtime(currtime + int(endtime - currtime))
						endtext = " %s %02d:%02d" % (_("ends at"),t.tm_hour, t.tm_min)
					self.__SetTimeAndLCD(text, endtext)
			elif self.__item.EnigmaService:
				event = eEPGCache.getInstance().lookupEventTime(eServiceReference(self.__item.EnigmaService), -1, 0)
				if event:
					self.__SetTitleAndLCD(str(event.getEventName()))
					self["LabelVideoInfo"].setText(str(event.getExtendedDescription()))
					self.__SetTimeAndLCD("%s - %s" %(getHumanDate(event.getBeginTime(),2),getHumanDate(event.getBeginTime()+event.getDuration(),2)))
					proz= (currtime - event.getBeginTime()) * 100 // event.getDuration()
					if proz>=0 and proz<=100:
						self["ProgressMyEPG"].setValue(proz)
					else:
						self["ProgressMyEPG"].setValue(0)
				else:
					self["ProgressMyEPG"].setValue(0)

			elif self.__item.metadata.get('Live'):
				self.__SetTimeAndLCD(_("Live"), "")
				
	def __foundChangedCuesheet(self):
		service = self.session.nav.getCurrentService()
		mycut=service and service.cueSheet()
		if mycut:
			for x in mycut.getCutList():
				found=False
				for (pts, what) in self.cut_list:
					if pts==x[0]:
						found=True
						continue
				if not found:
					insort(self.cut_list, x)
			Log.i("add CutFile %d" %len(self.cut_list))
			self.showAfterCuesheetOperation()

	def __evUpdatedBitrate(self):
		try:
			self.__Bitrate=0
			if self.__showBitrate:
				self.__PlayStarted=True
				service = self.session.nav.getCurrentService()
				if service:
					info=service.info()
					if info:
						currBitrate=info.getInfo(iServiceInformation.sTagBitrate)
						if currBitrate>0:
							self.__Bitrate=currBitrate
							text=self.__VideoSizeStr + "  %.2fKbps" %(self.__Bitrate/1024)
							self["LabelVideoPara"].setText(text)
		except:
			pass

	def __audioListChanged(self):
		if self.__item.mediatype=="videobroadcast":
			if len(self.__item.AudioStreams)>1:
				self["Icon_Audio"].setPixmapNum(1)
		else:
			service=self.session.nav.getCurrentService()
			if service:
				audio=service.audioTracks()
				n=audio.getNumberOfTracks() or 0
				if n>1:
					self["Icon_Audio"].setPixmapNum(1)
			
	def __evUpdatedSubtitle(self):
		if self.InfobarInstance:
			subs = self.InfobarInstance.getCurrentServiceSubtitle()
			if subs:
				n = subs.getNumberOfSubtitleTracks() or 0
				if n>=1:#Schon bei einem Anzeigen, wegen Ab oder Zuschalten
					self["Icon_Sub"].setPixmapNum(1)
		
	def __evUpdateVideoSize(self):
		service = self.session.nav.getCurrentService()
		if service is not None:
			info = service.info()
			if info is not None:
				xresol = info.getInfo(iServiceInformation.sVideoWidth)
				yresol = info.getInfo(iServiceInformation.sVideoHeight)
				framerate = info.getInfo(iServiceInformation.sFrameRate)
				progressive = info.getInfo(iServiceInformation.sProgressive)
				if not progressive:
					framerate *= 2
				framerate = (framerate+500)/1000
				if xresol>0 and yresol>0:
					self.__VideoSizeStr="%dx%d%s%d" % (xresol, yresol, 'p' if progressive else 'i', framerate)
					text=self.__VideoSizeStr
					if self.__Bitrate>0:
						text+="  %.2fKbps" %(self.__Bitrate/1024)
					self["LabelVideoPara"].setText(text)

#------------------------Externe-Funktionen----------------------------
	
	def ExtNextMovie(self, item, itemlist=[]):
		if GCOMM_DEBUG:
			Log.e(len(itemlist))
		if self.__ExternScreen:
			self.__ExternScreen.close()
		self.__item=item
		self.__itemlist=itemlist
		self.__FillList()
		self.__PlayMovie()

	def seekTo(self,pos):
		self.doSeek(pos)
		
	def getPosition(self):
		seek = self.getSeek()
		if seek is None:
			return 0
		pos = seek.getPlayPosition()
		if pos[0]:
			return 0
		return pos[1]

	def getLength(self):
		seek = self.getSeek()
		if seek is None:
			return 0
		length = seek.getLength()
		if length[0]:
			return 0
		return length[1]

	def getPlayerState(self):
		if self.lastState==self.SEEK_STATE_STOP:
			return "stop"
		elif self.lastState==self.SEEK_STATE_EOF:
			return "eof"
		elif self.lastState==self.SEEK_STATE_PAUSE:
			return "pause"
		elif self.lastState==self.SEEK_STATE_PLAY:
			return "play"
		return "none"
		
	def getCounterPlayer(self):
		count=self["List"].count()
		if count:
			return "%d/%d" %(self["List"].getIndex()+1,count)
		return "none"
		
	def getPlayerItem(self):
		return self.__item

#----------------------------------------------------------------------

	def KeyLeft(self):
		if self["List_BG"].getVisible():
			self["List"].pageUp()
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
		else:
			if self["List"].count()>1:
				self["List"].selectPrevious()
				sel = self["List"].getCurrent()
				if sel:
					self.__StopMovie()
					self.__item=sel[0]
					self.__PlayMovie()
		
	def KeyRight(self):
		if self["List_BG"].getVisible():
			self["List"].pageDown()
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
		else:
			if self["List"].count()>1:
				self["List"].selectNext()
				sel = self["List"].getCurrent()
				if sel:
					self.__StopMovie()
					self.__item=sel[0]
					self.__PlayMovie()
		
	def KeyOk(self):
		if self.shown:
			if self["List_BG"].getVisible():
				sel = self["List"].getCurrent()
				if sel:
					self.__StopMovie()
					self.__item=sel[0]
					self.__PlayMovie()
			self["List"].hide()
			self["List_BG"].hide()
			self.hide()
			self.__timer.stop()
		else:
			self.show()
			if self.timeout:
				self.__timer.start(self.timeout*1000,True)
	
	def KeyUp(self):
		if self["List_BG"].getVisible()==False:
			if self["List"].count():
				count=0
				index=0
				for x in self["List"].list:
					if self.__item==x[0]:
						index=count
					count+=1
				self["List"].setIndex(index)
				self["List_BG"].show()
				self["List"].show()
		else:
			self["List"].selectPrevious()
		
		if self.shown==False:
			self.show()
		if self.timeout:
			self.__timer.start(self.timeout*1000,True)
			
	def KeyDown(self):
		if self["List_BG"].getVisible()==False:
			if self["List"].count():
				count=0
				for x in self["List"].list:
					if self.__item==x[0]:
						self["List"].setIndex(count)
						break
					count+=1
				self["List_BG"].show()
				self["List"].show()
		else:
			self["List"].selectNext()

		if self.shown==False:
			self.show()
		if self.timeout:
			self.__timer.start(self.timeout*1000,True)
			
#------------------------Info-Stop-------------------------------

	def KeyInfo(self,showInfoscreen=False):
		if isinstance(self.__item, CStreamItem) and self.__item.EnigmaService and not showInfoscreen:
			EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(self.__item.EnigmaService)
			if EventID:#EPG anzeigen
				self.__ExternScreen=self.session.openWithCallback(self.__MediaInfoExit, EPGSelection, eServiceReference(self.__item.EnigmaService))
				return
		self.__ExternScreen=self.session.openWithCallback(self.__MediaInfoExit, GeminiInfoScreen, self.__item, self.__itemlist, canPlay=True)

	def __MediaInfoExit(self,val=None):
		self.__ExternScreen=None
		if val and isinstance(val, CStreamItem) and hasattr(val,"playnow") and val.playnow:
			val.playnow=False
			count=0
			for x in self["List"].list:
				if val==x[0]:
					self.__item=x[0]
					self["List"].setIndex(count)
					break
				count+=1
			self.__PlayMovie()
		
	def KeyStop(self):
		if config.usage.on_movie_stop.getValue()=="ask":
			menu = [(_("Yes"), "quit"),(_("No, but play video again"), "playAgain")]
			menu.append((_("No, but restart from begin"), "restart"))
			if self["List"].count()>1:
				menu.append((_("No, play next video"), "nextvideo"))
			skinname="gcomm_player_stop"
			self.__ExternScreen=self.session.openWithCallback(self.__MenuStopCallback, GeminiCBox, list=menu, text=_("Stop playing this movie?"), iconPic=myLoadPixmap("question.svg", GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))
		else:
			self.KeyExit(True)

#------------------------Red-Video-------------------------------

	def KeyRed(self):
		menu=[]
		index=0
		if isinstance(self.__item, CStreamItem):
			if len(self.__item.VideoStreams)>1:
				for x in self.__item.VideoStreams:
					if x.selected:
						index=x.id
					menu.append((x.Description(),x))
				
		if len(menu):
			skinname="gcomm_player_icon_res"
			self.__ExternScreen=self.session.openWithCallback(self.__RedCallback, GeminiCBox, list=menu, text="%s-%s" %(_("Video"),_("Streams")), BorderColor="red", SelectionPicture="cursor_red.svg", iconPic=myLoadPixmap("res_red.svg", GCOMM_IMAGES), extraExit="red", skinname=skinname, setIndex=index, custom_animation=searchAnimation(skinname))
			
	def __RedCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return
			
		track = what[1]
		Log.i("change Video-Stream id=%s" %track.id)
		self.__selectStream(vStreamNumber=track.id)

#------------------------Green-Audio------------------------------

	def KeyGreen(self):
		menu=[]
		index=0
		if isinstance(self.__item, CStreamItem):
			if len(self.__item.AudioStreams)>1:
				for x in self.__item.AudioStreams:
					text="%s %02d %s (%s)" %(("* " if (x.selected) else ""),x.id+1, x.codec, x.quality)
					if x.selected:
						index=x.id
					menu.append((text,x))
		else:
			self.__item.AudioStreams=[]
			service=self.session.nav.getCurrentService()
			if service:
				audio=service.audioTracks()
				if audio:
					n = audio.getNumberOfTracks() or 0
					playing_idx = audio.getCurrentTrack()
					for idx in range(n):
						trackinfo = audio.getTrackInfo(idx)
						s_number = str(idx + 1)
						s_codec = AUDIO_FORMATS[trackinfo.getType()][1]
						s_description = trackinfo.getDescription() or ""
						s_language = ""
						cnt = 0
						for lang in trackinfo.getLanguage().split('/'):
							if cnt:
								s_language += ' / '
							if lang in LanguageCodes:
								s_language += _(LanguageCodes[lang][0])
							elif lang == "und":
								_("<unknown>")
							else:
								s_language += lang
							cnt += 1
						audioser=CSubStreams(idx)
						audioser.info=trackinfo
						audioser.language = s_language
						audioser.codec = s_codec
						audioser.info = s_description
						self.__item.AudioStreams.append(audioser)
						
					if len(self.__item.AudioStreams)>1:
						self["Icon_Audio"].setPixmapNum(1)
						for x in self.__item.AudioStreams:
							text="%s %s  %s (%s)" %(("* " if (x.id==playing_idx) else ""),x.id,x.language,x.info or x.codec)
							if x.id==playing_idx:
								index=x.id
							menu.append((text,x))
			
		if len(menu):
			skinname="gcomm_player_icon_audio"
			self.__ExternScreen=self.session.openWithCallback(self.__GreenCallback, GeminiCBox, list=menu, text="%s-%s" %(_("Audio"),_("Streams")), BorderColor="green", SelectionPicture="cursor_green.svg", iconPic=myLoadPixmap("audio_green.svg", GCOMM_IMAGES), extraExit="green", skinname=skinname, setIndex=index, custom_animation=searchAnimation(skinname))
			
	def __GreenCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return

		track = what[1]
		
		if isinstance(self.__item, CStreamItem) and self.__item.mediatype=="videobroadcast":
			Log.i("change Audio-Stream id=%s" %track.id)
			self.__selectStream(aStreamNumber=track.id)
		else:
			service = self.session.nav.getCurrentService()
			if service:
				audioTracks = service.audioTracks()
				if audioTracks:
					if audioTracks.getNumberOfTracks() > track.id:
						Log.i("change Audio-Stream id=%s" %track.id)
						audioTracks.selectTrack(track.id)

#------------------------Yellow-SubText-------------------------------

	def KeyYellow(self):
		menu=[]
		index=0
		
		if isinstance(self.__item, CStreamItem):
			if len(self.__item.SubTextStreams):
				#playing_idx=self.InfobarInstance.selected_subtitle
				for x in self.__item.SubTextStreams:
					text="%s %s  %s (%s)" %(("* " if (x.selected) else ""),x.id,x.language,x.codec)
					if x.selected:
						index=x.id
					menu.append((text,x))
		else:
			if self.InfobarInstance:
				self.__item.SubTextStreams=[]
				SubSelect=self.InfobarInstance.selected_subtitle
				enable=self.InfobarInstance.subtitles_enabled
				service = self.session.nav.getCurrentService()
				if service:
					subs=service.subtitleTracks()
					if subs:
						n=subs.getNumberOfSubtitleTracks() or 0
						for idx in range(n):
							trackinfo = subs.getSubtitleTrackInfo(idx)
							s_number = str(idx + 1)
							s_codec = "?"
							#Sprache
							s_language = _("unknown")
							lang = trackinfo.getLanguage()
							if lang != "und":
								if lang in LanguageCodes:
									s_language = _(LanguageCodes[lang][0])
								else:
									s_language = lang
							#Codes
							if trackinfo.getType() == iSt.GST:
								s_codec = GST_SUB_FORMATS[trackinfo.getGstSubtype()][1]
							else:
								s_codec = SUB_FORMATS[trackinfo.getType()][1]
							
							subser=CSubStreams(idx)
							subser.info = trackinfo
							subser.language = s_language
							subser.codec = s_codec
							if SubSelect==idx and enable:
								subser.selected=True
							#Log.e("%d %s" %(idx,trackinfo))
							self.__item.SubTextStreams.append(subser)
						
				if len(self.__item.SubTextStreams):
					for x in self.__item.SubTextStreams:
						text="%s %s  %s (%s)" %(("* " if (x.selected) else ""),x.id,x.language,x.codec)
						if x.selected:
							index=x.id
						menu.append((text,x))

		if len(menu):
			skinname="gcomm_player_icon_sub"
			self.__ExternScreen=self.session.openWithCallback(self.__YellowCallback, GeminiCBox, list=menu, text=_("Subtitles"), BorderColor="yellow", SelectionPicture="cursor_yellow.svg", iconPic=myLoadPixmap("sub_yellow.svg", GCOMM_IMAGES), extraExit="yellow", skinname=skinname, setIndex=index, custom_animation=searchAnimation(skinname))
				
	def __YellowCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return
		
		new_sub = what[1]
		if self.InfobarInstance:
			if new_sub.selected:
				Log.i("sub disable")
				self.InfobarInstance.subtitles_enabled = False
				new_sub.selected=False
			else:
				for x in self.__item.SubTextStreams:
					if new_sub.id==x.id:
						Log.i("change Subtext id=%s" %x.id)
						self.InfobarInstance.selected_subtitle = x.id
						self.InfobarInstance.subtitles_enabled = True
						x.selected=True
					else:
						x.selected=False
		
		#playing_idx = self.InfobarInstance.selected_subtitle
		#if self.InfobarInstance.subtitles_enabled and new_sub.id == playing_idx:
		#	Log.i("sub disable")
		#	self.InfobarInstance.subtitles_enabled = False
		#else:
		#	Log.i("change Subtext id=%s" %new_sub.id)
		#	self.InfobarInstance.selected_subtitle = new_sub.id
		#	self.InfobarInstance.subtitles_enabled = True
		self.__HideInfobar()

#------------------------Blue-Menu-------------------------------

	def KeyMenu(self):
		menu=[]
		if isinstance(self.__item,CStreamItem):
			menu.append((_("Reconnect"),"restart"))
			if self.__item.mediatype.startswith("videobroadcast"):
				if self.__GetAPIFunc and hasattr(self.__GetAPIFunc,"SearchNextVideo"):
					menu.append((_("Search related videos"),"nextvideos",self.__GetAPIFunc))
				#if "Server-ID" in self.__item.metadata:
				#	try:
				#		GetAPIFunc=self.__serverFunctionList.get(self.__item.metadata["Server-ID"].split("_")[1])
				#		if GetAPIFunc and hasattr(GetAPIFunc,"SearchNextVideo"):
				#			menu.append((_("Search related videos"),"nextvideos",GetAPIFunc))
				#	except:
				#		Log.e("importclass")
				menu.append((_("Show Streaminfos"),"showstreaminfos"))
				if self.__item.EnigmaService:
					try:
						reftyp = GetServicetype(CreateNeutralRef(self.__item.EnigmaService)[0])
						if not reftyp:
							reftyp = int(self.__item.EnigmaService.split(":", 1)[0])
					except:
						reftyp = 1
					ServiceTypMenue(menu, reftyp, self.__item, _("Set Servicetype"))
		
		if isinstance(self.__item,CFileItem) or isinstance(self.__item,CStreamItem):
			if gpconfset.geminiGlobal.movie_loop.getValue():
				menu.append(("%s (%s)" %(_("Autotart next video"),_("is on")),"autostart_off"))
			else:
				menu.append(("%s (%s)" %(_("Autotart next video"),_("is off")),"autostart_on"))
		
		if len(menu):
			menu.append((" ", "----"))
		menu.append((_("Settings"), "settings"))
		skinname="gcomm_player_icon_menu"
		self.__ExternScreen=self.session.openWithCallback(self.__MenuStopCallback, GeminiCBox, list=menu, BorderColor="blue", SelectionPicture="cursor_blue.svg", iconPic=myLoadPixmap("menu_blue.svg", GCOMM_IMAGES), extraExit="blue", skinname=skinname, custom_animation=searchAnimation(skinname))
		
	def __MenuStopCallback(self, what=None):
		self.__ExternScreen=None
		if what is None:
			return
			
		if what[1]=="quit":
			self.KeyExit(True)
		elif what[1]=="nextvideo":
			self.__selectNextListEntry()
		elif what[1]=="restart":
			ref=self.session.nav.getCurrentlyPlayingServiceReference()
			self.session.nav.playService(ref,forceRestart=True)
		elif what[1]=="newservicetyp":
			item=what[2]
			reftyp=what[3]
			SetServicetype(CreateNeutralRef(item.EnigmaService)[0],reftyp)
			self.__PlayMovie()
		elif what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Show Bitrate"), gpconfset.geminiGlobal.movie_showbitrate))
			clist.append(getConfigListEntry(_("Show played time"), gpconfset.geminiGlobal.movie_showresttime))
			clist.append(getConfigListEntry(_("Show times in..."), gpconfset.geminiGlobal.movie_showtimes))
			clist.append(getConfigListEntry("%s (%s)" %(_("Show list counter"),_("Restart player")), gpconfset.geminiGlobal.movie_showlistcounter))
			clist.append(getConfigListEntry(_("Show end time"), gpconfset.geminiGlobal.movie_endtime))
			clist.append(getConfigListEntry(_("Cut extensions"), gpconfset.geminiGlobal.movie_cutextension))
			clist.append(getConfigListEntry(_("Show title only at ts-files"), gpconfset.geminiGlobal.onlyTitlebyTS))
			clist.append(getConfigListEntry(" "))
			clist.append(getConfigListEntry(_("Start on first marker"), gpconfset.geminiGlobal.movie_startfirstmark))
			clist.append(getConfigListEntry(_("Stop current Service"), gpconfset.geminiGlobal.movie_stop_plaback))
			clist.append(getConfigListEntry(_("Exit player after playback a Movie"), gpconfset.geminiGlobal.movie_stopimmediately))
			#clist.append(getConfigListEntry(_("Reconnect stream after x sec."), gpconfset.geminiGlobal.movie_reconnect_after))
			self.__ExternScreen=self.session.openWithCallback(self.__readConfig, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="autostart_off":
			gpconfset.geminiGlobal.movie_loop.setValue(False)
		elif what[1]=="autostart_on":
			gpconfset.geminiGlobal.movie_loop.setValue(True)
		elif what[1]=="showstreaminfos":
			self.KeyInfo(showInfoscreen=True)
		elif what[1]=="nextvideos":
			what[2].SearchNextVideo(self.__item,self.__gotURL)

#------------------------Aufnahme--------------------------------

	def KeyRec(self):
		if GEMININETCAST and isinstance(self.__item,CStreamItem):
			if self.__item.upnpItem:
				self.__ExternScreen=self.session.open(GPMessagebox, "%s Upnp" %_("No support for"), timeout=5, iserror=True)
				return
			from Plugins.GP5.gemininetcast.NetcastRec import RecordStreamSetup
			self.__ExternScreen=self.session.openWithCallback(self.__BackRecord, RecordStreamSetup, self.__item, custom_animation=searchAnimation("gcomm_setup_screen"))
			
	def __BackRecord(self):
		self.__ExternScreen=None

	def lockShow(self):
		if self.execing:
			#def _onPause(self):
			if self.shown==False:
				self.show()
			self.__timer.stop()
		
	def __HideInfobar(self):
		if self.execing:
			#if self["List_BG"].getVisible():
			self["List_BG"].hide()
			self["List"].hide()

			if self.shown:
				self.hide()
			
	def __readConfig(self,ret=False):
		self.__ExternScreen=None
		if ret:
			self.__showBitrate=gpconfset.geminiGlobal.movie_showbitrate.getValue()
			self.__ShowListCounter=gpconfset.geminiGlobal.movie_showlistcounter.getValue()
			self.__ShowAfterJump=config.usage.show_infobar_on_skip.getValue()
			self.__ShowPlayedTime=gpconfset.geminiGlobal.movie_showresttime.getValue()
			self.__ShowTimeFormat=gpconfset.geminiGlobal.movie_showtimes.getValue()
			self.__CutExtension=gpconfset.geminiGlobal.movie_cutextension.getValue()
			self.__ShowEndTime=gpconfset.geminiGlobal.movie_endtime.getValue()
			self.__ExitPlayer=gpconfset.geminiGlobal.movie_stopimmediately.getValue()
			#self.__ForceVP9=gpconfset.geminiGlobal.movie_forceVP9.getValue()
			self.__ReconnectAfter=gpconfset.geminiGlobal.movie_reconnect_after.getValue()
			if not self.__showBitrate:
				self["LabelVideoPara"].setText(self.__VideoSizeStr)

	def __firstStart(self):
		self.__SetTitleAndLCD(_("Video-Player"))
		self.__readConfig(True)
		self.__poll_timer.callback.append(self.__pollTimer) if hasattr(self.__poll_timer, 'callback') else setattr(self, '_tconn', self.__poll_timer.timeout.connect(self.__pollTimer))
		self.__poll_timer.start(1000)
		self.__pollTimer()
		
		self.helpList=[]
		self.helpList.append((self["actions"], "GActions", [("red", _("Video Streams"))]))
		self.helpList.append((self["actions"], "GActions", [("green", _("Audio Streams"))]))
		self.helpList.append((self["actions"], "GActions", [("yellow", _("Subtitles"))]))
		self.helpList.append((self["actions"], "GActions", [("blue", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("menu", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("info", _("Information"))]))
		self.helpList.append((self["actions"], "GActions", [("playpause", _("Pause / Resume"))]))
		self.helpList.append((self["actions"], "GActions", [("down", _("List"))]))
		self.helpList.append((self["actions"], "GActions", [("up", _("List"))]))
		self.helpList.append((self["actions"], "GActions", [("right", _("next movie"))]))
		if GEMININETCAST:
			self.helpList.append((self["actions"], "GActions", [("instantRecord", _("Download Streams"))]))
		
		sc = AVSwitch().getFramebufferScale()
		self.picload = ePicLoad()
		self.picload_conn = self.picload.PictureData.connect(self.__paintPicture)
		self.picload.setParameters(self["Cover_Pic"].instance.size(),eSize(sc[0],sc[1]),False,0,0xff000000)
		
		if self.timeout:
			self.__timer.start(self.timeout*1000,True)
		else:
			self.hide()
		self.__FillList()
		self.__PlayMovie()

	def __FillList(self):
		if len(self.__itemlist)>1:
			mlist=[]
			count=0
			index=0
			for x in self.__itemlist:
				if isinstance(x,CFileItem) or isinstance(x,CStreamItem):
					if x.mediatype and (x.mediatype=="movie" or x.mediatype.startswith("videobroadcast")):
						if x==self.__item:
							index=count
						name=x.name
						if isinstance(x,CFileItem):
							if x.ext=="ts":
								smalltsname=x.metadata.get("SmallTSName")
								if smalltsname:
									name=smalltsname
								else:
									name=CreateTSName(x)
								x.name=name
							if self.__CutExtension:
								name=cutExtension(x.name)
						if self.__ShowListCounter:
							mlist.append((x,"%03d  %s" %(count+1,name)))
						else:
							mlist.append((x,name))
						count+=1
			self["List"].setList(mlist)
			self["List"].setIndex(index)
			self["List"].enableWrapAround=True
			
		self["List_BG"].hide()
		self["List"].hide()
		
	def __SetTitleAndLCD(self,text=""):
		self["LabelServiceName"].setText(text)
		self.__setLCDWidgets("LabelLCDTitle",text)
		
	def __SetTimeAndLCD(self,text="",endtext=""):
		self["LabelServiceTime"].setText(text+endtext)
		self.__setLCDWidgets("LabelLCDTime",text)
	
	def __PlayMovie(self):
		self["LabelVideoInfo"].setText("")
		self.__SetTitleAndLCD()
		self.__SetTimeAndLCD()
		self["Icon_Sub"].setPixmapNum(0)
		self["Icon_Audio"].setPixmapNum(0)
		self["Icon_Res"].setPixmapNum(0)
		self.__OnPlayRunning=False
		self.__ServerEpgList=None
		self.__ServerEPGNow=None
		#File
		if isinstance(self.__item, CFileItem):
			#name=self.__item.name
			if self.__item.ext=="ts":
				ref = eServiceReference(eServiceReference.idDVB,0,self.__item.fullname)
				smalltsname=self.__item.metadata.get("SmallTSName")
				if smalltsname:
					ref.setName(smalltsname)
				else:
					ref.setName(CreateTSName(self.__item))
				
			elif self.__item.ext=="m2ts" or self.__item.ext=="mts":
				ref = eServiceReference(eServiceReference.idM2TS,0,self.__item.fullname)
				ref.setName(self.__item.name)
			elif self.__item.ext=="iso":
				ref = eServiceReference(eServiceReference.idDVD,0,self.__item.fullname)
				ref.setName(self.__item.name)
			else:
				ref = eServiceReference(eServiceReference.idGST,0,self.__item.fullname)
				ref.setName(self.__item.name)

			ref.setPath(self.__item.fullname)
			if self.ForcesRefType:
				ref.type=self.ForcesRefType
			self.session.nav.playService(ref)
			#Infos bei Dateien einlesen
			getMovieSoundInfoData(self.__item, read_help_files=True, use_ffmpeg=False)
		#Stream
		elif isinstance(self.__item, CStreamItem):
			ref=None
			headers={}
			attachUrl=None
			ServerMetadata={}
			ServerID=self.__item.metadata.get("Server-ID")
			if ServerID:
				ncServer=NETCASTSERVER.get(ServerID)
				if ncServer:
					ServerMetadata=ncServer.metadata
					if 'UserAgent' in ServerMetadata:
						headers={"User-Agent":ServerMetadata['UserAgent']}
					if 'AttachURL' in ServerMetadata:
						attachUrl=ServerMetadata['AttachURL']
			
			if len(self.__item.VideoStreams)>1:
				self["Icon_Res"].setPixmapNum(1)
			if len(self.__item.AudioStreams)>1:
				self["Icon_Audio"].setPixmapNum(1)
				
			#Log.e(self.__item.EnigmaService)
			#Log.e(self.__item)
			#Log.e(self.__item.mediatype)
			#Log.e(self.__item.metadata)
			#Log.e(self.__item.url)
			#Log.e(len(self.__item.VideoStreams))
			
			if self.__item.EnigmaService and self.__item.upnpItem:#Upnp
				ref=eServiceReference(self.__item.EnigmaService)
				
			self.__GetAPIFunc=None
			if "Server-ID" in self.__item.metadata:
				try:
					importclass=self.__item.metadata["Server-ID"].split("_")[1]
					self.__GetAPIFunc=self.__serverFunctionList.get(importclass)
					if len(self.__itemlist)==1 and self.__GetAPIFunc and hasattr(self.__GetAPIFunc,"SearchNextVideo"):
						self.__GetAPIFunc.SearchNextVideo(self.__item,self.__gotURL)
				except:
					Log.e("importclass")
			#HLS erkannt
			if 'dashManifestUrl' in self.__item.metadata:
				url=self.__item.metadata['dashManifestUrl']
				if ArchBox=="aarch64":
					if self.__GetAPIFunc:
						result=self.__GetAPIFunc.GetResolver(self.__item,self.__gotURL)
						if isinstance(result,str) and len(result):#Nur URL ermitteln
							url=result
					#Vllt anderer Servictyp
					if 'TVServiceType' in ServerMetadata:
						streamtyp=ServerMetadata['TVServiceType']
						ref=eServiceReference(streamtyp,0,url)
					if GEMININETCAST:
						streamtyp=GetServicetype(CreateNeutralRef(self.__item.EnigmaService)[0]) or eServiceReference.idGST
						ref=eServiceReference(streamtyp,0,url)
					else:
						ref=eServiceReference(eServiceReference.idStream,0,url)
				else:#bei alten Boxen m3u8 parsen
					if len(self.__item.VideoStreams):
						self.__selectStream(0,0)
					else:
						self.__SetTitleAndLCD(_("Please wait, search videostreams"))
						kwargs={'url': url,'headers': headers}
						gcommthread.add(ThreadItem(kwargs,self.__gotURL,simpleUrllibDownload))
			#Stream
			elif self.__item.mediatype=="videobroadcast":
				if len(self.__item.VideoStreams):
					self.__CheckPictureDesc()
					self.__selectStream(0,0)
					return
				url=None

				if self.__GetAPIFunc:
					result=self.__GetAPIFunc.GetResolver(self.__item,self.__gotURL)
					if isinstance(result,str) and len(result):#Nur URL ermitteln
						url=result
					elif isinstance(result,dict) and len(result):#url und UserAgent
						url=result.get('url')
						useragent=result.get("useragent")
						if useragent:
							headers={"User-Agent":useragent}
					else:
						text=_("Please wait, search videostreams")
						self.__SetTitleAndLCD(text)
						Notifications.AddNotificationWithID(GCOMM_NOTIFICATIONID, MessageBox, text, type = MessageBox.TYPE_INFO, timeout=50)
				else:
					url=self.__item.url
					if attachUrl:
						url+=attachUrl
				#ServiceTyp erstellen
				streamtyp=eServiceReference.idGST
				if 'TVServiceType' in ServerMetadata:
					streamtyp=ServerMetadata['TVServiceType']
				if GEMININETCAST:
					streamtyp=GetServicetype(CreateNeutralRef(self.__item.EnigmaService)[0]) or eServiceReference.idGST
				#url erstellen
				if url:
					ref=eServiceReference(streamtyp,0,url)

			if ref:
				if self.ForcesRefType:
					ref.type=self.ForcesRefType
				ref.setName(self.__item.name)
				if 'UserAgent' in ServerMetadata:
					ref.setUserAgent(ServerMetadata['UserAgent'])
				self.session.nav.playService(ref)

		self.__CheckPictureDesc()

	def __gotURL(self,rawdata):
		#Log.e(rawdata)
		#self["actions"].setEnabled(True)
		#Error
		if isinstance(rawdata,tuple) and rawdata[0]=="error":
			RemovePopup(GCOMM_NOTIFICATIONID)
			self.__SetTitleAndLCD(rawdata[1])
			return
		#CStreamItem
		if isinstance(rawdata,tuple) and rawdata[0]=="ok" and isinstance(rawdata[1],CStreamItem):
			RemovePopup(GCOMM_NOTIFICATIONID)
			self.__item.metadata['Chapters']=rawdata[1].metadata.get('Chapters',[])
			if 'dashManifestUrl' in rawdata[1].metadata:
				url=rawdata[1].metadata['dashManifestUrl']
				ref=eServiceReference(eServiceReference.idStream,0,url)
				if 'UserAgent' in rawdata[1].metadata:
					ref.setUserAgent(rawdata[1].metadata['UserAgent'])
				self.session.nav.playService(ref)
			else:
				#Nur die SubStream übernehmen
				self.__item.metadata['UserAgent']=rawdata[1].metadata.get('UserAgent')
				self.__item.VideoStreams=rawdata[1].VideoStreams[:]
				self.__item.AudioStreams=rawdata[1].AudioStreams[:]
				self.__selectStream(0,0)
			self.__timer.start(1000,True)
		#Ähnliche Filme
		elif isinstance(rawdata,tuple) and rawdata[0]=="ok" and isinstance(rawdata[1],list):
			#Log.e("len=%d" %len(rawdata[1]))
			self.__itemlist = rawdata[1]
			self.__itemlist.insert(0,self.__item)
			self.__FillList()
		else:#Wegen der alten Boxen die kein HLS können
			from gcommplaylist import ParseHLSPlaylist
			Streams=ParseHLSPlaylist(rawdata[1], self.__item.url)
			if len(Streams)==1:#Wenn nur ein Stream, schauen ob das auch wieder eine Playliste ist
				if getUrlExtension(Streams[0].url)==".m3u8":
					m3u8daten=simpleDownloadnoThread(Streams[0].url)
					if m3u8daten:
						Streams=ParseHLSPlaylist(m3u8daten, Streams[0].url)
			
			if len(Streams):
				self.__item.VideoStreams=Streams[:]
				self.__selectStream(0,0)
				self.__timer.start(1000,True)
			
		if len(self.__item.VideoStreams)>1:
			self["Icon_Res"].setPixmapNum(1)
		if len(self.__item.AudioStreams)>1:
			self["Icon_Audio"].setPixmapNum(1)
			
		self.__CheckPictureDesc()

	def __selectStream(self, vStreamNumber=None, aStreamNumber=None):
		if GCOMM_DEBUG:
			Log.e("selVideoST=%r lenVideoST=%d selAudioST=%r lenAudioST=%d" %(vStreamNumber,len(self.__item.VideoStreams),aStreamNumber,len(self.__item.AudioStreams)))
		for x in self.__item.VideoStreams:
			if vStreamNumber==None and x.selected:#Wenn nur Audio geändert wird aktuellen vTrack suchen
				vStreamNumber=x.id
			x.selected=False
		for x in self.__item.AudioStreams:
			if aStreamNumber==None and x.selected:#Wenn nur Video geändert wird aktuellen aTrack suchen
				aStreamNumber=x.id
			x.selected=False
		
		vTrack=None
		ref=None
		#Video-Streams
		if (vStreamNumber!=None and len(self.__item.VideoStreams)>vStreamNumber):
			vTrack=self.__item.VideoStreams[vStreamNumber]
			vTrack.selected=True
			
			if vTrack.proxyfunc:#Wenn die SubStream-URL nochmal geändert werden muss
				if not hasattr(vTrack,"validtime"):
					vTrack.validtime=0
				if vTrack.validtime<time.time() and self.__GetAPIFunc and hasattr(self.__GetAPIFunc,vTrack.proxyfunc):
					error=self.__GetAPIFunc.ProxyFunc(vTrack,self.__item.metadata)#no thread
					if error:
						Notifications.AddNotificationWithID(GCOMM_NOTIFICATIONID+"1", MessageBox, error, type = MessageBox.TYPE_ERROR, timeout=5)
						return
					
				if vTrack.hlsurl:
					ref=eServiceReference(eServiceReference.idStream,0,vTrack.hlsurl)
				elif vTrack.url:
					ref=eServiceReference(eServiceReference.idGST,0,vTrack.url)
				if vTrack.useragent:
					ref.setUserAgent(vTrack.useragent)
				if vTrack.headers:
					ref.setTransportHeaders(StringMap(vTrack.headers))#StringMap({"WPS" : ""})
			else:
				ref=eServiceReference(eServiceReference.idGST,0,vTrack.url)
			if ref and self.ForcesRefType:
				ref.type=self.ForcesRefType
			#Audio-Streams
			if ref:
				if aStreamNumber!=None and len(self.__item.AudioStreams)>aStreamNumber:
					aTrack=self.__item.AudioStreams[aStreamNumber]
					aTrack.selected=True
					ref.setSuburi(aTrack.url)
				#Licens
				if len(self.__item.LicensStreams):
					ref.setSuburi(self.__item.LicensStreams[0].url)
				#UserAgent
				UserAgent=self.__item.metadata.get('UserAgent')
				if UserAgent:
					ref.setUserAgent(UserAgent)

				ref.setName(self.__item.name)
				self.session.nav.playService(ref,forceRestart=True)

#-----------------------------Bild---------------------------------

	def __paintPicture(self, picInfo=""):
		ptr = self.picload.getData()
		if ptr != None:
			self.__setLCDWidgets("PictureLCD",ptr)
			self["Cover_Pic"].setPixmap(ptr)
			self["Cover_Pic"].show()
			self["Cover_BG"].show()

	def __CheckPictureDesc(self):
		if self.__item.dynPicPath and pathExists(self.__item.dynPicPath):
			self.picload.startDecode(self.__item.dynPicPath)
		elif self.__item.staticCover:
			coverpic=myLoadPixmap(self.__item.staticCover, GCOMM_IMAGES)
			self["Cover_Pic"].setPixmap(coverpic)
			self.__setLCDWidgets("PictureLCD",coverpic)
			
			if self.__item.dynPicPath and self.__item.dynPicUrl:
				if not self.__item.PicLoaded:
					if GCOMM_DEBUG:
						Log.e("download Pic %s %s" %(self.__item.dynPicUrl,self.__item.dynPicPath))
					gpDownloader().start(self.__item.dynPicUrl,self.__PictureDownloaded,self.__item,self.__item.dynPicPath)

	def __PictureDownloaded(self,data):
		if data[0]=="error":
			item=data[2]
			item.PicLoaded=True
			#Log.e("%s %s" %(item.dynPicUrl, data[1]))
		else:
			item=data[0]
			filename=data[1]
			item.PicLoaded=True
			if pathExists(filename):
				self.picload.startDecode(item.dynPicPath)

#-----------------------------Cutlist---------------------------------

	def __readCutlist(self):
		if len(self.__item.VideoStreams) and not self.__item.dynCutPath:
			self.__item.dynCutPath=self.__CacheDir + "/cuts_" + CreateMD5(md5str=self.__item.VideoStreams[0].url)

		if self.__item.dynCutPath:
			if GCOMM_DEBUG:
				Log.e(self.__item.dynCutPath)
			self.__cut = CutList(self.__item.dynCutPath)
		if self.__cut:
			self.cut_list = self.__cut.getCutList()
			if isinstance(self.__item, CStreamItem) and len(self.cut_list)<4:
				for chap in self.__item.metadata.get('Chapters',[]):#z.Z. nur YT
					pos=chap.get('start_time')
					if pos:
						insort(self.cut_list, (int(pos)*90000,self.CUT_TYPE_MARK))
			#Autojump zur ersten Marke
			self.__firstMarker = None
			if gpconfset.geminiGlobal.movie_startfirstmark.getValue():
				for (pts, what) in self.cut_list:
					if what == self.CUT_TYPE_MARK:
						self.__firstMarker = pts
						Log.i("first marker found")
						break

				if self.__firstMarker:
					self.doSeek(self.__firstMarker)
		else:
			self.cut_list = []
		
		global tmpcutlist
		tmpcutlist=self.cut_list[:]
		Log.i("Load CutFile %d pos" %len(self.cut_list))
			
	def __StopMovie(self):
		service = self.session.nav.getCurrentService()
		if service and self.__cut:
			Log.i("Save CutFile %d" %len(self.cut_list))
			self.__cut.saveCutFile(service)
			del self.__cut
			self.__cut=None
		
		global tmpcutlist
		tmpcutlist=None

	def __UpdateCutlist(self):
		Log.i("Update Cutlist len=%d" %len(self.cut_list))
		global tmpcutlist
		tmpcutlist=self.cut_list[:]
