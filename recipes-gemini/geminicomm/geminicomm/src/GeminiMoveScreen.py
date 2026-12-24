# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _

from Screens.Screen import Screen
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Sources.List import List
from Components.ActionMap import ActionMap
from Components.Sources.StaticText import StaticText

from enigma import gRGB
from skin import TemplatedColors, parseColor

class GeminiMoveScreen(Screen):
	IS_DIALOG=True
	def __init__(self, session, SortList, index=0, title=_("Move"), pluginfolder=None):
		#self.skin = tskin
		Screen.__init__(self, session)
		self.skinName = "GeminiMoveScreen_v1"
		
		self["actions"] = ActionMap(["GActions"],
		{
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"up": self.KeyUp,
			"down": self.KeyDown,
			"ok": self.KeyOk,
			"exit": self.KeyExit,
		}, -1)
		
		#Colors
		colors = TemplatedColors().colors
		if "ListboxForeground" in colors:
			self.markedForeground = colors["ListboxForeground"]
		else:
			self.markedForeground = parseColor("#ffffff")
		if "ListboxMarkedForeground" in colors:
			self.markedForegroundSelected = colors["ListboxMarkedForeground"]
		else:
			self.markedForegroundSelected = parseColor("#00ff00")
		
		self["InfoLabel"] = Label(title)
		self["list"] = List()
		self["Icon"] = Pixmap()
		self["list"].enableWrapAround=True
		self["list"].onSelectionChanged.append(self.__selectionChanged)
		
		self.__Index=index
		self.__MoveMode=False
		self.__NewSetting=False
		self.__smallFolderPic=myLoadPixmap("folder_small.svg",GCOMM_IMAGES)
		
		self.list=[]
		for x in SortList:
			text=""
			desc=""
			pic=None
			if isinstance(x,CBackItem):
				continue
			elif isinstance(x,dict):
				if x.get('name'):
					text=str(x['name'])
				elif x.get('title'):
					text=str(x['title'])
				if x.get('desc'):
					desc=str(x['desc'])
				if x.get('type')=="category":#Addons
					pic=self.__smallFolderPic
			elif hasattr(x,'title'):
				text=x.title
			elif hasattr(x,'name'):
				text=x.name
				
			if hasattr(x,'icon'):#Plugins
				pic=x.icon
			if hasattr(x,'description'):
				desc=x.description
			
			if hasattr(x,'plugin'):#BluePanelPlugin
				text=x.plugin.name
				desc=x.plugin.description
				pic=x.plugin.icon
				if pic==None or pic=="icon_plugins.svg":#Gemini default Plugin-Pic ersetzen durch schmale Version
					pic=myLoadPixmap("/usr/share/enigma2/skin_default/picon_default.png","/")
			elif hasattr(x,'staticPic'):
				if x.staticPic=="folder.svg":
					pic=self.__smallFolderPic
					desc=_("Folder")
				else:
					if x.staticPic and x.staticPicFolder:
						pic=myLoadPixmap(x.staticPic, x.staticPicFolder)
					else:
						pic=myLoadPixmap(x.staticPic,GCOMM_IMAGES)
					if not pic and pluginfolder:
						pic=myLoadPixmap(x.staticPic,pluginfolder)

			self.list.append((x, pic, text, desc))
		
		self["list"].setList(self.list)
		self.onFirstExecBegin.append(self.__firstStart)
		
	def __selectionChanged(self):
		sel=self["list"].getCurrent()
		if sel:
			self.setLCDWidgets("LabelLCDInfo","%d/%d" %(self["list"].getIndex()+1,self["list"].count()))
			self.setLCDWidgets("PictureLCD", sel[1])
			self.setLCDWidgets("LabelLCDTitle", sel[2])
		
	def __firstStart(self):
		self["Icon"].instance.setPixmap(myLoadPixmap("sort_neutral.svg",GCOMM_IMAGES))
		if self.__Index>=0:
			self["list"].setIndex(self.__Index)
		self.__selectionChanged()

#------------------------------LCD---------------------------

	def createSummary(self):
		from GeminiHelpScreens import GPSummary2LabelPic
		return GPSummary2LabelPic
		
	def setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
			if isinstance(self.session.summary.get(what),Pixmap):
				self.session.summary[what].setPixmap(value)
		except:
			pass

#-----------------------------keys----------------------------

	def KeyExit(self):
		if self.__NewSetting:
			newlist=[]
			index=1
			for x in self["list"].list:
				newlist.append(x[0])
			self.close(newlist)
		else:
			self.close()
		cleanModul(__name__,GCOMM_DEBUG)
		
	def KeyLeft(self):
		if self.__MoveMode:
			return
		self["list"].moveSelection("pageUp")
		
	def KeyRight(self):
		if self.__MoveMode:
			return
		self["list"].moveSelection("pageDown")
		
	def KeyUp(self):
		if self.__MoveMode:
			self.__NewSetting=True
			sel = self["list"].getCurrent()
			index = self["list"].getIndex()
			self["list"].list.pop(index)
			if index <= 0:
				self["list"].list.append(sel)
			else:
				self["list"].list.insert(index-1, sel)
			self["list"].updateList(self.list)
		self["list"].moveSelection("moveUp")
		
	def KeyDown(self):
		if self.__MoveMode:
			self.__NewSetting=True
			sel = self["list"].getCurrent()
			index = self["list"].getIndex()
			self["list"].list.pop(index)
			if index >= self["list"].count():
				self["list"].list.insert(0, sel)
			else:
				self["list"].list.insert(index+1, sel)
			self["list"].updateList(self.list)
		self["list"].moveSelection("moveDown")
		
	def KeyOk(self):
		if self["list"].count()>1:
			if self.__MoveMode:
				self["list"].master.downstream_elements.instance.setSelectionPicture(myLoadPixmap("cursor_neutral.svg",GCOMM_IMAGES))
				self["list"].master.downstream_elements.instance.setForegroundColorSelected(self.markedForeground)
				self.__MoveMode=False
				sel = self["list"].getCurrent()
				self["list"].modifyEntry(self["list"].getIndex(),sel)
			else:
				self["list"].master.downstream_elements.instance.setSelectionPicture(myLoadPixmap("cursor_move.svg",GCOMM_IMAGES))
				self["list"].master.downstream_elements.instance.setForegroundColorSelected(self.markedForegroundSelected)
				self.__MoveMode=True
				sel = self["list"].getCurrent()
				self["list"].modifyEntry(self["list"].getIndex(),sel)
