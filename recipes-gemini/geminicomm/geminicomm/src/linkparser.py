# -*- coding: utf-8 -*-

VIDEOPARSER_DEBUG=0

from .gcommtools import *
from .voiceparser import VoiceParser
from .GeminiHelpScreens import GeminiCBox, GPMessagebox
from Plugins.GP5.geminilocale.gLocale import _, ArchBox

from enigma import eTimer, eActionMap, eDVBVolumecontrol, eEPGCache
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Tools.Directories import crawlDirectory

from evdev import UInput, ecodes

class ContentParser(object):
	# Flags
	FLAG_MAKE = 0
	FLAG_BREAK = 1
	FLAG_REPEAT = 2
	FLAG_LONG = 3
	FLAG_ASCII = 4

	def __init__(self):
		self.session=None
		self.__messagetext=None
		self.__geminiUI=None
		self.__FileTypeCounter=[None,0,0,0,0]
		self.__start_timer = eTimer()
		self.volctrl = eDVBVolumecontrol.getInstance()
		self.eam = eActionMap.getInstance()
		self.__libfunc=None
		self.__serverFunctionList={}
		
		if ArchBox!="aarch64":
			import platform
			uinputmodul="/lib/modules/%s/kernel/drivers/input/misc/uinput.ko" %(platform.uname()[2])
			if pathExists(uinputmodul):
				commands.getstatusoutput('insmod %s' %uinputmodul)

	def __del__(self):
		Log.i()
		
	def CleanAPIFunc(self):
		if self.__libfunc:
			try:
				pos=str(self.__libfunc).find("_lister.")
				if pos:
					cleanModul(str(self.__libfunc)[1:pos+7])
				del self.__libfunc
				self.__libfunc=None
			except Exception as e:
				Log.e(e)

	def SetLinkParserSession(self,session):
		self.session=session
		try:
			self.__geminiUI = UInput(name="GeminiVT")
			self.__geminiUI.__del__ = self.__del__
		except Exception as e:
			Log.e("UInput %r" %e)
		
	def StopAllPlayer(self,exceptPlayer=None):
		if exceptPlayer=="AudioPlayer":
			self.StopPDFViewer()
			self.StopPicPlayer()
			self.StopMoviePlayer()
		elif exceptPlayer=="PicPlayer":
			self.StopPDFViewer()
			self.StopAudioPlayer()
			self.StopMoviePlayer()
		elif exceptPlayer=="MoviePlayer":
			self.StopPDFViewer()
			self.StopAudioPlayer()
			self.StopPicPlayer()
		elif exceptPlayer=="PdfViewer":
			self.StopAudioPlayer()
			self.StopPicPlayer()
			self.StopMoviePlayer()
		else:
			self.StopPDFViewer()
			self.StopAudioPlayer()
			self.StopPicPlayer()
			self.StopMoviePlayer()
#-------------------------------------PowerFunc-------------------------------
	
	def PowerFunc(self,func=None):
		if not func:
			from Screens.Standby import inStandby
			if inStandby is None:
				return "on"
			return "off"
		try:
			if func=="Suspend":
				from Screens.Standby import inStandby
				from Screens.Standby import Standby
				if inStandby is None:
					self.session.open(Standby)
				else:
					inStandby.Power()
			elif func=="Reboot":
				from Screens.Standby import TryQuitMainloop
				from twisted.internet import reactor
				reactor.callLater(1, self.session.open, TryQuitMainloop, 3)
			elif func=="Shutdown":
				from Screens.Standby import TryQuitMainloop
				from twisted.internet import reactor
				reactor.callLater(1, self.session.open, TryQuitMainloop, 1)
			
		except Exception as e:
			Log.e("power %r" %e)
		
#-------------------------------------VoiceEvents-----------------------------
	
	def VoiceToCommand(self,text,lang):
		ret,keyevent=VoiceParser(self.session,text,lang,self.volctrl)
		cleanModul("Plugins.GP5.lib.voiceparser")
		#Log.e(keyevent) 
		if keyevent:
			self.SendKeyEvent(tjson=keyevent)
		return ret

#-------------------------------------KeyEvents-------------------------------

	def SendKeyEvent(self,key=None,tjson=None):
		key=int(tjson.get("text",0))
		if key==0 or key==42:
			return
		keylist=[]
		if tjson.get("shift"):
			keylist.append(42)
		if tjson.get("alt"):
			keylist.append(56)
		if tjson.get("altgr"):
			keylist.append(100)
		if tjson.get("ctrl"):
			keylist.append(29)
		keylist.append(key)
		if VIDEOPARSER_DEBUG:
			Log.e(keylist)
		
		if tjson.get("long"):
			self.eam.keyPressed("dreambox remote control (native)", key, self.FLAG_MAKE)
			self.eam.keyPressed("dreambox remote control (native)", key, self.FLAG_LONG)
			self.eam.keyPressed("dreambox remote control (native)", key, self.FLAG_BREAK)
			#self.geminiUI.write(ecodes.EV_KEY, key, 1)
			#self.geminiUI.syn()
			#self.geminiUI.write(ecodes.EV_KEY, key, 2)
			#self.geminiUI.syn()
			#time.sleep(2)
			#self.geminiUI.write(ecodes.EV_KEY, key, 0)
			#self.geminiUI.syn()
		else:
			if self.__geminiUI:
				for x in keylist:
					self.__geminiUI.write(ecodes.EV_KEY, x, 1)
				self.__geminiUI.syn()
				for x in keylist[::-1]:
					self.__geminiUI.write(ecodes.EV_KEY, x, 0)
				self.__geminiUI.syn()

#-------------------------------------MessageBox-------------------------------

	def StartWaitScreen(self, what, text, logo=None):
		if self.session:
			self.__messagetext=self.session.openWithCallback(self.__CloseMessagebox, GPMessagebox, text, logo=logo, blockkeys=True)
			
	def __CloseMessagebox(self,val=None):
		if self.__messagetext:
			del self.__messagetext
			self.__messagetext=None
			
	def SetMessageBoxText(self,text,timeout=None):
		if self.__messagetext:
			self.__messagetext.SetMessText(text)
			if timeout:
				self.__messagetext.SetTimer(timeout)
			
	def cleanWaitScreen(self):
		if self.__messagetext:
			self.__messagetext.close()
			del self.__messagetext
			self.__messagetext=None
			
#-------------------------------------Funktionen-------------------------------
	
	def getCurrentService(self,jtext):
		jtext["name"]="idle"
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		if ref:
			jtext["type"]=ref.type
		item=None
		
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			item=GEMINIPLAYERRUNNING["SoundPlayer"].getPlayerItem()
		elif GEMINIPLAYERRUNNING["MoviePlayer"]:
			item=GEMINIPLAYERRUNNING["MoviePlayer"].getPlayerItem()
		elif GEMINIPLAYERRUNNING["PicPlayer"]:
			item=GEMINIPLAYERRUNNING["PicPlayer"].getPlayerItem()

		if item and isinstance(item,CFileItem):#GeminiPlayer
			jtext["name"]=item.metadata.get('Title',item.name)
		else:#Enigma-Service
			if ref:
				service = self.session.nav.getCurrentService()
				if service is not None:
					info=service.info()
					jtext["name"]=info.getName().replace('\xc2\x86', '').replace('\xc2\x87', '')
				#EPG
				events = eEPGCache.getInstance().lookupEvent(['TIBDC', (ref.toString(), 0, -1), (ref.toString(), 1, -1)])
				if len(events)>=1:
					jtext["epg_now_title"]=events[0][0]
					jtext["epg_now_duration"]=events[0][3]
					jtext["epg_now_starttime"]=datetime.datetime.fromtimestamp(events[0][2]).strftime('%H:%M')
					jtext["epg_now_endtime"]=datetime.datetime.fromtimestamp(events[0][2]+events[0][3]).strftime('%H:%M')
		
	def	getCounterPlayer(self):
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getCounterPlayer()
		elif GEMINIPLAYERRUNNING["MoviePlayer"]:
			return GEMINIPLAYERRUNNING["MoviePlayer"].getCounterPlayer()
		elif GEMINIPLAYERRUNNING["PicPlayer"]:
			return GEMINIPLAYERRUNNING["PicPlayer"].getCounterPlayer()
		return "idle"
		
	def RunningPlayer(self):#none, stop, play, pause, eof
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getPlayerState()
		elif GEMINIPLAYERRUNNING["MoviePlayer"]:
			return GEMINIPLAYERRUNNING["MoviePlayer"].getPlayerState()
		elif GEMINIPLAYERRUNNING["PicPlayer"]:
			return GEMINIPLAYERRUNNING["PicPlayer"].getPlayerState()
		return "idle"

	def getVolume(self):
		if VIDEOPARSER_DEBUG:
			Log.e()
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getCurrentVolume()
		return self.volctrl.getVolume()
		
	def getMute(self):
		if VIDEOPARSER_DEBUG:
			Log.e()
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getCurrentMute()
		return self.volctrl.isMuted()
		
	def setVolume(self,volume):
		if VIDEOPARSER_DEBUG:
			Log.e("setVolume %r" %volume)
		if GEMINIPLAYERRUNNING["MoviePlayer"]:
			self.volctrl.setVolume(volume, volume)
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			if volume==0:
				self.SendKeyEvent(tjson={"type":"key","text":"113"})
			else:
				if volume>GEMINIPLAYERRUNNING["SoundPlayer"].getCurrentVolume():
					self.SendKeyEvent(tjson={"type":"key","text":"115"})
				else:
					self.SendKeyEvent(tjson={"type":"key","text":"114"})

	def setMute(self):
		if VIDEOPARSER_DEBUG:
			Log.e()
		#if GEMINIPLAYERRUNNING["MoviePlayer"] or GEMINIPLAYERRUNNING["SoundPlayer"]:
		self.SendKeyEvent(tjson={"type":"key","text":"113"})
			
	def setUnmute(self):
		if VIDEOPARSER_DEBUG:
			Log.e()
		#if GEMINIPLAYERRUNNING["MoviePlayer"] or GEMINIPLAYERRUNNING["SoundPlayer"]:
		self.SendKeyEvent(tjson={"type":"key","text":"113"})
			
	def getPosition(self):
		#Log.e()
		if GEMINIPLAYERRUNNING["MoviePlayer"]:
			return GEMINIPLAYERRUNNING["MoviePlayer"].getPosition() / 90000
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getPosition()# * 90000
		return 0
		
	def getLength(self):
		#Log.e()
		if GEMINIPLAYERRUNNING["MoviePlayer"]:
			return GEMINIPLAYERRUNNING["MoviePlayer"].getLength() / 90000
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			return GEMINIPLAYERRUNNING["SoundPlayer"].getLength()# * 90000
		return 0
		
	def setPosition(self,pos):
		if GEMINIPLAYERRUNNING["MoviePlayer"] and pos>0:
			GEMINIPLAYERRUNNING["MoviePlayer"].seekTo(int(pos)*90000)
		if GEMINIPLAYERRUNNING["SoundPlayer"] and pos>0:
			GEMINIPLAYERRUNNING["SoundPlayer"].seekTo(int(pos))
			
	def PlayPause(self,pause):
		if VIDEOPARSER_DEBUG:
			Log.e("%r" %pause)
		if GEMINIPLAYERRUNNING["MoviePlayer"]:
			if pause:
				GEMINIPLAYERRUNNING["MoviePlayer"].pauseService()
			else:
				GEMINIPLAYERRUNNING["MoviePlayer"].unPauseService()
		elif GEMINIPLAYERRUNNING["SoundPlayer"]:
			if pause:
				GEMINIPLAYERRUNNING["SoundPlayer"].pauseService()
			else:
				GEMINIPLAYERRUNNING["SoundPlayer"].unPauseService()

#-------------------------------------Webbrowser-------------------------------

	def StartWebBrowser(self,url):
		if self.session:
			if not GEMINIPLAYERRUNNING["WebBrowser"]:
				self.session.openWithCallback(boundFunction(self.__startWebBrowser,url), GPMessagebox, "Start '%s' in Webbrowser" %url, timeout=7, default=False)
				
	def __startWebBrowser(self,url,val=None):
		if val:
			self.StopAllPlayer()
			GEMINIPLAYERRUNNING["WebBrowser"]=self.session.openWithCallback(self.__WebBrowserstopped, EnigmaBrowser, url=url)
			
	def __WebBrowserstopped(self):
		GEMINIPLAYERRUNNING["WebBrowser"]=None
		
#----------------------------------------PDF-------------------------
	
	def __StartNowPDFViewer(self):
		if not GEMINIPLAYERRUNNING["PdfViewer"]:
			from Plugins.GP5.geminipdf.gpdf import PDFClass
			GEMINIPLAYERRUNNING["PdfViewer"] = self.session.openWithCallback(self.__PDFViewerstopped, PDFClass, self.__itemlist[self.__itemIndex])
			
	def StopPDFViewer(self):
		if GEMINIPLAYERRUNNING["PdfViewer"]:
			GEMINIPLAYERRUNNING["PdfViewer"].KeyExit()
			
	def __PDFViewerstopped(self,val=None):
		GEMINIPLAYERRUNNING["PdfViewer"]=None

#----------------------------------------Audio-------------------------
	
	def __EOFcallback(self):
		Log.e()

	def StartAudioPlayer(self,item,callback=None):
		if self.session:
			self.StopAllPlayer("AudioPlayer")
			self.__SoundCallBack=callback
			self.__itemlist=[]
			self.__itemIndex=0
			self.__itemlist.append(item)
			self.__start_timer.callback.append(self.__StartNowAudioPlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowAudioPlayer))
			self.__start_timer.start(500,True)
	
	def __StartNowAudioPlayer(self):
		if not GEMINIPLAYERRUNNING["SoundPlayer"]:
			from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
			GEMINIPLAYERRUNNING["SoundPlayer"] = self.session.openWithCallback(self.__AudioPlayerstopped, GeminiSoundPlayer, self.__itemlist[self.__itemIndex], self.__itemlist, EOFcallback=self.__SoundCallBack)
		else:
			GEMINIPLAYERRUNNING["SoundPlayer"].extNextTitle(self.__itemlist[self.__itemIndex], self.__itemlist)
			
	def StopAudioPlayer(self):
		if GEMINIPLAYERRUNNING["SoundPlayer"]:
			GEMINIPLAYERRUNNING["SoundPlayer"].KeyExit(force=True)
			
	def __AudioPlayerstopped(self,val=None):
		GEMINIPLAYERRUNNING["SoundPlayer"]=None

#-------------------------------------PicPlayer-------------------------------

	def StartPicPlayer(self,item):
		if self.session:
			self.StopAllPlayer("PicPlayer")
			self.__itemlist=[]
			self.__itemIndex=0
			self.__itemlist.append(item)
			self.__start_timer.callback.append(self.__StartNowPicPlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowPicPlayer))
			self.__start_timer.start(500,True)
		
	def __StartNowPicPlayer(self):
		if not GEMINIPLAYERRUNNING["PicPlayer"]:
			from Plugins.GP5.geminicomm.GeminiPicPlayer import GeminiPicPlayer
			GEMINIPLAYERRUNNING["PicPlayer"]=self.session.openWithCallback(self.__PicPlayerstopped, GeminiPicPlayer, self.__itemlist[self.__itemIndex], self.__itemlist)
		else:
			GEMINIPLAYERRUNNING["PicPlayer"].ExtNextPic(self.__itemlist[self.__itemIndex], self.__itemlist)
			
	def StopPicPlayer(self):
		if GEMINIPLAYERRUNNING["PicPlayer"]:
			GEMINIPLAYERRUNNING["PicPlayer"].KeyExit(force=True)
	
	def __PicPlayerstopped(self,val=None):
		GEMINIPLAYERRUNNING["PicPlayer"]=None

#-------------------------------------Parser-------------------------------

	def ParseContent(self, data, defaultName="Gemini", forceVideo=0):#forceVideo=1 testen ob gleiche IP, forceVideo=2 immer
		if not self.session:
			return
		#Log.i(data)
		#Test
		if data=="Test" or data=="test":
			self.session.open(GPMessagebox, data, timeout=5)
		#Warten wird schon gesucht
		if self.__messagetext:
			self.SetMessageBoxText(_("One moment please..."))
			return
		
		start=data.find("http")
		if start>=0:
			url = data[start:]
			try:
				self.__libfunc=None
				for dirname,filename in crawlDirectory("/usr/lib/enigma2/python/Plugins/GP5/lib/",".*_static\.pyo$"):
					apiclass=filename.rsplit("_",1)[0]
					PARSEPATTERN=myImportModule("Plugins.GP5.lib.%s_static:PARSEPATTERN" %apiclass)
					if PARSEPATTERN and isinstance(PARSEPATTERN,str) and data.find(PARSEPATTERN)>0:
						self.__libfunc=myImportModule("Plugins.GP5.lib.%s_lister:%s" %(apiclass,apiclass))
						if self.__libfunc and hasattr(self.__libfunc,"RawParser"):
							self.__serverFunctionList[apiclass]=self.__libfunc
							if self.__libfunc.RawParser(data, url, self, self.__libCallback):
								return
					elif PARSEPATTERN and isinstance(PARSEPATTERN,list):
						for u in PARSEPATTERN:
							if data.find(u)>0:
								self.__libfunc=myImportModule("Plugins.GP5.lib.%s_lister:%s" %(apiclass,apiclass))
								self.__serverFunctionList[apiclass]=self.__libfunc
								if self.__libfunc and hasattr(self.__libfunc,"RawParser"):
									if self.__libfunc.RawParser(data, url, self, self.__libCallback):
										return
			except Exception as e:
				Log.e(e)

	def __libCallback(self,rawdata):
		if isinstance(rawdata,tuple) and rawdata[0]=="error":
			self.SetMessageBoxText(rawdata[1],5)
		elif isinstance(rawdata,tuple) and rawdata[0]=="ok" and isinstance(rawdata[1],CStreamItem):
			VideoItem=rawdata[1]
			self.cleanWaitScreen()
			self.__itemlist=[VideoItem,]
			self.__itemIndex=0
			self.StopAllPlayer("MoviePlayer")
			self.__start_timer.callback.append(self.__StartNowMoviePlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowMoviePlayer))
			self.__start_timer.start(500,True)
		self.CleanAPIFunc()

#-------------------------------------------------------

	def __gotListVideos(self,data):
		if data[0]=="error":
			self.SetMessageBoxText(data[1],5)
			return
			
		if VIDEOPARSER_DEBUG:
			Log.e("streams found=%d" %len(data[1]))
		
		if data[0]=="list":
			self.StopAllPlayer("MoviePlayer")
			self.__itemlist=data[1]
			self.__itemIndex=0
			if len(self.__itemlist):#Streams gefunden, Player starten
				self.cleanWaitScreen()
				self.__start_timer.callback.append(self.__StartNowMoviePlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowMoviePlayer))
				self.__start_timer.start(500,True)
			else:
				self.SetMessageBoxText(_("%d Video-Stream found") %0, 5)
		
	def __StartNowMoviePlayer(self):
		if not GEMINIPLAYERRUNNING["MoviePlayer"]:
			from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
			GEMINIPLAYERRUNNING["MoviePlayer"] = self.session.openWithCallback(self.__MoviePlayerstopped, GeminiMoviePlayer, self.__itemlist[self.__itemIndex], self.__itemlist, serverFunctionList=self.__serverFunctionList)
		else:
			GEMINIPLAYERRUNNING["MoviePlayer"].ExtNextMovie(self.__itemlist[self.__itemIndex], self.__itemlist)
			
	def __MoviePlayerstopped(self,val=None):
		cleanModul("Plugins.GP5.geminicomm.GeminiMoviePlayer",VIDEOPARSER_DEBUG)
		GEMINIPLAYERRUNNING["MoviePlayer"] = None
		
	def StopMoviePlayer(self):
		if GEMINIPLAYERRUNNING["MoviePlayer"]:
			GEMINIPLAYERRUNNING["MoviePlayer"].KeyExit(force=True)

	def ParseFileData(self, request, filedata, total, end):
		for key in filedata.keys():
			if VIDEOPARSER_DEBUG:
				Log.e("name='%s' typ='%s' filename='%s' filesize=%s" %(filedata[key].name, filedata[key].type, filedata[key].filename, filedata[key].headers['content-length']))
			self.__uploaddir=gpconfset.receive.android_downloaddir.getValue()
			error=CreateDir(self.__uploaddir)#Ordner erstellen
			if error:
				self.session.open(GPMessagebox, error, timeout=5, iserror=True)
				request.setResponseCode(507)
				request.write('{"message": "ERROR"}')
			else:
				filecounter = IsContentPresent(r"[0-9]+",filedata[key].name,True)
				if not filecounter:#Nur eine Datei
					filecounter=(1,1)
				if VIDEOPARSER_DEBUG:
					Log.e(filecounter)
				if filecounter and len(filecounter)==2:
					#Typ ermitteln und in Counter schreiben
					if end==total and filedata[key].type.startswith("image"):#<data android:mimeType="image/*" />
						self.__FileTypeCounter[1]+=1
					elif end==total and filedata[key].type.startswith("video"):#<data android:mimeType="video/*" />
						self.__FileTypeCounter[2]+=1
					elif end==total and filedata[key].type.startswith("audio"):#<data android:mimeType="audio/*" />
						self.__FileTypeCounter[3]+=1
					elif end==total and filedata[key].type=="application/pdf":#<data android:mimeType="application/pdf" />
						self.__FileTypeCounter[4]+=1
					
					path=os.path.join(self.__uploaddir,filedata[key].filename)
					if not self.__FileTypeCounter[0]:
						self.__FileTypeCounter[0]=path
					if total is not None:
						with open(path + ".part", 'a+b') as out:
							out.write(filedata[key].value)
						#Wenn fertig umbennen
						if end==total:
							pathRename(path + ".part", path)
							request.write('{"message": "OK"}')
						else:
							request.setResponseCode(206)
							request.write('{"message": "206"}')
					else:
						with open(path, 'wb') as out:
							out.write(filedata[key].value)
						request.write('{"message": "OK"}')
						
					if filecounter[0]==filecounter[1] and end==total:#Upload fertig
						Log.i("Upload done filetypes=%r" %self.__FileTypeCounter)
						if gpconfset.receive.android_aftercopy.getValue() and GEMINIFILEBROWSERFOUND:#Abfrage ob Player gestartet werden sollen
							if self.GPPlayerLister():
								return
						self.__FileTypeCounter=[None,0,0,0,0]
						self.session.open(GPMessagebox, _("File %s of %s received") %(filecounter[0],filecounter[1]), timeout=5)


	def GPPlayerLister(self):#FileTypeCounter  [Bilder, Videos, Musik, PDF]
		menu=[]
		if self.__FileTypeCounter[1]>0:
			menu.append((_("open in Image viewer")+"?","picture"))
		if self.__FileTypeCounter[2]>0:
			menu.append((_("open in Video-Player")+"?","movie"))
		if self.__FileTypeCounter[3]>0:
			menu.append((_("open in Sound-Player")+"?","music"))
		if self.__FileTypeCounter[4]>0:
			menu.append((_("open in PDF viewer")+"?","pdf"))
		if len(menu):
			self.session.openWithCallback(self.__PlayerselectCallback, GeminiCBox, list=menu, text=_("Select player or viewer"))
			return True
		return False
		
	def __PlayerselectCallback(self,what=None):
		if what is None:
			return
		
		self.__itemlist=[]
		self.__itemIndex=0
		count=0
		from Plugins.GP5.geminifilebrowser.gcommandertools import getDirTree
		for x in getDirTree(self.__uploaddir,filefilter=what[1]):
			if isinstance(x,CFileItem):
				self.__itemlist.append(x)
				if self.__FileTypeCounter[0] and x.fullname==self.__FileTypeCounter[0]:
					self.__itemIndex=count
				count+=1

		Log.i("itemlist len=%d index=%d" %(len(self.__itemlist),self.__itemIndex))
		if len(self.__itemlist):
			if what[1]=="pdf" and GEMINIPDFFOUND:
				self.StopAllPlayer("PdfViewer")
				self.__start_timer.callback.append(self.__StartNowPDFViewer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowPDFViewer))
				self.__start_timer.start(500,True)
			elif what[1]=="picture":
				self.StopAllPlayer("PicPlayer")
				self.__start_timer.callback.append(self.__StartNowPicPlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowPicPlayer))
				self.__start_timer.start(500,True)
			elif what[1]=="movie":
				self.StopAllPlayer("MoviePlayer")
				self.__start_timer.callback.append(self.__StartNowMoviePlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowMoviePlayer))
				self.__start_timer.start(500,True)
			elif what[1]=="music":
				self.StopAllPlayer("AudioPlayer")
				self.__SoundCallBack=self.__EOFcallback
				self.__start_timer.callback.append(self.__StartNowAudioPlayer) if hasattr(self.__start_timer, 'callback') else setattr(self, '_tconn', self.__start_timer.timeout.connect(self.__StartNowAudioPlayer))
				self.__start_timer.start(500,True)
				
		self.__FileTypeCounter=[None,0,0,0,0]
	

contentparser=ContentParser()
