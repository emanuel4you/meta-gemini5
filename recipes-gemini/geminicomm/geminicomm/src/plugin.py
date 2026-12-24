# -*- coding: utf-8 -*-
from .gcommtools import GCOMM_DEBUG, GCOMM_PATH, GEMINIWIDGETS, setEnigma2Animation, loadSkinHelpVariables, PLUGINASSIFOUND, GEMINICONFIGFILE, gpconfset, gcommevent, gcommthread, CheckCacheDir, CreateDir, GetGeminiCachdir, StoppAbortDownloadThread, getTVGID2Service, CreateRealFileType, isAIOImage, CreateNeutralRef, _
from Plugins.Plugin import PluginDescriptor
from Tools.Directories import resolveFilename, SCOPE_CONFIG,SCOPE_SKIN_IMAGE, SCOPE_CURRENT_SKIN, pathExists
from Plugins.GP5.geminilocale.gLocale import Log
from skin import loadSkin
from enigma import getDesktop, ePicLoad
from Components.config import ConfigSubsection, ConfigText, ConfigInteger, ConfigOnOff, ConfigSelection, ConfigDirectory
#from Tools.PiconResolver import PiconResolver
from Components.Renderer.Picon import Picon as orgPicon
from Components.ServiceList import PiconLoader as orgPiconLoader

from twisted.web.client import downloadPage
from twisted.internet.protocol import ServerFactory
from twisted.internet import reactor
from twisted.protocols import basic

#Global
gpconfset.geminiGlobal = ConfigSubsection()
gpconfset.geminiGlobal.iconpackages = ConfigText(default = 'none')#Pfad zum IconPackage
gpconfset.geminiGlobal.duration_inMin = ConfigOnOff(default=False)#Dauer in Minuten
menu =[("on", _("on")),("off", _("off")),("simple", _("simple"))]
gpconfset.geminiGlobal.EnigmaAnimation = ConfigSelection(default="on", choices = menu)
gpconfset.geminiGlobal.downloaddir = ConfigDirectory(default = '/media/hdd')#Pfad für Downloads
gpconfset.geminiGlobal.download_symbol = ConfigOnOff(default=False)#Download Symbol
gpconfset.geminiGlobal.download_notifi = ConfigOnOff(default=False)#Download Benachrichtigung
menu =[("/root/.cache/gemini", "/root")]
menu.append(("/home/.cache/gemini", "/home"))
menu.append(("/data/.cache/gemini", "/data"))
menu.append(("/media/hdd/.cache/gemini", _("Harddisk")))
menu.append(("none", _("Function disable")))
gpconfset.geminiGlobal.cachedir = ConfigSelection(default="/data/.cache/gemini", choices = menu)#Cachdir
gpconfset.geminiGlobal.removeInfoFile = ConfigOnOff(default=True)#INFO durch NFO ersetzen

#Picplayer
gpconfset.geminiGlobal.pic_slidetimer = ConfigInteger(default=5, limits=(3, 30))#Zeit bis zum nächsten Bild
gpconfset.geminiGlobal.pic_rotate = ConfigOnOff(default=True)#Selbstständig rotieren
gpconfset.geminiGlobal.pic_ani = ConfigOnOff(default=True)#Animation für Picplayer
gpconfset.geminiGlobal.pic_infobar_onstart = ConfigOnOff(default=True)#Infobar bei start
gpconfset.geminiGlobal.pic_stop_plaback = ConfigOnOff(default=False)#Service stoppen
#Movieplayer
gpconfset.geminiGlobal.movie_showbitrate = ConfigOnOff(default=True)
gpconfset.geminiGlobal.onlyTitlebyTS = ConfigOnOff(default=True)
gpconfset.geminiGlobal.movie_loop = ConfigOnOff(default=False)
gpconfset.geminiGlobal.movie_startfirstmark = ConfigOnOff(default=True)
gpconfset.geminiGlobal.movie_showlistcounter = ConfigOnOff(default=False)
gpconfset.geminiGlobal.movie_stop_plaback = ConfigOnOff(default=False)#Service stoppen
gpconfset.geminiGlobal.movie_showbyjump = ConfigOnOff(default=False)#Service stoppen
gpconfset.geminiGlobal.movie_showresttime = ConfigOnOff(default=True)#Restliche Zeit anzeigen
gpconfset.geminiGlobal.movie_cutextension = ConfigOnOff(default=True)#Extensionen abschneiden
gpconfset.geminiGlobal.movie_endtime = ConfigOnOff(default=True)#Wann Endet der Film
gpconfset.geminiGlobal.movie_stopimmediately = ConfigOnOff(default=False)#Sofort bei Filmende stoppen
gpconfset.geminiGlobal.movie_reconnect_after = ConfigInteger(default=5, limits=(0, 15))#Zeit bis zum Reconnect
menu =[("sec", _("Minutes/Seconds"))]
menu.append(("min", _("Minutes")))
menu.append(("hour", _("Hours/Minutes")))
gpconfset.geminiGlobal.movie_showtimes = ConfigSelection(default="sec", choices = menu[:])
#SoundPlayer
gpconfset.geminiGlobal.sound_random = ConfigOnOff(default=False)#Zufall
gpconfset.geminiGlobal.sound_repeat = ConfigOnOff(default=True)#Wiederholen
gpconfset.geminiGlobal.sound_jumptime = ConfigInteger(default=10, limits=(5, 300))
gpconfset.geminiGlobal.sound_seekasnext = ConfigOnOff(default=False)#Spulen ist Titel wählen
gpconfset.geminiGlobal.sound_lastdev = ConfigText(default = 'hw:0,0')#letztes Gerät
gpconfset.geminiGlobal.sound_volumestep = ConfigInteger(default=5, limits=(1, 10))
gpconfset.geminiGlobal.sound_volumelast = ConfigInteger(default=50, limits=(1, 100))
gpconfset.geminiGlobal.sound_systemvolume = ConfigOnOff(default=False)#starte mit System-Lautstärke
gpconfset.geminiGlobal.sound_showresttime = ConfigOnOff(default=True)#Restliche Zeit anzeigen
gpconfset.geminiGlobal.sound_hidetimer = ConfigInteger(default=5, limits=(0, 60))
gpconfset.geminiGlobal.sound_ac3downmixbystart = ConfigOnOff(default=False)#ac3-Downmix ausschalten
gpconfset.geminiGlobal.sound_software_mute = ConfigOnOff(default=True)#Lautstärke immer über Enigma
#BackGround
gpconfset.geminiGlobal.gbackground_staticpic = ConfigDirectory(default = "/usr/lib/enigma2/python/Plugins/GP5/geminicomm/images/sound_back.jpg")
gpconfset.geminiGlobal.gbackground_movie = ConfigDirectory(default = "/usr/share/enigma2/gp4fire.mp4")
gpconfset.geminiGlobal.gbackground_slideshow = ConfigDirectory(default = "/media/hdd")
gpconfset.geminiGlobal.gbackground_slidetimer = ConfigInteger(default=5, limits=(3, 30))#Zeit bis zum nächsten Bild im Background
gpconfset.geminiGlobal.gbackground_sliderandom = ConfigOnOff(default=True)#Zufallsliste
menu =[("staticpic", _("Picture"))]
menu.append(("cover", _("Cover")))
menu.append(("slideshow", _("Slideshow")))
gpconfset.geminiGlobal.gbackground_radiofunc = ConfigSelection(default="staticpic", choices = menu[:])
menu.append(("loop_movie", _("loop movie")))
menu.append(("tv_channel", _("current TV-Channel")))
gpconfset.geminiGlobal.gbackground_func = ConfigSelection(default="staticpic", choices = menu)#Funktion
gpconfset.geminiGlobal.gbackground_infobar_onstart = ConfigOnOff(default=True)#Infobar bei start
gpconfset.geminiGlobal.gbackground_slideshowani = ConfigOnOff(default=True)#Diashow Animationen

if getDesktop(0).size().width() == 2560 and pathExists(GCOMM_PATH + "skin_2560.xml") and isAIOImage:
	loadSkin(GCOMM_PATH + "skin_2560.xml")
elif getDesktop(0).size().width() == 1920 and pathExists(GCOMM_PATH + "skin_1920.xml"):
	loadSkin(GCOMM_PATH + "skin_1920.xml")
else:
	loadSkin(GCOMM_PATH + "skin.xml")

loadSkinHelpVariables()
setEnigma2Animation()
CreateDir("/data/piconpool/netcastpicon")
CreateDir("/data/piconpool/gemini")
CreateDir(GetGeminiCachdir()+"/epgpics")

#---------------------------------------------------------------------------------------

class GP4Protocol(basic.LineReceiver):
	def lineReceived(self, line):
		data=line.split('-',1)
		if data and len(data)==2:
			ret=gcommevent.startEvents(data[0],data[1])
			if ret and len(ret)>0:
				self.transport.write("%s\n" %ret)
		self.transport.loseConnection()

#---------------------------------------------------------------------------------------

def _mySearchPicon(self,serviceName, widgetpath):
	#Log.e("++++++++++++++++++++++++++++++++++++++++++++++")
	refname,channelname = CreateNeutralRef(serviceName)
	#Log.e("refname=%s" %(refname))
	#Picons über geminiwidgets gesetzt
	if GEMINIWIDGETS:
		if widgetpath=="picon":
			filename="%s/%s.png" %(gpconfset.gwidgets.picon_channel.getValue(),refname)
			if pathExists(filename):
				self.nameCache[refname] = filename
				return filename
			else:#weil es in den Picon Paketen auch Stream-Picons gibt
				xRef = refname.split('_')
				if len(xRef):
					xRef[0]='4097'
					filename="%s/%s.png" %(gpconfset.gwidgets.picon_channel.getValue(),'_'.join(xRef))
					if pathExists(filename):
						self.nameCache[refname] = filename
						return filename
		elif widgetpath=="picon_oled" or widgetpath=="picon_50x30":
			filename="%s/%s.png" %(gpconfset.gwidgets.picon_display.getValue(),refname)
			if pathExists(filename):
				self.nameCache[refname] = filename
				return filename
	
	#Netcast
	filename="/data/piconpool/netcastpicon/%s.png" %refname
	if pathExists(filename):
		self.nameCache[refname] = filename
		return filename
	filename="/data/piconpool/netcastpicon/%s.jpg" %refname
	if pathExists(filename):
		self.nameCache[refname] = filename
		return filename

	#Sonstige
	filename=CreateRealFileType("/data/piconpool/gemini/%s" %refname)
	if filename and pathExists(filename):
		self.nameCache[refname] = filename
		return filename
	return ""
	
def myPiconLoader(self, sRef):#from Components.ServiceList import PiconLoader
	filename=_mySearchPicon(self, sRef, "picon")
	#Log.e("f=%s" %filename)
	if filename=="":
		filename = resolveFilename(SCOPE_CURRENT_SKIN, "picon_default_csp.png")
		if not pathExists(filename):
			filename = resolveFilename(SCOPE_CURRENT_SKIN, "picon_default.png")
			if not pathExists(filename):
				filename = resolveFilename(SCOPE_SKIN_IMAGE, "skin_default/picon_default.png")
		if pathExists(filename):
			self.nameCache["default"] =filename
	return filename

def myfindPicon(self, serviceName):#from Components.Renderer.Picon import Picon
	filename = _mySearchPicon(self, serviceName, self.path)
	
	if filename:
		return filename
	#original code
	for path in self.searchPaths:
		pngname = (path % self.path) + serviceName + ".png"
		if pathExists(pngname):
			return pngname
	return ""

#---------------------------------------------------------------------------------------

def mainstart(**kwargs):
	if kwargs['reason']==0:
		#Eigene Socket erstellen
		try:
			import os
			os.remove("/tmp/.cache/gemini/.geminisock")
		except:
			pass
		
		factory = ServerFactory()
		factory.protocol = GP4Protocol
		reactor.listenUNIX("/tmp/.cache/gemini/.geminisock",factory)
		Log.i("create geminisock")
		
		CheckCacheDir()
		#Picons umbiegen
		if GEMINIWIDGETS and gpconfset.gwidgets.piconfolderOnOFF.getValue():
			orgPicon.findPicon = myfindPicon
			orgPiconLoader.findPicon = myPiconLoader
			
			try:#allein wegen Oled_Picon
				from Components.Renderer.Oled_Picon import Oled_Picon
				Oled_Picon.findPicon = myfindPicon
			except:
				pass
	else:
		if GCOMM_DEBUG:
			Log.e("save %s" %GEMINICONFIGFILE)
		gpconfset.save()
		gpconfset.saveToFile(GEMINICONFIGFILE)
		StoppAbortDownloadThread[1]=True
		gcommthread.stopThread()
		
def assistancsstart(session, **kwargs):
	if PLUGINASSIFOUND:
		import os
		from Plugins.Extensions.PluginAssistance.mainscreen import directOpenPluginAssistance
		class TMPclass(object):
			def __init__(self, session):
				self.session = session
		directOpenPluginAssistance(TMPclass(session),SetExtern=os.path.join(GCOMM_PATH+"jsonhelp"))
		
def ParserStart(reason, **kwargs):
	if reason==0 and "session" in kwargs:
		from linkparser import contentparser
		contentparser.SetLinkParserSession(kwargs['session'])

def Plugins(**kwargs):
	list=[]
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART,fnc=mainstart))
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_SESSIONSTART,fnc=ParserStart, needsRestart = True))
	#list.append(PluginDescriptor(name=_("Basics for GP4.1"), icon="images/gp_icon.svg", where=PluginDescriptor.WHERE_PLUGINMENU,fnc=assistancsstart))
	return list
