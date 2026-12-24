# -*- coding: utf-8 -*-
from Plugins.GP5.geminilocale.gLocale import _
from .gcommtools import myLoadPixmap, GCOMM_IMAGES, Log, cleanModul, GCOMM_DEBUG, DisplaySetup, searchAnimation, pathExists, pathRemove, gpconfset

from Screens.Screen import Screen
from Screens.VirtualKeyBoard import VirtualKeyBoard

from Components.ActionMap import ActionMap, NumberActionMap
from Components.ScrollLabel import ScrollLabel
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.Sources.List import List
from Components.Pixmap import Pixmap
from Components.ProgressBar import ProgressBar
from Components.Sources.Progress import Progress
from Components.config import config, ConfigDirectory, ConfigText, ConfigSelection, NoSave, ConfigSelection, getConfigListEntry

from Components.ConfigList import ConfigListScreen
from Components.AVSwitch import AVSwitch

from Tools.BoundFunction import boundFunction
from Tools.NumericalTextInput import NumericalTextInput
from skin import parseColor, skinGlobals

import ast, os

from enigma import ePoint, eSize, eTimer, eRCInput, getPrevAsciiCode, getDesktop, ePicLoad

#-------------------------------LCD--------------------------------------

class GPSummary2Label(Screen):
	def __init__(self, session, parent):
		Screen.__init__(self, session, parent = parent)
		self.skinName = self.__class__.__name__
		self["LabelLCDTitle"] = StaticText()
		self["LabelLCDInfo"] = StaticText()
		self["LabelLCD_BG"] = Label()
		
class GPSummaryProgress(Screen):
	def __init__(self, session, parent):
		Screen.__init__(self, session, parent = parent)
		self.skinName = self.__class__.__name__
		self["LabelLCDTitle"] = StaticText()
		self["LabelLCDInfo"] = StaticText()
		self["LabelLCD_BG"] = Label()
		self["Progress"] = Progress()
		
class GPSummary2LabelPic(Screen):
	def __init__(self, session, parent):
		Screen.__init__(self, session, parent = parent)
		self.skinName = self.__class__.__name__
		self["LabelLCDTitle"] = StaticText()
		self["LabelLCDInfo"] = StaticText()
		self["LabelLCD_BG"] = Label()
		self["PictureLCD"] = Pixmap()
		
class GPSummarySound(Screen):
	def __init__(self, session, parent):
		Screen.__init__(self, session, parent = parent)
		self.skinName = self.__class__.__name__
		self["LabelLCDTitle"] = StaticText()
		self["LabelLCDInfo"] = StaticText()
		self["LabelLCD_BG"] = Label()
		self["PictureLCD"] = Pixmap()
		self["LabelLCDCount"] = StaticText()
		self["LabelLCDTime"] = StaticText()
		self["Progress"] = Progress()
		
class GPSummaryMovie(Screen):
	def __init__(self, session, parent):
		Screen.__init__(self, session, parent = parent)
		self.skinName = "GPSummaryMovie_v2"
		self["LabelLCDTime"] = StaticText()
		self["LabelLCDTitle"] = StaticText()
		#self["LabelLCD_BG"] = Label()
		self["PictureLCD"] = Pixmap()
		
class GPSummaryPicture(GPSummaryProgress):
	def __init__(self, session, parent):
		GPSummaryProgress.__init__(self, session, parent)
		self.skinName = [self.__class__.__name__,"GPSummaryProgress"]
		self["PictureLCD"] = Pixmap()
		
#-------------------------------StopEnigmaService--------------------------------------

class StopEnigmaPlayback(object):
	def __init__(self, session, stopplayback):
		self.stopplayback = stopplayback
		self.lasteservice = session.nav.getCurrentlyPlayingServiceReference()
		if stopplayback:
			session.nav.stopService()
			
	def RestartEnigmaService(self):
		if self.stopplayback:
			self.session.nav.playService(self.lasteservice,forceRestart=True)

#-------------------------------Spinner--------------------------------------

class GeminiSpinner(object):
	def __init__(self,threadfunction,exLogo=None, WidgetName=None):
		self.WidgetName=WidgetName or "LogoSpinner"
		if exLogo:
			self.GeminiLogo=exLogo
		else:
			self.GeminiLogo=myLoadPixmap("gemini_logo.svg", GCOMM_IMAGES)
		self.SpinnerTimer = eTimer()
		self.SpinnerTimer.callback.append(self.nextSpinner) if hasattr(self.SpinnerTimer, 'callback') else setattr(self, '_tconn', self.SpinnerTimer.timeout.connect(self.nextSpinner))
		self.SpinnerCounter=0
		self.SpinnerList=[]
		self.__threadfunction=threadfunction
		
	def setSpinnerLogo(self):
		if self.__threadfunction.getRunning():
			self.nextSpinner()
		else:
			self[self.WidgetName].setPixmap(self.GeminiLogo)
			self.SpinnerTimer.stop()
			self.SpinnerCounter=0

	def nextSpinner(self):
		#Log.e(self.SpinnerCounter)
		if len(self.SpinnerList)==0:
			try:
				path="/usr/share/enigma2/skin_default/spinner"
				for i in range(1, 20):
					png = "%s/wait%d.png" %(path,i)
					if pathExists(png):
						self.SpinnerList.append(myLoadPixmap(png, "/"))
			except Exception as e:
				Log.e(e)
				
			if len(self.SpinnerList)==0:
				Log.e("Spinner not found")
				self.SpinnerList.append(self.GeminiLogo)
				
		self[self.WidgetName].setPixmap(self.SpinnerList[self.SpinnerCounter])
		self.SpinnerCounter+=1
		if self.SpinnerCounter>=len(self.SpinnerList):
			self.SpinnerCounter=0
		self.SpinnerTimer.start(100)
		
	def CheckBGAction(self, data):
		if self.__threadfunction.getRunning()==False:
			self.setSpinnerLogo()
		self.InternBGAction(data)#Funktionen die ausgeführt werden sollen nach ThreadFunktion

#---------------------------------------GeminiTBox---------------------------------------------

class GeminiTBox(Screen):
	IS_DIALOG=True
	def __init__(self, session, text, titletext=_("Message"), skinname="GeminiTBoxSmall", BorderColor="#aaaaaa", iconPic=None, extraExit="exit", goEnd=None, iconPicDecode=False):
		Screen.__init__(self, session)
		self.skinName = skinname
		self.__BorderColor=BorderColor
		self.__skinname=skinname
		self.__iconPic=iconPic
		self.__titletext=titletext
		self.__goEnd=goEnd
		self.__iconPicDecode=iconPicDecode
		
		self["ScrollLabel"] = ScrollLabel(text)
		self["InfoLabel"] = Label(self.__titletext)
		self["Icon"] = Pixmap()
		
		self["actions"] = ActionMap(["GActions"], 
		{
			"exit": self.KeyExit,
			"ok": self.KeyExit,
			"up": self["ScrollLabel"].pageUp,
			"left": self["ScrollLabel"].pageUp,
			"down": self["ScrollLabel"].pageDown,
			"right": self["ScrollLabel"].pageDown,
			extraExit: self.KeyExit,
		}, -1)

		self.onLayoutFinish.append(self.__firstStart)
		self.__timer = eTimer()
		self.__timer.callback.append(self.__layoutFinished) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__layoutFinished))
		self.__timer.start(100,True)
		
		self.picLoads = ePicLoad()
		self.picLoads_conn = self.picLoads.PictureData.connect(self.__paintIconPic)
		
	def createSummary(self):
		return GPSummary2Label
		
	def __firstStart(self):
		try:
			_defskin = config.skin.primary_skin.getValue()
			if "Default-HD" in _defskin or "Default-FHD" in _defskin or _defskin=="skin.xml":
				self.instance.setBackgroundColor(parseColor(self.__BorderColor))
			if self.__iconPic:
				if self.__iconPicDecode:
					iconside=self["Icon"].instance.size()
					sc = AVSwitch().getFramebufferScale()
					self.picLoads.setParameters(iconside,eSize(sc[0],sc[1]),False,0,0xffffff)
					self.picLoads.startDecode(self.__iconPic)
				else:
					self["Icon"].instance.setPixmap(self.__iconPic)
		except Exception as e:
			Log.e(e)
			
	def __paintIconPic(self, info):
		ptr = self.picLoads.getData()
		if ptr != None:
			self["Icon"].setPixmap(ptr)

	def __layoutFinished(self):
		if self.__goEnd:
			self["ScrollLabel"].lastPage()
		self.session.summary["LabelLCD_BG"].instance.setBackgroundColor(parseColor(self.__BorderColor))
		self.session.summary["LabelLCD_BG"].instance.setText(" ")
	
	def KeyExit(self):
		del self.picLoads
		del self.picLoads_conn
		self.close()
		#cleanModul(__name__,GCOMM_DEBUG)

#---------------------------------------GeminiCBox---------------------------------------------

class GeminiCBox(Screen):
	IS_DIALOG=True
	def __init__(self, session, list, text=_("Please select a option"), skinname=None, BorderColor="#aaaaaa", SelectionPicture="cursor_neutral.svg", iconPic=None, extraExit="exit", withPicture=False, setIndex=0, JumpChar=False, ExternExit=None):
		#self.skin = tskin
		Screen.__init__(self, session)
		if withPicture:
			self.skinName = "GeminiCBoxWithPic"
		else:
			self.skinName = "GeminiCBox"
			seppic = myLoadPixmap("div-h.svg",GCOMM_IMAGES)

		self.__BorderColor=BorderColor
		self.__SelectionPicture=SelectionPicture
		self.__skinname=skinname
		self.__iconPic=iconPic
		self.__titletext=text
		self.__setIndex=setIndex
		self.__JumpChar=JumpChar
		self.__ExternExit=ExternExit
		if self.__JumpChar:
			rcinput = eRCInput.getInstance()
			rcinput.setKeyboardMode(rcinput.kmAscii)
		
		self["actions"] = NumberActionMap(["GActions","InputAsciiActions"],
		{
			"gotAsciiCode": self.__keyAsciiCode,
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"up": self.KeyUp,
			"down": self.KeyDown,
			"ok": self.KeyOk,
			"exit": self.KeyExit,
			extraExit: self.KeyExit,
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
		}, -1)
		
		self["InfoLabel"] = Label(self.__titletext)
		self["list"] = List()
		self["Icon"] = Pixmap()
		self["list"].enableWrapAround=True
		
		mlist=[]
		for x in list:
			if withPicture:
				mlist.append((x[0], x[1], x[2]))
			else:
				if isinstance(x,str):
					if len(x):
						mlist.append((x, x, None))
				else:
					if isinstance(x[1],str) and x[1]=="----":
						mlist.append((x, x[0], seppic))
					else:
						mlist.append((x, x[0], None))
		self["list"].setList(mlist)
		self["list"].onSelectionChanged.append(self.__selectionChanged)

		self.onLayoutFinish.append(self.__firstStart)
		self.__timer = eTimer()
		self.__timer.callback.append(self.__layoutFinished) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__layoutFinished))
		self.__timer.start(100,True)
		
		self.onClose.append(self.__onClose)
		
	def __onClose(self):
		if self.__JumpChar:
			rcinput = eRCInput.getInstance()
			rcinput.setKeyboardMode(rcinput.kmNone)
		
	def __onKeyChar(self,number):
		if self.__JumpChar:
			if len(self["list"].list)>1:
				self.__CharMess=self.session.openWithCallback(self.JumpToCharPos,CharJump,number)
		
	def __keyAsciiCode(self):
		if self.__JumpChar:
			unichar = unichr(getPrevAsciiCode())
			charstr = unichar.encode("utf-8")
			self.JumpToCharPos(charstr.upper())
		
	def JumpToCharPos(self,char):
		index=0
		for x in self["list"].list:
			try:
				if isinstance(x[0][0],str):
					if x[0][0][0].upper()==char:
						print(x[0][0])
						break
			except Exception as e:
				Log.e(e)
			index+=1
		if index>0:
			self["list"].setIndex(index)
		
	def createSummary(self):
		return GPSummary2Label
		
	def __selectionChanged(self):
		sel = self["list"].current
		if sel:
			if self.session.summary.get("LabelLCDInfo"):
				if isinstance(sel[0],str):
					self.session.summary["LabelLCDInfo"].setText(sel[0])
				else:
					self.session.summary["LabelLCDInfo"].setText(sel[0][0])
		
	def __firstStart(self):
		try:
			_defskin = config.skin.primary_skin.getValue()
			if "Default-HD" in _defskin or "Default-FHD" in _defskin or _defskin=="skin.xml":
				self["list"].master.downstream_elements.instance.setSelectionPicture(myLoadPixmap(self.__SelectionPicture,GCOMM_IMAGES))
				self.instance.setBackgroundColor(parseColor(self.__BorderColor))
				
				if self.__iconPic:
					self["Icon"].instance.setPixmap(self.__iconPic)

			if self.__skinname in skinGlobals:
				val = ast.literal_eval(skinGlobals[self.__skinname])
				if "x" in val and 'y' in val:
					self.instance.move(ePoint(val['x'], val['y']))
				if "w" in val and 'h' in val:
					self.instance.resize(eSize(val['w'], val['h']))
		except Exception as e:
			Log.e(e)

	def __layoutFinished(self):
		self.__selectionChanged()
		self["list"].setIndex(self.__setIndex)
		try:
			self.session.summary["LabelLCDTitle"].setText(self.__titletext)
			self.session.summary["LabelLCD_BG"].instance.setBackgroundColor(parseColor(self.__BorderColor))
			self.session.summary["LabelLCD_BG"].instance.setText(" ")
		except:
			pass
		
	def KeyUp(self):
		if self["list"].count()>0:
			while True:
				self["list"].selectPrevious()
				if str(self["list"].getCurrent()[0][1]) != "----":
					break
		
	def KeyDown(self):
		if self["list"].count()>0:
			while True:
				self["list"].selectNext()
				if str(self["list"].getCurrent()[0][1]) != "----":
					break
					
	def KeyLeft(self):
		if self["list"].count()>0:
			self["list"].pageUp()
			while True:
				if str(self["list"].getCurrent()[0][1]) == "----":
					self["list"].selectPrevious()
				else:
					break
		
	def KeyRight(self):
		if self["list"].count()>0:
			self["list"].pageDown()
			while True:
				if str(self["list"].getCurrent()[0][1]) == "----":
					self["list"].selectNext()
				else:
					break
		
	def KeyOk(self):
		sel = self["list"].getCurrent()
		if sel:
			self.KeyExit(sel[0])
		
	def KeyExit(self,val=None):
		if self.__ExternExit:
			self.__ExternExit(self.session,val)
		self.close(val)
		#cleanModul(__name__,GCOMM_DEBUG)

#--------------------------------------------Pakete installieren--------------------------------------------

def startPackageInstall(session,package,val=None,local=False):#val is ja oder nein
	def _CallbackAsk(ret=False):
		if ret:
			from Screens.Standby import TryQuitMainloop
			session.open(TryQuitMainloop, 3)
	
	def _restartMessage(val=False):
		session.openWithCallback(_CallbackAsk, GPMessagebox, _("Restart Enigma required, execute?"), default=True)
	
	if val:
		cmdList = []
		try:
			from Plugins.GP5.geminiaddonmanager.gaddontools import IPKG_INSTALL_LOCAL, IPKG_UPDATE, IPKG_INSTALL, IPKG_REPAIR
			from Plugins.GP5.geminiaddonmanager.gaddonsIpkg import ScreenIpkg
			cmdList.append((IPKG_UPDATE,None))
			if local:
				cmdList.append((IPKG_INSTALL_LOCAL,package))
				cmdList.append((IPKG_REPAIR,""))
			else:
				cmdList.append((IPKG_INSTALL,package))
			session.openWithCallback(_restartMessage, ScreenIpkg, cmdList)
		except:
			from Screens.Ipkg import Ipkg
			from Components.Ipkg import IpkgComponent
			cmdList.append((IpkgComponent.CMD_UPDATE, { "use_maintainer": False, "test_only": False }))
			cmdList.append((IpkgComponent.CMD_INSTALL, { "package": package }))
			session.openWithCallback(_restartMessage, Ipkg, cmdList)

#--------------------------------------------CharJump--------------------------------------------

class CharJump(Screen):
	IS_DIALOG=True
	def __init__(self, session, startnumber, char=u'123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
		self.skinName = self.__class__.__name__
		Screen.__init__(self, session)
		self["text"] = Label()

		#rcinput = eRCInput.getInstance()
		#rcinput.setKeyboardMode(rcinput.kmAscii)

		self.numericalTextInput = NumericalTextInput(self.__closeTimer)
		self.numericalTextInput.setUseableChars(char)

		self["NumberActions"] = NumberActionMap(["NumberActions", "InputAsciiActions"],
		{
			"gotAsciiCode": self.__keyAsciiCode,
			"1": self.__keyNumberGlobal,
			"2": self.__keyNumberGlobal,
			"3": self.__keyNumberGlobal,
			"4": self.__keyNumberGlobal,
			"5": self.__keyNumberGlobal,
			"6": self.__keyNumberGlobal,
			"7": self.__keyNumberGlobal,
			"8": self.__keyNumberGlobal,
			"9": self.__keyNumberGlobal,
			"0": self.__keyNumberGlobal
		}, -1)
		self.charstr = ""
		#self.onClose.append(self.__onClose)
		self.__keyNumberGlobal(startnumber)

	#def __onClose(self):
	#	rcinput = eRCInput.getInstance()
	#	rcinput.setKeyboardMode(rcinput.kmNone)

	def __keyAsciiCode(self):
		unichar = unichr(getPrevAsciiCode())
		self.charstr = unichar.encode("utf-8")
		if len(self.charstr):
			self["text"].setText(self.charstr)
			
	def __keyNumberGlobal(self, number):
		unichar = self.numericalTextInput.getKey(number)
		if unichar is not None:
			self.charstr = unichar.encode("utf-8")
			if len(self.charstr):
				self["text"].setText(self.charstr)
				
	def __closeTimer(self):
		self.close(self.charstr)

#--------------------------------------------Setup--------------------------------------------

class GeminiSetupSmall(Screen, ConfigListScreen, DisplaySetup):
	IS_DIALOG=True
	def __init__(self, session, clist, exLogo=None, exTitle=None, showMenu=False, exText=None):
		Screen.__init__(self, session)
		self.skinName = ["GeminiSetup_Small"]
		self.onChangedEntry = [ ]
		self.exLogo = exLogo
		self.exTitle = exTitle
		self.showMenu = showMenu
		self.__okIcon=myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES)
		self.__txtIcon=myLoadPixmap("txt_neutral.svg",GCOMM_IMAGES)
		self.__lrIcon=myLoadPixmap("left_right_neutral.svg",GCOMM_IMAGES)

		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["GreenLabel"] = Label(exText or _("Save"))

		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.keyCancel,
			"ok": self.KeyOk,
			"blue": self.KeyBlue,
			"menu": self.KeyBlue,
			"green": self.KeyGreen,
			"yellow": self.KeyYellow,
			"red": self.KeyRed,
			"text" : self.__actionVirtualAscii
		}, -1)

		ConfigListScreen.__init__(self, clist, session = session, on_change = self.changedEntry)
		self.onLayoutFinish.append(self.layoutFinished)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
	def __actionVirtualAscii(self):
		sel = self["config"].getCurrent()
		if sel and len(sel)<3:
			if isinstance(sel[1],ConfigText):
				self.KeyText()
		
	def __listchangednow(self):
		sel = self["config"].getCurrent()
		if self.showMenu:
			self["Icon0"].hide()
		else:
			self["Icon1"].hide()
		
		if sel and len(sel)>=3 and isinstance(sel[1],ConfigDirectory):
			if self.showMenu:
				self["Icon0"].setPixmap(self.__okIcon)
				self["Icon0"].show()
			else:
				self["Icon1"].setPixmap(self.__okIcon)
				self["Icon1"].show()
		elif sel and len(sel)==2 and isinstance(sel[1],ConfigText):
			if self.showMenu:
				self["Icon0"].setPixmap(self.__txtIcon)
				self["Icon0"].show()
			else:
				self["Icon1"].setPixmap(self.__txtIcon)
				self["Icon1"].show()
		elif sel and len(sel)==2 and isinstance(sel[1],ConfigSelection):
			if self.showMenu:
				self["Icon0"].setPixmap(self.__lrIcon)
				self["Icon0"].show()
			else:
				self["Icon1"].setPixmap(self.__lrIcon)
				self["Icon1"].show()

	def layoutFinished(self):
		if self.exLogo:
			self["Logo"].setPixmap(self.exLogo)
		else:
			self["Logo"].setPixmap(myLoadPixmap("gemini_logo.svg",GCOMM_IMAGES))

		if self.showMenu:
			self["Icon1"].setPixmap(myLoadPixmap("menu_blue.svg",GCOMM_IMAGES))
		
		if self.exTitle:
			self.setTitle(self.exTitle)
		
	def KeyOk(self):
		sel = self["config"].getCurrent()
		if len(sel)>=3 and isinstance(sel[1],ConfigDirectory):
			self.__selItem = sel[1]
			self.__showFiles = sel[2]
			
			if self.__showFiles==False:#Bei Ordnern
				default = self.__selItem.getValue()+"/"
			else:
				default = self.__selItem.getValue()
			
			matchingPattern=None
			if len(sel)==4:
				matchingPattern=sel[3]

			from SmallFileBrowser import SmallFileBrowser
			self.session.openWithCallback(self.callbackSmallFileBrowser, SmallFileBrowser, default, showFiles=self.__showFiles, matchingPattern=matchingPattern, custom_animation=searchAnimation("gcomm_file_browser"))

	def callbackSmallFileBrowser(self,dest=None):
		if dest:
			if self.__showFiles==False:#Bei Ordnern
				self.__selItem.setValue(dest[:-1])
			else:
				self.__selItem.setValue(dest)

	def KeyGreen(self):
		#changed=self["config"].isChanged()
		ConfigListScreen.saveAll(self)
		self.close(True)
		
	def KeyBlue(self):
		pass
		
	def KeyYellow(self):
		pass
		
	def KeyRed(self):
		pass

#--------------------------------------------QR-Codes--------------------------------------------

import qrcode

class QRscreen(Screen):
	QRPIC="/tmp/.qrcode.png"
	def __init__(self, session, text):
		scwidth=getDesktop(0).size().width()
		self.skin = """<screen name="QRscreen" position="center,center" size="%(w)d,%(h)d" title=" " flags="wfNoBorder"><widget name="qrpic" position="0,0" size="%(w)d,%(h)d" backgroundColor="#000000"/></screen>""" %{"w" : scwidth/3,"h" : scwidth/3}
		Screen.__init__(self, session)
		
		self["actions"] = ActionMap(["GActions"],
		{
			"ok": self.KeyExit,
			"exit": self.KeyExit
		}, -1)
		
		self["qrpic"] = Pixmap()
		self.text=text
		self.onLayoutFinish.append(self.__smallStart)
		
	def __smallStart(self):
		try:
			qr = qrcode.QRCode(version=1,error_correction=qrcode.constants.ERROR_CORRECT_L,box_size=20,border=4,)
			qr.add_data(self.text)
			qr.make(fit=True)
			img = qr.make_image(fill_color="black", back_color="white")
			img.save(self.QRPIC)
		
			self["qrpic"].setPixmap(myLoadPixmap(self.QRPIC,"/"))
		except Exception as e:
			Log.e(e)

	def KeyExit(self):
		pathRemove(self.QRPIC)
		self.close()
		
def QRscreenLister(session,qrlist,skinname="gcommanderlist_icon0",text=_("Select a App")):
	def Callback(what=None):
		if what is None:
			return
		session.open(QRscreen, what[1])

	if skinname=="gcommanderlist_icon0":
		SelectionPicture="cursor_red.svg"
		BorderColor=extraExit="red"
		iconPic=myLoadPixmap("qrcode_red.svg", GCOMM_IMAGES)
	else:
		SelectionPicture="cursor_green.svg"
		BorderColor=extraExit="green"
		iconPic=myLoadPixmap("qrcode_green.svg", GCOMM_IMAGES)
		
	session.openWithCallback(Callback, GeminiCBox, text=text, list=qrlist, BorderColor=BorderColor, SelectionPicture=SelectionPicture, iconPic=iconPic, extraExit=extraExit, skinname=skinname, custom_animation=searchAnimation(skinname))

#--------------------------------------------gUniSetup--------------------------------------------

class gUniSetup(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session, redname=None, greenname=None, title=None, entry0=None, entry1=None, limits=None, fixed_size=False):
		Screen.__init__(self, session)
		self.skinName = [self.__class__.__name__, "Setup" ]
		self.setup_title = title or _("Settings")
		self.onChangedEntry = []
		
		self["actions"] = ActionMap(["SetupActions"],
			{
				"cancel": self.keyCancel,
				"save": self.mykeySave,
				"ok": self.mykeySave,
			}, -3)

		self["key_red"] = StaticText(redname or _("Cancel"))
		self["key_green"] = StaticText(greenname or _("OK"))
		
		self.list = []
		if entry0 and len(entry0)==2:#Textfeld
			gpconfset.geminiGlobal.entry0 = NoSave(ConfigText(default = entry0[1], fixed_size=fixed_size))
			if limits is not None:
					gpconfset.geminiGlobal.entry0.setUseableChars(limits)
			self.list.append(getConfigListEntry(entry0[0], gpconfset.geminiGlobal.entry0))
		if entry1 and len(entry1)==3:#SelectionFeld
			gpconfset.geminiGlobal.entry1 = NoSave(ConfigSelection(default = entry1[1], choices = entry1[2]))
			self.list.append(getConfigListEntry(entry1[0], gpconfset.geminiGlobal.entry1))
		
		ConfigListScreen.__init__(self, self.list, session = session, on_change = self.changedEntry)
		self.onLayoutFinish.append(self.layoutFinished)

	def layoutFinished(self):
		self.setTitle(self.setup_title)
		
	def mykeySave(self):
		if len(self.list)==1:
			self.close(gpconfset.geminiGlobal.entry0.value)
		else:
			self.close(gpconfset.geminiGlobal.entry0.value, gpconfset.geminiGlobal.entry1.value)
			

#--------------------------------------------gUniSetup--------------------------------------------

class GPMessagebox(Screen):
	IS_DIALOG=True
	def __init__(self, session, mess, logo=None, default=None, timeout=None, blockkeys=False, iserror=None):
		#self.skin=testskin
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__

		if blockkeys:
			timeout=50
		self.__mess=mess
		
		self["actions"] = ActionMap(["OkCancelActions", "DirectionActions"],
		{
			"ok": self.KeyOk,
			"cancel": self.KeyExit,
			"left": self.KeyLeft,
			"right": self.KeyRight
		}, -1)

		self["text"] = Label()
		self["NoSel"] = Label()
		self["YesSel"] = Label()
		self["Logo"] = Pixmap()
		self["YesButton"] = Pixmap()
		self["NoButton"] = Pixmap()
		self["Counter"] = Label()
		self["Backlabel"] = Label()

		self.__blockkeys=blockkeys
		self.__timerout=timeout
		self.set=default
		self.iserror=iserror
		self.__Logo=logo
		if self.iserror and not self.__timerout:
			self.__timerout=5
		self.__counter=self.__timerout
		if not self.__Logo:
			if self.set==None:
				self.__Logo=myLoadPixmap("info_neutral.svg", GCOMM_IMAGES)
			else:
				self.__Logo=myLoadPixmap("question.svg", GCOMM_IMAGES)
		
		self.onFirstExecBegin.append(self.__firstStart)
		self.Timer = eTimer()
		self.Timer.callback.append(self.TimeOut) if hasattr(self.Timer, 'callback') else setattr(self, '_tconn', self.Timer.timeout.connect(self.TimeOut))
		
	def createSummary(self):
		return GPSummary2LabelPic
		
	def __setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
			if isinstance(self.session.summary.get(what),Pixmap):
				self.session.summary[what].setPixmap(value)
		except:
			pass
		
	def __firstStart(self):
		#Logo
		if self.iserror:
			errorLogo=myLoadPixmap("error.svg", GCOMM_IMAGES)
			self.__setLCDWidgets("PictureLCD",errorLogo)
			self["Logo"].setPixmap(errorLogo)
		else:
			self.__setLCDWidgets("PictureLCD",self.__Logo)
			self["Logo"].setPixmap(self.__Logo)
		#Buttons
		self["YesButton"].setPixmap(myLoadPixmap("yes.svg", GCOMM_IMAGES))
		self["NoButton"].setPixmap(myLoadPixmap("no.svg", GCOMM_IMAGES))
		#Text
		self.SetMessText(self.__mess)
		self.UpdateScreen()
		
		if self.__timerout:
			self.Timer.start(1000,True)
			
	def SetTimer(self,val):
		self.__timerout=self.__counter=val
		self.Timer.start(1000,True)
		
	def SetMessText(self,text):
		self["text"].setText(text)
		self.__setLCDWidgets("LabelLCDTitle",text)
		
	def SetError(self,text):
		self.SetMessText("%s: %s" %(_("Error"),text))
		self.SetTimer(5)
		self.__blockkeys=False
		self["Logo"].setPixmap(myLoadPixmap("error.svg", GCOMM_IMAGES))
			
	def TimeOut(self):
		if self.__counter<=1:
			self.close(None)
		else:
			self.__counter-=1
			self["Counter"].setText(str(self.__counter))
			self.__setLCDWidgets("LabelLCDInfo",str(self.__counter))
			self.Timer.start(1000,True)

	def UpdateScreen(self):
		self["Counter"].setText("")
		if self.set==True:
			self["NoSel"].hide()
			self["YesSel"].show()
			self["Backlabel"].show()
		elif self.set==False:
			self["NoSel"].show()
			self["YesSel"].hide()
			self["Backlabel"].show()
		else:
			self["NoSel"].hide()
			self["YesSel"].hide()
			self["YesButton"].hide()
			self["NoButton"].hide()
			self["Backlabel"].hide()

	def KeyLeft(self):
		if self.set is not None and not self.__blockkeys:
			self.Timer.stop()
			self.set=True
			self.UpdateScreen()

	def KeyRight(self):
		if self.set is not None and not self.__blockkeys:
			self.Timer.stop()
			self.set=False
			self.UpdateScreen()

	def KeyOk(self):
		if not self.__blockkeys:
			self.KeyExit(self.set)

	def KeyExit(self,val=None):
		if not self.__blockkeys:
			self.close(val)
