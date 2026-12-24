# -*- coding: utf-8 -*-
from .gwidgetstools import *
from .gwidgetstools import _
from .gVersion import gVersion
from plugin import gwidgets

from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import config, getConfigListEntry, ConfigSelection, NoSave
from Components.Pixmap import MultiPixmap, Pixmap
from Components.Label import Label

from enigma import eConsoleAppContainer, quitMainloop

#---------------------------------------------------------------------------------
class WidgetsSetup(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = "GeminiSetup_Small"
		self.onChangedEntry = [ ]
		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["GreenLabel"] = Label(_("Save"))

		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.KeyExit,
			"ok": self.KeyOk,
			#"blue": self.KeyBlue,
			#"menu": self.KeyBlue,
			"green": self.KeyGreen
		}, -1)
		
		#---------
		default = "none"
		menu =[("none", _("Default"))]
		try:
			for name in os.listdir("/usr/share/enigma2/iconpackages/"):
				menu.append((name, name))
				if name==gpconfset.geminiGlobal.iconpackages.getValue():
					default = name
		except:
			pass
		gpconfset.geminiGlobal.tempIconpack = NoSave(ConfigSelection(default=default, choices = menu))
		gpconfset.geminiGlobal.tempok1 = NoSave(ConfigSelection(default="none", choices = [("none", _("Press OK"))]))
		gpconfset.geminiGlobal.tempok2 = NoSave(ConfigSelection(default="none", choices = [("none", _("Press OK"))]))
		gpconfset.geminiGlobal.tempok3 = NoSave(ConfigSelection(default="none", choices = [("none", _("Press OK"))]))
		
		ConfigListScreen.__init__(self, list=[], session = self.session, on_change = self.changedEntry)
		self.onLayoutFinish.append(self.layoutFinished)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
	def __listchangednow(self):
		self.__selItem = self["config"].getCurrent()[1]
		if self.__selItem == gpconfset.gwidgets.picon_display or self.__selItem == gpconfset.gwidgets.picon_channel or self.__selItem == gpconfset.geminiGlobal.tempok1 or self.__selItem == gpconfset.geminiGlobal.tempok2 or self.__selItem == gpconfset.geminiGlobal.tempok3:
			self["Icon1"].show()
		else:
			self["Icon1"].hide()
		
	def KeyExit(self):
		self.close()
		cleanModul(__name__,GWIDGETSDEBUG)
		
	def KeyGreen(self):
		changed=self["config"].isChanged()
		if changed:
			gpconfset.gwidgets.save()
			#iconpackagepath
			gpconfset.geminiGlobal.iconpackages.setValue(gpconfset.geminiGlobal.tempIconpack.getValue())
			#Channeloffset
			if mEInfobar.DMMskin=="Default-HD":
				offset = gpconfset.gwidgets.channellist_offset_hd.getValue()
				if offset!=self.__channellist_offset:
					mEInfobar.setChannelSelection(offset)
			if mEInfobar.DMMskin=="Default-FHD":
				offset = gpconfset.gwidgets.channellist_offset_fhd.getValue()
				if offset!=self.__channellist_offset:
					mEInfobar.setChannelSelection(offset)
			#Enigma-Animation
			setEnigma2Animation()

		self.KeyExit()
		
	def changedEntry(self):
		if self["config"].getCurrent()[1]==gpconfset.gwidgets.piconfolderOnOFF:
			self.__fillList()
		for x in self.onChangedEntry:
			x()
		
	def layoutFinished(self):
		self.setTitle("%s v%s" %(_("Gemini-Widgets"),gVersion))
		self["Logo"].instance.setPixmap(myLoadPixmap("gpicon_sensorfield.svg",GWIDGETS_IMAGES))
		self["Icon1"].instance.setPixmap(myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES))
		self.__fillList()
		
	def __fillList(self):
		list = []
		list.append(getConfigListEntry("%s (%s,%s)" %(_("Show Symbol, i.e."),_("Updates"),_("Rss-Reader")), gpconfset.gwidgets.showSymbol))
		list.append(getConfigListEntry(_("Display always as clock") + " (%s)" %_("Restart"), gpconfset.gwidgets.display_as_clock))
		list.append(getConfigListEntry(_("All Enigma-Animations") + " (%s)" %_("Restart"), gpconfset.geminiGlobal.EnigmaAnimation))
		list.append(getConfigListEntry(_("Infobar"), gpconfset.geminiGlobal.tempok1))
		list.append(getConfigListEntry(_("Spinner") + " (%s)" %_("Restart"), gpconfset.geminiGlobal.tempok3))
		list.append(getConfigListEntry(_("Bootlogo"), gpconfset.geminiGlobal.tempok2))
		list.append(getConfigListEntry(_("Updatetest"), gpconfset.gwidgets.updatetest))
		list.append(getConfigListEntry(_("Iconpackage"), gpconfset.geminiGlobal.tempIconpack))
		if mEInfobar.DMMskin=="Default-HD":
			self.__channellist_offset = gpconfset.gwidgets.channellist_offset_hd.getValue()
			list.append(getConfigListEntry(_("Offset for entries in the channellist"), gpconfset.gwidgets.channellist_offset_hd))
		if mEInfobar.DMMskin=="Default-FHD":
			self.__channellist_offset = gpconfset.gwidgets.channellist_offset_fhd.getValue()
			list.append(getConfigListEntry(_("Offset for entries in the channellist"), gpconfset.gwidgets.channellist_offset_fhd))
		list.append(getConfigListEntry(" "))
		list.append(getConfigListEntry(_("change picon-folder (Restart Enigma)"), gpconfset.gwidgets.piconfolderOnOFF))
		if gpconfset.gwidgets.piconfolderOnOFF.getValue():
			list.append(getConfigListEntry("%s-%s" %(_("Channellist"),_("Infobar")), gpconfset.gwidgets.picon_channel))
			list.append(getConfigListEntry(_("Display"), gpconfset.gwidgets.picon_display))
		self["config"].setList(list)
		
	def KeyOk(self):
		self.__selItem = self["config"].getCurrent()[1]
		if self.__selItem == gpconfset.gwidgets.picon_display or self.__selItem == gpconfset.gwidgets.picon_channel:
			self.session.openWithCallback(self.callbackSmallFileBrowser, SmallFileBrowser, self.__selItem.getValue()+"/", showFiles=False, custom_animation=searchAnimation("gcomm_file_browser"))
		elif self.__selItem == gpconfset.geminiGlobal.tempok1:
			self.session.open(WidgetsSetupInfobar, custom_animation=searchAnimation("gcomm_setup_screen_left"))
		elif self.__selItem == gpconfset.geminiGlobal.tempok2:
			self.session.open(BootlogoSetupScreen)
		elif self.__selItem == gpconfset.geminiGlobal.tempok3:
			self.session.open(SpinnerSetupScreen)
			
	def callbackSmallFileBrowser(self,dest=None):
		if dest:
			self.__selItem.setValue(dest[:-1])#Ordner
	
#------------------------------------------------------------------------------------

class WidgetsSetupInfobar(Screen, ConfigListScreen):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__
		self.onChangedEntry = [ ]
	
		self["actions"] = ActionMap(["GActions"],
		{
			"green": self.KeyGreen,
			"red": self.KeyExit,
			"ok": self.KeyOk,
			"exit": self.KeyExit
		}, -3)
		
		self["Logo"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["SensorPic"] = MultiPixmap()
		
		gpconfset.geminiGlobal.tempok4 = NoSave(ConfigSelection(default="none", choices = [("none", _("Press OK"))]))
		
		ConfigListScreen.__init__(self, list=[], session = self.session, on_change = self.changedEntry)
		self.onLayoutFinish.append(self.layoutFinished)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
	def __listchangednow(self):
		if self["config"].getCurrent()[1] == gpconfset.geminiGlobal.tempok4:
			self["Icon1"].show()
		else:
			self["Icon1"].hide()
		
	def KeyExit(self):
		self.close()

	def layoutFinished(self):
		self.setTitle(_("Infobar"))
		self["Logo"].instance.setPixmap(myLoadPixmap("gpicon_sensorfield.svg",GWIDGETS_IMAGES))
		self["Icon1"].instance.setPixmap(myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES))
		self.__fillList()
		
	def __fillList(self):
		list = []
		list.append(getConfigListEntry(_("OK for show Infobar (Restart Enigma)"), gpconfset.gwidgets.okButtonInfobar))
		if gwidgets.getShowInfobarPosition():
			list.append(getConfigListEntry(_("Position of the Infobar"), gpconfset.geminiGlobal.tempok4))
		list.append(getConfigListEntry(_("Onlinetest"), gpconfset.gwidgets.onlinetest))
		list.append(getConfigListEntry(_("show channelnumber"), gpconfset.gwidgets.showchannelnr))
		list.append(getConfigListEntry(_("show orbitalposition"), gpconfset.gwidgets.orbiposOnOff))
		list.append(getConfigListEntry(_("ECM Infos"), gpconfset.gwidgets.showECM))
		list.append(getConfigListEntry(" "))
		Log.e(gwidgets.getSensorCount())
		for x in range(gwidgets.getSensorCount()):
			if x==0:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor0))
			elif x==1:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor1))
			elif x==2:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor2))
			elif x==3:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor3))
			elif x==4:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor4))
			elif x==5:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor5))
			elif x==6:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor6))
			elif x==7:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor7))
			elif x==8:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor8))
			elif x==9:
				list.append(getConfigListEntry(_("Sensorfield Nr.") + str(x+1), gpconfset.gwidgets.sensor9))
		self["config"].setList(list)
		
	def KeyGreen(self):
		changed=self["config"].isChanged()
		if changed:
			gpconfset.gwidgets.save()
			gwidgets.startEvents("NewSettings",None)
			gwidgets.setUpdateTime(5)
		self.close()
		
	def KeyOk(self):
		if self["config"].getCurrent()[1] == gpconfset.geminiGlobal.tempok4:
			self.session.open(InfobarPreview)

	def getCurrentEntry(self):
		if self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor0:
			self["SensorPic"].setPixmapNum(0)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor1:
			self["SensorPic"].setPixmapNum(1)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor2:
			self["SensorPic"].setPixmapNum(2)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor3:
			self["SensorPic"].setPixmapNum(3)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor4:
			self["SensorPic"].setPixmapNum(4)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor5:
			self["SensorPic"].setPixmapNum(5)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor6:
			self["SensorPic"].setPixmapNum(6)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor7:
			self["SensorPic"].setPixmapNum(7)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor8:
			self["SensorPic"].setPixmapNum(8)
			self["SensorPic"].show()
		elif self["config"].getCurrent()[1]==gpconfset.gwidgets.sensor9:
			self["SensorPic"].setPixmapNum(9)
			self["SensorPic"].show()
		else:
			self["SensorPic"].hide()

		return self["config"].getCurrent()[0]

	def getCurrentValue(self):
		return str(self["config"].getCurrent()[1].getText())

	def createSummary(self):
		from Screens.Setup import SetupSummary
		return SetupSummary
		
	def changedEntry(self):
		for x in self.onChangedEntry:
			x()

#------------------------------------------------------------------------------------

class BootlogoSetupScreen(Screen, ConfigListScreen, GeminiSpinner):
	def __init__(self, session):
		GeminiSpinner.__init__(self,backgroundWidget,myLoadPixmap("gpicon_sensorfield.svg",GWIDGETS_IMAGES))
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__
		self.onChangedEntry = [ ]
		
		self["actions"] = ActionMap(["GActions"],
		{
			"green": self.KeyGreen,
			"yellow": self.KeyYellow,
			"ok": self.keyOK,
			"red": self.KeyExit,
			"exit": self.KeyExit
		}, -1)

		self["YellowButton"] = Label(_("Create MVI"))
		self["GreenButton"] = Label(_("Save"))
		self["LogoSpinner"] = Pixmap()
		
		self.__mfile=None
		self.__lastservice = self.session.nav.getCurrentlyPlayingServiceReference()
		self.session.nav.stopService()

		self.cmd = eConsoleAppContainer()
		self.cmd_appClosed_conn = self.cmd.appClosed.connect(self.getCurrentValue)
		
		bootlogo = gpconfset.geminispinner.Bootmvi.getValue()
		if pathExists(bootlogo)==False:
			gpconfset.geminispinner.Bootmvi.setValue(MVIDATAPATH+"backdrop.mvi")
		radiologo = gpconfset.geminispinner.Radiomvi.getValue()
		if pathExists(radiologo)==False:
			gpconfset.geminispinner.Radiomvi.setValue(MVIDATAPATH+"radio.mvi")
			
		self.__currBootlogo=gpconfset.geminispinner.Bootmvi.getValue()
		self.__currRadiologo=gpconfset.geminispinner.Radiomvi.getValue()

		ConfigListScreen.__init__(self, list=[], session = self.session, on_change = self.changedEntry)
		self.onLayoutFinish.append(self.__firstStart)
		
	def __firstStart(self):
		backgroundWidget.addCallback(self.CheckBGAction)
		self.setSpinnerLogo()
		self.__fillList()

	def __fillList(self):
		index=self["config"].getCurrentIndex()
		list = []
		list.append(getConfigListEntry(_("Bootlogo"), gpconfset.geminispinner.Bootmvi))
		list.append(getConfigListEntry(_("Radiologo"), gpconfset.geminispinner.Radiomvi))
		self["config"].setList(list)
		self["config"].setCurrentIndex(index)
		
	def KeyExit(self):
		backgroundWidget.removeCallback(self.CheckBGAction)
		gpconfset.geminispinner.Bootmvi.setValue(self.__currBootlogo)
		gpconfset.geminispinner.Radiomvi.setValue(self.__currRadiologo)
		gpconfset.geminispinner.save()
		self.cmd.kill()
		self.session.nav.playService(self.__lastservice)
		self.close()
		
	def KeyGreen(self):
		gpconfset.geminispinner.save()
		self.cmd.kill()
		#md5 von neuen und org Logo ermitteln
		bootlogo = gpconfset.geminispinner.Bootmvi.getValue()
		bootlogomd5 = CreateMD5(bootlogo)
		orgbootlogomd5 = CreateMD5(ORGBOOT_LOGO)
		
		radiologo = gpconfset.geminispinner.Radiomvi.getValue()
		radiologomd5 = CreateMD5(radiologo)
		orgradiologomd5 = CreateMD5(ORGRADIO_LOGO)
		
		#wenn ungleich kopieren
		if bootlogomd5 != orgbootlogomd5:
			Log.i("set new bootlogo")
			copyfile(bootlogo,ORGBOOT_LOGO)
		if radiologomd5 != orgradiologomd5:
			Log.i("set new radiologo")
			copyfile(radiologo,ORGRADIO_LOGO)
		
		self.session.nav.playService(self.__lastservice)
		backgroundWidget.removeCallback(self.CheckBGAction)
		self.close()
	
	def keyOK(self):
		if self["config"].getCurrent()[1] == gpconfset.geminispinner.Bootmvi:
			self.session.openWithCallback(self.__callbackBootlogo, SmallFileBrowser, gpconfset.geminispinner.Bootmvi.getValue(), showFiles=True, matchingPattern="^.*\.(mvi)", title=_("Bootlogo"), custom_animation=searchAnimation("gcomm_file_browser"))
		elif self["config"].getCurrent()[1] == gpconfset.geminispinner.Radiomvi:
			self.session.openWithCallback(self.__callbackRadiologo, SmallFileBrowser, gpconfset.geminispinner.Radiomvi.getValue(), showFiles=True, matchingPattern="^.*\.(mvi)", title=_("Bootlogo"), custom_animation=searchAnimation("gcomm_file_browser"))
	
	def __callbackBootlogo(self,mvifile=None):
		if mvifile:
			gpconfset.geminispinner.Bootmvi.setValue(mvifile)
			self.cmd.execute("/usr/bin/showiframe '%s'",mvifile)
			
	def __callbackRadiologo(self,mvifile=None):
		if mvifile:
			gpconfset.geminispinner.Radiomvi.setValue(mvifile)
			self.cmd.execute("/usr/bin/showiframe '%s'",mvifile)
			
	def InternBGAction(self,data):
		if data and len(data)==2 and data[0]=="createMVI":
			if isinstance(data[1],str):
				self.session.open(MessageBox, data[1], MessageBox.TYPE_ERROR, timeout=8)
			else:
				if data[1][0]==0:
					mvifile=data[1][1]
					if self["config"].getCurrent()[1] == gpconfset.geminispinner.Bootmvi:
						self.cmd.execute("/usr/bin/showiframe '%s'",mvifile)
						gpconfset.geminispinner.Bootmvi.setValue(mvifile)
						self.__fillList()
					elif self["config"].getCurrent()[1] == gpconfset.geminispinner.Radiomvi:
						self.cmd.execute("/usr/bin/showiframe '%s'",mvifile)
						gpconfset.geminispinner.Radiomvi.setValue(mvifile)
						self.__fillList()
				else:
					self.session.open(MessageBox, data[1][0], MessageBox.TYPE_ERROR, timeout=8)
		
	def KeyYellow(self):
		if backgroundWidget.getRunning()==False:
			self.session.openWithCallback(self.__callbackCreateMVI, SmallFileBrowser, gpconfset.geminispinner.LastCreateMVI.getValue(), showFiles=True, matchingPattern="^.*\.(jpg|jpeg|png)", title=_("Bootlogo"), custom_animation=searchAnimation("gcomm_file_browser"))
		
	def __callbackCreateMVI(self,picfile=None):
		if picfile:
			gpconfset.geminispinner.LastCreateMVI.setValue(picfile)

			mvi=MVIDATAPATH+cutExtension(getBaseName(picfile))+".mvi"
			kwargs={'func': "createMVI", 'pic': picfile, 'mvi': mvi}
			backgroundWidget.add(ThreadItem(kwargs, self.nextSpinner()))

	# for summary:
	def changedEntry(self):
		for x in self.onChangedEntry:
			x()

	def getCurrentEntry(self):
		return self["config"].getCurrent()[0]

	def getCurrentValue(self,bla=None):
		value = str(self["config"].getCurrent()[1].getText())
		ShowMVI(value)
		return value

	def createSummary(self):
		from Screens.Setup import SetupSummary
		return SetupSummary

#------------------------------------------------------------------------------------

class SpinnerSetupScreen(Screen, ConfigListScreen, DisplaySetup):
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__
		self.onChangedEntry = [ ]
		
		self["actions"] = ActionMap(["GActions"],
		{
			"ok": self.KeyOk,
			"green": self.KeyOk,
			"red": self.KeyExit,
			"exit": self.KeyExit
		}, -4)
		
		default=gpconfset.geminispinner.spinnerpath.getValue()
		menu=[]
		try:
			for name in os.listdir(SPINNERDATA):
				path="%s%s/wait1.png" %(SPINNERDATA,name)
				if pathExists(path):
					menu.append(name)
		except Exception as e:
			Log.e(e)
			
		if default not in menu:
			default="default"
			
		gpconfset.geminispinner.temp0 = NoSave(ConfigSelection(default=default, choices=menu))

		self["Spinner"] = FlipPNG()

		list=[]
		list.append(getConfigListEntry(_("Spinner") + " (%d)" %len(menu), gpconfset.geminispinner.temp0))
		ConfigListScreen.__init__(self, list, session = self.session, on_change = self.changedEntry)

	def KeyExit(self):
		self.close()

	def __callForReboot(self, result):
		if result:
			quitMainloop(3)
		else:
			self.KeyExit()
		
	def KeyOk(self):
		newPath=gpconfset.geminispinner.temp0.getValue()
		oldPath=gpconfset.geminispinner.spinnerpath.getValue()
		#if newPath != oldPath:
		gpconfset.geminispinner.spinnerpath.setValue(newPath)
		gpconfset.geminispinner.save()
		try:
			rmtree(ORGSPINNER)
			copytree(SPINNERDATA+newPath,ORGSPINNER)
			createSpinnerScript(newPath)
			self.session.openWithCallback(self.__callForReboot, MessageBox, _("Restart enigma2 to set new spinner now?"), MessageBox.TYPE_YESNO)
		except Exception as e:
			self.session.open(MessageBox, str(e), MessageBox.TYPE_ERROR, timeout=8)
		#else:
		#	self.close()

	def __GetPngs(self,folder):
		pngList = []
		path=SPINNERDATA+folder
		for i in range(1, 64):
			png = "%s/wait%d.png" %(path,i)
			if pathExists(png):
				pngList.append((png))
		return pngList
		
	def getCurrentValue(self):
		value = self["config"].getCurrent()[1].getValue()
		self["Spinner"].setPixmaps(self.__GetPngs(value))
		return value

#-----------------------------------------------------------------------------

class InfobarPreview(Screen):
	def __init__(self, session):
		self.size = mEInfobar.INFOBAR_SIZE
		self.pos = mEInfobar.INFOBAR_POSITION
		self.offset_x = gpconfset.gwidgets.infobar_offset_x.getValue()
		self.offset_y = gpconfset.gwidgets.infobar_offset_y.getValue()

		self.skin = "<screen position=\"" + str(self.pos.x()+self.offset_x) + "," + str(self.pos.y()+self.offset_y) + "\" size=\"" + str(self.size.width()) + "," + str(self.size.height()) + "\" flags=\"wfNoBorder\" > \
				<widget name=\"label\" position=\"5,5\" size=\"" + str(self.size.width()-10) + "," + str(self.size.height()-10) + "\" font=\"Regular;19\" halign=\"center\" valign=\"center\" /> </screen>"

		Screen.__init__(self, session)

		self["actions"] = ActionMap(["GActions"],
		{
			"ok": self.KeyOK,
			"up": self.KeyUp,
			"down": self.KeyDown,
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"exit": self.KeyExit
		}, -1)
		self["label"] = Label()
		self.onLayoutFinish.append(self.__InfobarMove)

	def __InfobarMove(self):
		self.instance.move(ePoint(self.pos.x() + self.offset_x, self.pos.y() + self.offset_y))
		self["label"].setText(_("Press (left, right) or (up, down)\n") + _("press ok to save settings") + "\n" + _("original position") + " = " + str(self.pos.x()) + "," + str(self.pos.y()) + "\n" + _("new position") + " = " + str(self.pos.x() + self.offset_x) + "," + str(self.pos.y() + self.offset_y))

	def KeyUp(self):
		self.offset_y -= 1
		self.__InfobarMove()
		
	def KeyDown(self):
		self.offset_y += 1
		self.__InfobarMove()
		
	def KeyRight(self):
		self.offset_x += 1
		self.__InfobarMove()

	def KeyLeft(self):
		self.offset_x -= 1
		self.__InfobarMove()
		
	def KeyOK(self):
		gpconfset.gwidgets.infobar_offset_x.setValue(self.offset_x)
		gpconfset.gwidgets.infobar_offset_y.setValue(self.offset_y)
		gpconfset.gwidgets.save()
		mEInfobar.setInfobarOffset()
		self.KeyExit()
		
	def KeyExit(self):
		self.close()
