# -*- coding: utf-8 -*-
from .gwidgetstools import *
from .gwidgetstools import _
from Plugins.GP5.geminicomm.plugin import gcommevent

from Plugins.Plugin import PluginDescriptor
from Components.Pixmap import Pixmap
from Components.config import config, ConfigSubsection, ConfigText, ConfigSelection, ConfigOnOff, ConfigInteger, ConfigDirectory
from enigma import getDesktop, iPlayableService, iServiceInformation, eServiceReference, eTimer
from skin import loadSkin, dom_skins, componentSizes, ePoint
from Screens.Screen import Screen
from Screens.InfoBarGenerics import InfoBarShowHide
from Plugins.GP5.geminilocale.gLocale import Log
import Screens.InfoBar
from Components.Label import Label

try:
	from Plugins.GP5.geminifilebrowser.gcommandertools import gcommanderthread
except:
	gcommanderthread=None
	
if getDesktop(0).size().width() == 2560 and pathExists(GWIDGETS_PATH + "skin_2560.xml") and isAIOImage:
	loadSkin(GWIDGETS_PATH + "skin_2560.xml")
elif getDesktop(0).size().width() == 1920 and pathExists(GWIDGETS_PATH + "skin_1920.xml"):
	loadSkin(GWIDGETS_PATH + "skin_1920.xml")
else:
	loadSkin(GWIDGETS_PATH + "skin.xml")
	
basetoggleShow = None
makeBackup()#Original MVIs und Spinner sichern
loadSkinHelpVariables()

#Widgets
gpconfset.gwidgets = ConfigSubsection()
menu=[("off", _("off"))]
menu.append(("8.8.8.8","Google-DNS"))
menu.append(("google.com","google.com"))
menu.append(("t-online.de","t-online.de"))
menu.append(("vodafone.de","vodafone.de"))
gpconfset.gwidgets.onlinetest = ConfigSelection(default="off", choices = menu)
menu=[("off", _("off"))]
menu.append(("6","%s 6h"%_("Interval")))
menu.append(("12","%s 12h"%_("Interval")))
menu.append(("24","%s 24h"%_("Interval")))
gpconfset.gwidgets.updatetest = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.showchannelnr = ConfigOnOff(default=True)
gpconfset.gwidgets.orbiposOnOff = ConfigOnOff(default=True)
menu=[("off", _("off"))]
menu.append(("cpu","CPU"))
menu.append(("video_size", _("Video-Size")))
menu.append(("tuner_snr",_("Tuner (SNR in %)")))
menu.append(("tuner_snrdb",_("Tuner (SNR in dB)")))
menu.append(("tuner_ber",_("Tuner (BER)")))
menu.append(("tuner_agc",_("Tuner (AGC)")))
menu.append(("tuner_type",_("Tuner (Type)")))
menu.append(("tuner_count",_("Tuner (Overview)")))
menu.append(("tuner_input",_("Tuner (Input)")))
menu.append(("tuner_mod", _("Tuner (Modulation)")))
menu.append(("tuner_fre", _("Tuner (Frequency)")))
menu.append(("tuner_full", _("Tuner (Value)")))
menu.append(("tuner_full_satname", _("Tuner (Value)") + _(" + Satname")))
menu.append(("date", _("Date")))
menu.append(("time", _("Time")))
menu.append(("provider", _("Provider")))
if gcommanderthread:
	menu.append(("backgroundactions", _("background actions running")))
menu.append(("camd_name", _("Camd-Name")))
menu.append(("camd_binary", _("Camd-Binary")))
menu.append(("getHDDTemp", "HDD " + _("Temperature")))
menu.append(("getHDDaTemp", "HDD " + _("Temperature") + " (" + _("always") + ")"))
menu.append(("ecminfo_cpp", "ECM (Caid, PID, Provider)"))
menu.append(("ecminfo_cpt", "ECM (Caid, PID, Time)"))
menu.append(("ecminfo_cha", "ECM (Caid, Hope, Address)"))
menu.append(("ecminfo_ctp", "ECM (Caid, Time, Protocol)"))
menu.append(("ecminfo_cht", "ECM (Caid, Hope, Time)"))
menu.append(("ecminfo_ctr", "ECM (Caid, Time, Reader)"))
menu.append(("crypt_info", _("Crypt-System")))
	
gpconfset.gwidgets.sensor0 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor1 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor2 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor3 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor4 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor5 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor6 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor7 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor7 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor8 = ConfigSelection(default="off", choices = menu)
gpconfset.gwidgets.sensor9 = ConfigSelection(default="off", choices = menu)
#Uhr
gpconfset.gwidgets.clockOnOff = ConfigOnOff(default=False)
gpconfset.gwidgets.clock_x = ConfigInteger(default=30)
gpconfset.gwidgets.clock_y = ConfigInteger(default=30)
#Symbol
gpconfset.gwidgets.showSymbol = ConfigOnOff(default=True)
#ECM
gpconfset.gwidgets.showECM = ConfigOnOff(default=False)
#Display
gpconfset.gwidgets.display_as_clock = ConfigOnOff(default=False)
#Picon
gpconfset.gwidgets.piconfolderOnOFF = ConfigOnOff(default=False)
gpconfset.gwidgets.picon_display = ConfigDirectory(default = "/data/piconpool")
gpconfset.gwidgets.picon_channel = ConfigDirectory(default = "/data/piconpool")
#Offset Kannelliste
gpconfset.gwidgets.channellist_offset_hd = ConfigInteger(default=0, limits=(0, 20))
gpconfset.gwidgets.channellist_offset_fhd = ConfigInteger(default=0, limits=(0, 20))
#Infobar
gpconfset.gwidgets.okButtonInfobar = ConfigOnOff(default=False)
gpconfset.gwidgets.infobar_offset_x = ConfigInteger(default=0)
gpconfset.gwidgets.infobar_offset_y = ConfigInteger(default=0)
#Spinner und Bootlogo
gpconfset.geminispinner = ConfigSubsection()
gpconfset.geminispinner.Radiomvi = ConfigDirectory(default = "/data/Boot-Radio-MVI/radio.mvi")
gpconfset.geminispinner.Bootmvi = ConfigDirectory(default = "/data/Boot-Radio-MVI/backdrop.mvi")
gpconfset.geminispinner.LastCreateMVI = ConfigDirectory(default = "/media/..")
gpconfset.geminispinner.spinnerpath = ConfigText(default = "default")

_defskin = config.skin.primary_skin.getValue()
if "Default-HD" in _defskin or "Default-FHD" in _defskin or "Default-WQHD" in _defskin or _defskin=="skin.xml":
	Log.i("[Geminiwidgets] found DMM skin: %s switching skin" %_defskin)
	#Bei Default-HD, Default-Skin, Default-WQHD oder Default-FHD auf Gemini-Infobar umschalten
	try:
		geminixml=None
		for x in dom_skins:
			if x[0]==GWIDGETS_PATH:
				geminixml = x[:]
				dom_skins.remove(x)
				break
		if geminixml is not None:
			if dom_skins[0][0] == "/etc/enigma2/skin_user.xml":
				dom_skins.insert(1,geminixml)
			else:
				dom_skins.insert(0,geminixml)

		Log.i("-----------------------------------------------------------")
		for x in dom_skins:
			Log.i(x[0])
		Log.i("-----------------------------------------------------------")
	except Exception as e:
		Log.e(e)
else:
	Log.i("[Geminiwidgets] Default-HD, Default-FHD or Default-WQHD not found")

#---------------------------------------------------------------------

def toggleShow(self):#Inforbar immer an bei OK
	basetoggleShow(self)
	self.hideTimer.stop()
	


class gSensorhelp(Screen):
	def __init__(self):
		self.__CamdValue=None
		self.__newUpdates=False
		self.__BackgroundStatus=False
		
	def firststart(self,session):
		Screen.__init__(self, session)
		self.__serviceEvent=[]
		
		#Inforbar immer an bei OK
		global basetoggleShow
		if gpconfset.gwidgets.okButtonInfobar.getValue():
			if basetoggleShow is None:
					basetoggleShow = InfoBarShowHide.toggleShow
			InfoBarShowHide.toggleShow = toggleShow

		#global Widgets
		self.__showInfobarPosition=1
		self.__sensorcount=5
		try:
			component = componentSizes["geminwidgets"]
			self.__sensorcount = component.get("Sensors")
			#Log.i("geminiwidgets component %d %d" %(self.__sensorcount,self.__showInfobarPosition))
			if not self.__sensorcount:
				glo=ast.literal_eval(skinGlobals['geminiwidgets'])
				if glo:
					self.__sensorcount=glo.get("Sensors",5)
					self.__showInfobarPosition=glo.get("ShowInfobarPosition",1)
					#Log.i("geminiwidgets global %d %d" %(self.__sensorcount,self.__showInfobarPosition))
		except Exception as e:
			Log.e(e)
		Log.i("geminiwidgets %d %d" %(self.__sensorcount,self.__showInfobarPosition))
		
		from gWidgets import ResolutionIcon, OnlineIcon, UpdateIcon, gChannelNr, gServiceInfos, gSensorData
		self.session.screen["ResolutionIcon"] = ResolutionIcon()
		self.session.screen["OnlineIcon"] = OnlineIcon()
		self.session.screen["UpdateIcon"] = UpdateIcon()
		self.session.screen["gChannelNr"] = gChannelNr()
		self.session.screen["gServiceInfos"] = gServiceInfos()
		for x in range(self.__sensorcount):
			if x<10:
				self.session.screen["gSensorData"+str(x)] = gSensorData(x,session)
		
		#Service Events
		from Components.ServiceEventTracker import ServiceEventTracker
		ServiceEventTracker(screen=self, eventmap={
			iPlayableService.evUpdatedInfo: self.__evUpdatedInfo,
			iPlayableService.evVideoSizeChanged: self.__evUpdateVideoSize,
			iPlayableService.evVideoProgressiveChanged: self.__evUpdateVideoSize,
			iPlayableService.evVideoFramerateChanged: self.__evUpdateVideoSize
			})
		
		backgroundWidget.addCallback(self.__callbackThread)
		self.__clock_timerUpdate = eTimer()
		self.__clock_timerUpdate.callback.append(self.__CheckInfoOk) if hasattr(self.__clock_timerUpdate, 'callback') else setattr(self, '_tconn', self.__clock_timerUpdate.timeout.connect(self.__CheckInfoOk))
		self.__clock_timerUpdate.start(5000,True)
		
	def __CheckInfoOk(self):
		self.__clock_timerUpdate.callback.append(self.__checkUpdates) if hasattr(self.__clock_timerUpdate, 'callback') else setattr(self, '_tconn', self.__clock_timerUpdate.timeout.connect(self.__checkUpdates))
		self.setUpdateTime(10)
		
		service = self.session.nav.getCurrentService()
		if service is not None:
			info = service.info()
			if info is not None:
				self.startEvents("UpdatedChannel",info)
				self.startEvents("evUpdateVideoSize",info)
			
#-------------------------UpdateCheck-----------------------

	def __checkUpdates(self):
		kwargs={'func': "CheckUpdates"}
		backgroundWidget.add(ThreadItem(kwargs, None))
		
	def __callbackThread(self, data=None):#callback vom Thread
		if data and len(data)==2:
			if data[0]=="CheckUpdates":
				self.__newUpdates=data[1]
				self.setUpdateTime()
				gScreenstarter.setSymbolScreen("Addonmanager",self.__newUpdates)

	def getUpdateStatus(self):
		return self.__newUpdates
		
	def setUpdateTime(self,force=0):
		val=gpconfset.gwidgets.updatetest.getValue()
		if val=="off":
			self.__newUpdates=False
			self.__clock_timerUpdate.stop()
			Log.i("[Geminiwidgets] Updatecheck stopped")
		else:
			if force>0:
				Log.i("[Geminiwidgets] next Updatecheck in %d sec." %force)
				self.__clock_timerUpdate.start(force*1000,True)#Nächster Check
			else:
				nextstart=int(val)*60*60
				Log.i("[Geminiwidgets] next Updatecheck in %d sec." %nextstart)
				self.__clock_timerUpdate.start(nextstart*1000,True)#Nächster Check
			
#-----------------------------------------------------------
			
	def getSensorCount(self):
		return self.__sensorcount
	
	def getShowInfobarPosition(self):
		return self.__showInfobarPosition

	def __evUpdatedInfo(self):
		service = self.session.nav.getCurrentService()
		if service is not None:
			info = service.info()
			if info is not None:
				self.startEvents("UpdatedChannel",info)

	def __evUpdateVideoSize(self):
		service = self.session.nav.getCurrentService()
		if service is not None:
			info = service.info()
			if info is not None:
				self.startEvents("evUpdateVideoSize",info)
				
	def startEvents(self, what, val):
		for callback in self.__serviceEvent:
			try:
				if callable(callback):
					callback(what,val)
			except Exception as e:
				Log.e("<%s> in %s"%(e,callback))
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__serviceEvent.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__serviceEvent.remove(callback)
		except Exception as e:
			Log.e("<%s> in %s"%(e,callback))
			
	def getCamdValue(self):
		return self.__CamdValue
		
	def getBackgroundAction(self):
		return self.__BackgroundStatus
		
	def CallbackCamdname(self,what,data):
		self.__CamdValue=data[:]
		
	def CallbackAddonmanager(self,what,data):
		gScreenstarter.setSymbolScreen(what,data)#hide setzen
		self.__newUpdates=data
		
	def CallbackBackgroundAction(self,what,data):
		self.__BackgroundStatus=data

#-----------------------------------------------------------------

class gSymbolScreen(Screen):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = ["SymbolScreen"]
		self["Icon"] = Pixmap()
		
		self.__UpdatePic=myLoadPixmap("icon_newupdate.svg",GWIDGETS_IMAGES)
		self.__RssPic=myLoadPixmap("icon_nrssupdate.svg",GWIDGETS_IMAGES)
		self.__BdayPic=myLoadPixmap("icon_birthday.svg",GWIDGETS_IMAGES)
		self.__CalendarPic=myLoadPixmap("icon_calendar.svg",GWIDGETS_IMAGES)
		self.__XmppPic=myLoadPixmap("icon_xmppupdate.svg",GWIDGETS_IMAGES)
		self.__DownloadPic=myLoadPixmap("icon_download.svg",GWIDGETS_IMAGES)
		self.__EPGloadPic=myLoadPixmap("icon_epg.svg",GWIDGETS_IMAGES)
		
		self.__piclist=[]
		self.__index=0
		self.sTimer = eTimer()
		self.sTimer.callback.append(self.__nextPic) if hasattr(self.sTimer, 'callback') else setattr(self, '_tconn', self.sTimer.timeout.connect(self.__nextPic))
		
	def setData(self,what,onoff):
		picdata=None
		if what=="Addonmanager":
			picdata=self.__UpdatePic
		elif what=="Rssreader":
			picdata=self.__RssPic
		elif what=="CalendarBday":
			picdata=self.__BdayPic
		elif what=="CalendarEvent":
			picdata=self.__CalendarPic
		elif what=="XmppEvent":
			picdata=self.__XmppPic
		elif what=="gDownloader":
			picdata=self.__DownloadPic
		elif what=="EPGload":
			picdata=self.__EPGloadPic
		
		if picdata and gpconfset.gwidgets.showSymbol.getValue():
			if onoff and picdata not in self.__piclist:
				self.__piclist.append(picdata)
			if onoff==False and picdata in self.__piclist:
				try:
					self.__piclist.remove(picdata)
				except Exception as e:
					Log.e(e)

			if len(self.__piclist):
				self.sTimer.start(200,True)
				self.show()
			else:
				self.sTimer.stop()
				self.hide()
			
	def __nextPic(self):
		self.__index+=1
		if self.__index>len(self.__piclist)-1:
			self.__index=0
		self["Icon"].instance.setPixmap(self.__piclist[self.__index])	
		self.sTimer.start(2000,True)

class gClockScreen(Screen):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = ["gClock"]
		self.onShow.append(self.newPosition)
		self.__desktopwidth = getDesktop(0).size().width()
		self.__desktopheight = getDesktop(0).size().height()

	def newPosition(self, x=None, y=None):
		if x==None:
			x=gpconfset.gwidgets.clock_x.getValue()
			if x > self.__desktopwidth:
				x = self.__desktopwidth - 100
			if x<0:
				x=0
		if y==None:
			y=gpconfset.gwidgets.clock_y.getValue()
			if y > self.__desktopheight:
				y = self.__desktopheight - 100
			if y<0:
				y=0
		
		if self.instance:
			self.instance.move(ePoint(x, y))
			
class gEcmScreen(Screen):
	def __init__(self, session, text = ""):
		Screen.__init__(self, session)
		self.skinName = ["gEcmScreen_v2"]
		self["text"] = Label("")
		
	def settext(self, text):
		self["text"].setText(text)
		
#-----------------------------------------------------------------

class gScreenStarter():#Startet Uhr, Symbol und ECM-Window
	def __init__(self):
		pass
		
	def firststart(self, session):
		#Uhr
		self.__gclockscreen = session.instantiateDialog(gClockScreen)
		if gpconfset.gwidgets.clockOnOff.getValue():
			self.__gclockscreen.show()
		else:
			self.__gclockscreen.hide()
		#Symbol
		self.__symbolscreen = session.instantiateDialog(gSymbolScreen)
		self.__symbolscreen.hide()
		#ECM-Screen
		self.__ecmscreen = session.instantiateDialog(gEcmScreen)
		self.__ecmscreen.hide()
		self.__ReadECM=False
		self.__ECMdata=None
		
		self.__timer = eTimer()
		self.__timer.callback.append(self.__testInfobar) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__testInfobar))
		self.__timer.start(500)
		self.InfobarInstance = None
		
		gwidgets.addCallback(self.__callbackWidgets)
		
	#----------------ECM-Window--------------------
	def __testInfobar(self):
		if Screens.InfoBar.InfoBar.instance is not None:
			self.__timer.stop()
			self.__timer.callback.append(self.__pollReadECM) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__pollReadECM))

			self.InfobarInstance = Screens.InfoBar.InfoBar.instance
			self.InfobarInstance.onShow.append(self.__InfobarShow)
			self.InfobarInstance.onHide.append(self.__InfobarHide)
			self.__ECMConfig()
			
	def __callbackWidgets(self, what=None, info=None):
		if what=="NewSettings":
			self.__ECMConfig()
			
	def __ECMConfig(self):#Check ob ECM-File überhaupt ausgelesen werden muss
		self.__ReadECM=gpconfset.gwidgets.showECM.getValue()
		for x in range(gwidgets.getSensorCount()):
			if self.__ReadECM==False:
				if x==0 and gpconfset.gwidgets.sensor0.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor0.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==1 and gpconfset.gwidgets.sensor1.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor1.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==2 and gpconfset.gwidgets.sensor2.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor2.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==3 and gpconfset.gwidgets.sensor3.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor3.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==4 and gpconfset.gwidgets.sensor4.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor4.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==5 and gpconfset.gwidgets.sensor5.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor5.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==6 and gpconfset.gwidgets.sensor6.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor6.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==7 and gpconfset.gwidgets.sensor7.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor7.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==8 and gpconfset.gwidgets.sensor8.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor8.getValue()=="crypt_info":
					self.__ReadECM=True
				elif x==9 and gpconfset.gwidgets.sensor9.getValue().find("ecminfo_")==0 or gpconfset.gwidgets.sensor9.getValue()=="crypt_info":
					self.__ReadECM=True
		
	def __pollReadECM(self):
		self.__timer.start(2000,True)
		#Log.e("read ecm")
		self.__ECMdata=None
		self.__ECMdata=readECMTempFile()
		
		if gpconfset.gwidgets.showECM.getValue() and self.__ECMdata:
			text=""
			addr=""
			for keys,values in self.__ECMdata.items():
				if keys=="address":#Adresse als letztes
					addr="address: " + values
					continue
				tstr = keys + ":"
				for w in range((9-len(tstr))):
					tstr += ' '
				text+="%s%s\n" %(tstr,values)
			self.__ecmscreen.settext(text+addr)
			self.__ecmscreen.show()
		
	def getECMdata(self):
		return self.__ECMdata
		
	def __InfobarShow(self):
		if self.__ReadECM:
			self.__timer.start(300,True)

	def __InfobarHide(self):
		self.__timer.stop()
		self.__ecmscreen.settext("")
		self.__ecmscreen.hide()
		
	#-------------------------------------------------
		
	def setPosition(self,x,y):
		gpconfset.gwidgets.clock_x.setValue(x)
		gpconfset.gwidgets.clock_y.setValue(y)
		self.__gclockscreen.newPosition(x,y)
		
	def setShowHide(self,val):
		gpconfset.gwidgets.clockOnOff.setValue(val)
		gpconfset.gwidgets.save()
		if val:
			self.__gclockscreen.show()
		else:
			self.__gclockscreen.hide()
			
	def ifShown(self):
		return self.__gclockscreen.shown
		
	def setSymbolScreen(self,what,data):
		self.__symbolscreen.setData(what,data)
		
gScreenstarter = gScreenStarter()

#-----------------------------------------------------------------

gwidgets = gSensorhelp()
gcommevent.addCallback(("Camdname",gwidgets.CallbackCamdname))
gcommevent.addCallback(("Addonmanager",gwidgets.CallbackAddonmanager))
gcommevent.addCallback(("BackGroundActions",gwidgets.CallbackBackgroundAction))
gcommevent.addCallback(("Rssreader",gScreenstarter.setSymbolScreen))
gcommevent.addCallback(("CalendarBday",gScreenstarter.setSymbolScreen))
gcommevent.addCallback(("CalendarEvent",gScreenstarter.setSymbolScreen))
gcommevent.addCallback(("XmppEvent",gScreenstarter.setSymbolScreen))
gcommevent.addCallback(("gDownloader",gScreenstarter.setSymbolScreen))
gcommevent.addCallback(("EPGload",gScreenstarter.setSymbolScreen))

#-----------------------------------------------------------------

def gSensorstart(reason, **kwargs):
	if reason == 0 and "session" in kwargs:
		mEInfobar.CheckInfobar()#Position der Infobar setzen
		gwidgets.firststart(kwargs["session"])
		gScreenstarter.firststart(kwargs["session"])

def SensorSettings(session, **kwargs):
	from gwidgetsSetup import WidgetsSetup
	session.open(WidgetsSetup)
	
def backgroundstart(**kwargs):
	if kwargs['reason']==1:
		stopAllThread()
	else:
		from displayAsClock import DisplayAsClock
		DisplayAsClock()
		
def CwatchStart(session, **kwargs):
	from gwatch import ClockSetup
	session.open(ClockSetup)

def Plugins(**kwargs):
	list=[]
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART,fnc=backgroundstart, needsRestart = True))
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART,fnc=gSensorstart, needsRestart = True))
	list.append(PluginDescriptor(name=_("Gemini-Widgets"), description=_("Settings for the widgets, the Infobar and much more"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=SensorSettings, icon="images/icon_sensorfield.svg"))
	list.append(PluginDescriptor(name=_("Clock"), description=_("permanent clock"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=CwatchStart, icon="images/icon_watch.svg"))
	return list
