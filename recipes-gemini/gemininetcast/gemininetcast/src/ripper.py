# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.TextBox import TextBox
from Components.Pixmap import Pixmap
from Components.Label import Label
from Components.ScrollLabel import ScrollLabel
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import ConfigSubsection, getConfigListEntry, ConfigDirectory

from time import strftime, localtime, time as getTime
import json

class GSripper(Screen, ConfigListScreen, DisplaySetup):
	#DEBUGFILE="/tmp/.cache/gemini/.streamdebug"
	def __init__(self, session, StreamURI=None):
		#self.skin = tskin
		Screen.__init__(self, session)
		self.skinName = ["GeminiSetup_Big"]
		self.onChangedEntry = [ ]
		self.__running=False
		self.infoText=None
		self.__StreamURI=StreamURI
		
		self["Logo"] = Pixmap()
		self["Icon0"] = Pixmap()
		self["Icon1"] = Pixmap()
		self["Icon2"] = Pixmap()
		self["StatusLabel"] = ScrollLabel()
		self["GreenLabel"] = Label(_("Save"))
		
		self["actions"] = ActionMap(["GActions"],
		{
			"red": self.KeyRed,
			"green": self.KeyGreen,
			"yellow": self.KeyYellow,
			"info": self.KeyYellow,
			"ok": self.KeyOk,
			"exit": self.KeyExit
		},-1)
		
		list = []
		list.append(getConfigListEntry(_("Rip to single file:"), gpconfset.gsripper.conststream))
		list.append(getConfigListEntry(_("Stop ripping after this many MBs:"), gpconfset.gsripper.endbyMB))
		list.append(getConfigListEntry(_("set useragent:"), gpconfset.gsripper.useragent))
		list.append(getConfigListEntry(_("When to write tracks in complete:"), gpconfset.gsripper.overwrite))
		list.append(getConfigListEntry(_("The destination directory:"), gpconfset.gsripper.destdir))
		ConfigListScreen.__init__(self, list, session = self.session, on_change = self.changedEntry)
		
		gcommevent.addCallback(("STRip",self.__Callback))
		self.onLayoutFinish.append(self.__firstStart)
		self["config"].onSelectionChanged.append(self.__listchangednow)
		
	def KeyExit(self,savedata=False):
		gcommevent.removeCallback(("STRip",self.__Callback))
		if savedata:
			ConfigListScreen.saveAll(self)
		self.close()
		cleanModul(__name__,GNETCASTDEBUG)
		
	def KeyGreen(self):
		self.KeyExit(True)
		
	def __listchangednow(self):
		sel = self["config"].getCurrent()
		if sel and isinstance(sel[1],ConfigDirectory):
			self["Icon2"].show()
		else:
			self["Icon2"].hide()
		
	def __firstStart(self):
		if ProcessRunning("gstreamripper"):
			self.__running=True

		self["Logo"].instance.setPixmap(myLoadPixmap("gpicon_gsripper.svg",GNETCAST_IMAGES))
		if self.__running:
			self["Icon0"].instance.setPixmap(myLoadPixmap("stop_red.svg",GCOMM_IMAGES))
			self["Icon1"].instance.setPixmap(myLoadPixmap("info_yellow.svg",GCOMM_IMAGES))
		else:
			
			if self.__StreamURI:
				self["Icon1"].instance.setPixmap(myLoadPixmap("play_yellow.svg",GCOMM_IMAGES))
		self["Icon2"].instance.setPixmap(myLoadPixmap("ok_neutral.svg",GCOMM_IMAGES))
		self.setTitle(_("Streamripper"))

		self.__Callback()

	def __Callback(self,what=None,data=None):
		if data and data=="status-stop":
			self.__running=False
		if data and data=="status-start":
			self.__running=True
		
		if self.__running:
			statustext="%s: %s\n\n" %(_("Status"), _("running"))
		else:
			statustext="%s: %s\n\n" %(_("Status"), _("not running"))
			
		if data and data.startswith('error-') and len(data)>6:
			statustext+=data[6:]

		try:
			if data and data.startswith('status-{'):
				jdata = json.loads(data[7:])
				if jdata:
					self.infoText=""
					self.infoText+="%s:\t%s\n" %(_("Version"),str(jdata['version']))
					self.infoText+="%s:\t%s\n" %(_("Folder"),str(jdata['folder']))
					self.infoText+="%s:\t%s\n" %(_("Server"),str(jdata['server']))
					self.infoText+="%s:\t%s\n" %(_("Name"),str(jdata['stream']))
					statustext+="%s:\t%s\n" %(_("Name"),str(jdata['stream']))
					self.infoText+="%s:\t%dkbps\n" %(_("Bitrate"),jdata['bitrate'])
					self.infoText+="\n%s:\t%s\n" %(_("Status"),str(jdata['status']))
					if "filename" in jdata:
						statustext+="%s:\t%s\n" %(_("Title"),str(jdata['filename']))
						self.infoText+="%s:\t%s\n" %(_("Title"),str(jdata['filename']))
					if "filesize" in jdata:
						statustext+="%s:\t%s\n" %(_("Size"),str(jdata['filesize']))
						self.infoText+="%s:\t%s\n" %(_("Size"),str(jdata['filesize']))
					self.infoText+="\n" + _("Recorded %d tracks in ~%dMB") %(jdata['track_count'], jdata['megabytes_ripped'])
					
		except Exception as e:
			Log.e(e)
		self["StatusLabel"].setText(statustext)

	def KeyOk(self):
		sel=self["config"].getCurrent()
		if sel and isinstance(sel[1],ConfigDirectory):
			self.__selItem = sel[1]
			self.session.openWithCallback(self.callbackSmallFileBrowser, SmallFileBrowser, self.__selItem.getValue()+"/", showFiles=False, custom_animation=searchAnimation("gcomm_file_browser"))

	def callbackSmallFileBrowser(self,dest=None):
		if dest:
			self.__selItem.setValue(dest[:-1])
			
	def KeyYellow(self):
		if self.__running:
			if self.infoText:
				self.session.open(TextBox,self.infoText)
		else:
			if ProcessRunning("gstreamripper"):
				self.__running=True
				self.session.open(MessageBox, _("Streamripper running, please wait!"), MessageBox.TYPE_ERROR, timeout=5)
			else:
				if self.__StreamURI:
					text = _("Are you sure?\n")
					text+= _("Start Streamripper")
					self.session.openWithCallback(self.StartRipperdaemon, MessageBox, text)
		
	def StartRipperdaemon(self,retval=False):
		if retval==False:
			return

		cmd = "/usr/bin/gstreamripper"
		cmd += " '%s'" %self.__StreamURI
		if gpconfset.gsripper.conststream.getValue():#ConstStream
			path = gpconfset.gsripper.destdir.getValue() + "/streamripper/ConstStream" + strftime("_%d%m%Y_%H%M", localtime(getTime()))
			cmd += " -A --xs_none --xs_silence_length=0 -a '%s'" %path
		else:
			cmd += " -d '%s'" %gpconfset.gsripper.destdir.getValue()
				
		if gpconfset.gsripper.endbyMB.getValue()>0:#Ende bei MB
			cmd += " -M %d" %gpconfset.gsripper.endbyMB.getValue()
				
		useragent=gpconfset.gsripper.useragent.getValue()
		if useragent!="none":
			cmd += " -u %s" %useragent
		overwrite=gpconfset.gsripper.overwrite.getValue()
		if overwrite!="none":
			cmd += " -o %s" %overwrite
					
		cmd += " --codeset-filesys=UTF-8 --codeset-id3=ISO-8859-15 --codeset-metadata=ISO-8859-15"
		StartRipper(cmd)
		self.__running=True
		
	def KeyRed(self):
		if ProcessRunning("gstreamripper"):
			text = _("Are you sure?\n")
			text+= _("Stop Streamripper")
			self.session.openWithCallback(self.StopRipperdaemon, MessageBox, text)
			
	def StopRipperdaemon(self,retval=False):
		if retval==False:
			return
		self.__running=True
		StopRipper()
		
