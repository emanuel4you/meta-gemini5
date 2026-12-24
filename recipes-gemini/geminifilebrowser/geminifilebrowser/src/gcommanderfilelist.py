# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from enigma import eConsoleAppContainer, eTimer
from Screens.Screen import Screen
from Components.Label import Label
from Components.ActionMap import ActionMap
from Components.ScrollLabel import ScrollLabel

class gFileList(Screen):
	IS_DIALOG=True
	def __init__(self, session, file=None, textlist=None, selectlast=True, cmdlist=None, titlename=None, skindef="small", extraExit="exit"):
		Screen.__init__(self, session)
		self.skinName = [self.__class__.__name__ + "_" + skindef]

		self.__file = file
		self.__textlist = textlist
		self.__container = None
		self.__selectlast = selectlast
		self.__cmdlist = cmdlist
		self.__run = 0
		self.__cleanLabel = True
		
		self["text"] = ScrollLabel(_("Please wait..."))

		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.Exit,
			extraExit: self.Exit,
			"up": self["text"].pageUp,
			"left": self["text"].pageUp,
			"down": self["text"].pageDown,
			"right": self["text"].pageDown
		}, -1)

		if cmdlist==None:
			self.ListTimer = eTimer()
			self.ListTimer.callback.append(self.__filllist) if hasattr(self.ListTimer, 'callback') else setattr(self, '_tconn', self.ListTimer.timeout.connect(self.__filllist))
			self.ListTimer.start(300,True)
			self.setTitle(_("Info"))
		elif len(cmdlist):
			self.__container = eConsoleAppContainer()
			self.__container.appClosed.append(self.__runFinished) if hasattr(self.__container.appClosed, 'append') else setattr(self, '_appClosed_conn', self.__container.appClosed.connect(self.__runFinished))
			self.__container.dataAvail.append(self.__dataAvail) if hasattr(self.__container.dataAvail, 'append') else setattr(self, '_dataAvail_conn', self.__container.dataAvail.connect(self.__dataAvail))
			self.onLayoutFinish.append(self.__startRun)
			self.setTitle(_("Console"))
			
		if titlename:
			self.setTitle(titlename)
			
	def Exit(self):
		if self.__container is not None:
			del self.__container
		self.close()
		#cleanModul(__name__,GBROWSER_DEBUG)

	def __filllist(self):
		text = ""
		if self.__textlist is not None:
			for x in self.__textlist:
				text += x+"\n"
		elif self.__file is not None and pathExists(self.__file):
			try:
				file = open(self.__file, 'r')
				lines = file.readlines()
				file.close()
				for x in lines:
					text += x
			except Exception as e:
				Log.e(e)
		
		self["text"].setText(text)
		if self.__selectlast:
			self["text"].lastPage()
			
	def __startRun(self):#Wenn Console gestartet worden ist
		if self.__container.execute(self.__cmdlist[self.__run]):
			self.__runFinished(-1)
			
	def __dataAvail(self, str):
		if isinstance(str, bytes):
			str = str.decode('utf-8', errors='replace')#Daten von der Console
		if self.__cleanLabel:
			self.__cleanLabel=False
			self["text"].setText(str)
		else:
			self["text"].setText(self["text"].getText() + str)
		
	def __runFinished(self, retval):#Console beendet
		self.__run += 1
		if self.__run != len(self.__cmdlist):
			if self.__container.execute(self.__cmdlist[self.__run]):
				self.runFinished(-1)
		else:
			str = self["text"].getText()
			str += "\n" + _("Execution finished.");
			self["text"].setText(str)
			if self.__selectlast:
				self["text"].lastPage()
