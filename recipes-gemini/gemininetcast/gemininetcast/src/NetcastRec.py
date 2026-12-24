# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Pixmap import Pixmap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import ConfigSubsection, getConfigListEntry, ConfigDirectory, ConfigClock, NoSave, ConfigOnOff, ConfigText

from enigma import eTimer, eEPGCache

#----------------------------------------------------------

class RecordStreamSetup(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session, streamitem=None):
		Screen.__init__(self, session)
		self.skinName = ["GeminiSetup_Big"]
		self.onChangedEntry = [ ]
		self.infoText=None
		self.__txtIcon=myLoadPixmap("txt_neutral.svg",GCOMM_IMAGES)
		self.__okIcon=myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES)
		
		self.__ref = self.session.nav.getCurrentlyPlayingServiceReference()
		self.__item=streamitem
		EPGtime=time.time()
		filename = "".join(i for i in self.__ref.getName() if i not in "\/:*?<>|'")
		StoptimeOn=False
		if streamitem and streamitem.EnigmaService:
			event = eEPGCache.getInstance().lookupEventTime(eServiceReference(streamitem.EnigmaService), -1, 0)
			if event:
				EPGtime=float(event.getBeginTime()+event.getDuration())
				StoptimeOn=True
				filename="%s - %s" %(filename,str(event.getEventName()))
				filename = "".join(i for i in filename if i not in "\/:*?<>|'")

		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["Icon2"] = Pixmap()
		self["StatusLabel"] = ScrollLabel()
		self["GreenLabel"] = Label()
		
		self["actions"] = ActionMap(["GActions"],
		{
			"red": self.KeyRed,
			"green": self.KeyGreen,
			"ok": self.KeyOk,
			"exit": self.KeyExit,
			"text" : self.__actionVirtualAscii,
			"nextBouquet": self["StatusLabel"].pageUp,
			"prevBouquet": self["StatusLabel"].pageDown
		},-1)
		
		gpconfset.geminiGlobal.download_stop = NoSave(ConfigOnOff(default=StoptimeOn))
		gpconfset.geminiGlobal.download_stop_time = NoSave(ConfigClock(EPGtime))
		gpconfset.geminiGlobal.filename = NoSave(ConfigText(default=filename, fixed_size=False))

		list = []
		list.append(getConfigListEntry(_("Filename")))
		list.append(getConfigListEntry(_("Folder"), gpconfset.geminiGlobal.downloaddir))
		list.append(getConfigListEntry(_("Name")+":", gpconfset.geminiGlobal.filename))
		list.append(getConfigListEntry(_("Show")))
		list.append(getConfigListEntry(_("Symbol"), gpconfset.geminiGlobal.download_symbol))
		list.append(getConfigListEntry(_("Message after download"), gpconfset.geminiGlobal.download_notifi))
		list.append(getConfigListEntry(_("Stoptime")))
		list.append(getConfigListEntry(_("Enable"), gpconfset.geminiGlobal.download_stop))
		list.append(getConfigListEntry(_("Time"), gpconfset.geminiGlobal.download_stop_time))
		
		ConfigListScreen.__init__(self, list, session = self.session, on_change = self.changedEntry)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
		self.onFirstExecBegin.append(self.__firstStart)
		
	def __firstStart(self):
		self.setTitle("Streamrecord")
		self["Icon1"].setPixmap(myLoadPixmap("stop_red.svg",GCOMM_IMAGES))
		self["Icon1"].hide()
		self.setButtonText()
		self.__poll_timer = eTimer()
		self.__poll_timer.callback.append(self.__pollTimer) if hasattr(self.__poll_timer, 'callback') else setattr(self, '_tconn', self.__poll_timer.timeout.connect(self.__pollTimer))
		self.__poll_timer.start(1000)
		
	def KeyExit(self):
		ConfigListScreen.saveAll(self)
		self.close()
		cleanModul(__name__,GNETCASTDEBUG)
		
	def __listchangednow(self):
		sel = self["config"].getCurrent()
		if isinstance(sel[1],ConfigDirectory):
			self["Icon2"].setPixmap(self.__okIcon)
			self["Icon2"].show()
		elif isinstance(sel[1],ConfigText):
			self["Icon2"].setPixmap(self.__txtIcon)
			self["Icon2"].show()
		else:
			self["Icon2"].hide()
			
	def __actionVirtualAscii(self):
		sel = self["config"].getCurrent()
		if isinstance(sel[1],ConfigText):
			self.KeyText()
		
	def __pollTimer(self):
		text=""
		for x in gdownloadthread.MessageList:
			text+=x+"\n"
		if gdownloadthread.IsRunning():
			text+=gdownloadthread.getProgressText()
			text+=gdownloadthread.getSizeValue()
			self["Icon1"].show()
		else:
			self["GreenLabel"].setText(_("Start"))
			self["Icon1"].hide()
		self["StatusLabel"].setText(text)
		
	def setButtonText(self):
		if gdownloadthread.IsRunning():
			self["GreenLabel"].setText(_("Recording started"))
		else:
			if self.__item:
				self["GreenLabel"].setText(_("Start"))
			else:
				#self["GreenLabel"].setText(_("Info"))
				self["GreenLabel"].hide()
		
	def KeyGreen(self):
		if self.__item and self.__ref and not gdownloadthread.IsRunning():
			stoptime=None
			destDir=gpconfset.geminiGlobal.downloaddir.getValue()
			if gpconfset.geminiGlobal.download_stop.getValue():
				newtime = gpconfset.geminiGlobal.download_stop_time.value
				d = time.localtime(time.time())
				dt = datetime.datetime(d.tm_year, d.tm_mon, d.tm_mday, newtime[0], newtime[1])
				stoptime=int(time.mktime(dt.timetuple()))
			
			urllist=[]
			mainurl=self.__ref.getPath()
			headers={}
			headers={"User-Agent":self.__ref.getUserAgent()}

			if mainurl:
				filename = "".join(i for i in gpconfset.geminiGlobal.filename.getValue() if i not in "\/:*?<>|'")
				if mainurl.lower().startswith("http"):#Main
					startmess="%s Video %s" %(_("Download"),filename)
					if stoptime:
						startmess+=" (%s %02d:%02d)" %(_("stop"),newtime[0], newtime[1])
					urllist.append({'url':mainurl,'file':destDir+"/video.webm", 'endMessage':"%s Video-%s" %(_("Download finished."),_("File")), "startMessage":startmess})
				suburl=self.__ref.getSuburi()#Sub
				if suburl and suburl.lower().startswith("http"):
					urllist.append({'url':suburl,'file':destDir+"/audio.webm", 'endMessage':"%s Audio-%s" %(_("Download finished."),_("File")), "startMessage":"%s Audio" %_("Download")})

				
				finalfile="%s/%s.mkv" %(destDir,filename)#Dateiname
				if stoptime:
					kwargs={'urllist':urllist, 'headers':headers, 'file':finalfile, 'stoptime':stoptime}
				else:
					kwargs={'urllist':urllist, 'headers':headers, 'file':finalfile}

				if len(urllist):
					parsed = urllib.parse.urlparse(mainurl)
					extension=getExtension(parsed.path).lower()
					gdownloadthread.add(ThreadItem(kwargs,gdownloadthread.setMessageList,ffmpegdownloader), showSymbol=gpconfset.geminiGlobal.download_symbol.getValue(), showNotification=gpconfset.geminiGlobal.download_notifi.getValue())
					#else:
					#	gdownloadthread.add(ThreadItem(kwargs,gdownloadthread.setMessageList,multiFiledownloader), showSymbol=gpconfset.geminiGlobal.download_symbol.getValue(), showNotification=gpconfset.geminiGlobal.download_notifi.getValue())
					self.setButtonText()
			
	def KeyRed(self):
		if gdownloadthread.IsRunning():
			menu=[]
			menu.append((_("Stop recording"),"Stopprec"))
			menu.append((_("Cancel recording"),"Abortrec"))
			skinname="gcomm_setup_screen"
			self.session.openWithCallback(self.__StopRec, GeminiCBox, list=menu, iconPic=myLoadPixmap("question.svg", GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))
			
	def __StopRec(self,what=None):
		if what is None:
			return
		if what[1]=="Stopprec":
			gdownloadthread.stop()
			self.setButtonText()
		if what[1]=="Abortrec":
			gdownloadthread.abort()
			self.setButtonText()
			
	def KeyOk(self):
		sel = self["config"].getCurrent()
		if isinstance(sel[1],ConfigDirectory):
			self.session.openWithCallback(self.callbackSmallFileBrowser, SmallFileBrowser, sel[1].getValue()+"/", showFiles=False, matchingPattern=None, custom_animation=searchAnimation("gcomm_file_browser"))
			
	def callbackSmallFileBrowser(self,dest=None):
		if dest:
			sel = self["config"].getCurrent()
			sel[1].setValue(dest[:-1])
