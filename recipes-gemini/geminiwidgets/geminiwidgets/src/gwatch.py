# -*- coding: utf-8 -*-
from .gwidgetstools import *
from .gwidgetstools import _
from plugin import gScreenstarter

from enigma import getDesktop
from Screens.Screen import Screen
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.Sources.StaticText import StaticText


class ClockSetup(Screen):
	steep=3
	def __init__(self, session):
		Screen.__init__(self, session)
		self.skinName = ["ClockSetup"]

		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.KeyExit,
			"down": self.KeyDown,
			"up": self.KeyUp,
			"left": self.KeyLeft,
			"right": self.KeyRight,
			"ok": self.KeyOk,
		}, -1)
		
		self["title"] = StaticText()
		self["label"] = Label(_("Change position with cursor keys.\nEnable or disable with OK button."))
		
		self.__onoff = gpconfset.gwidgets.clockOnOff.getValue()
		self.__x = gpconfset.gwidgets.clock_x.getValue()
		self.__y = gpconfset.gwidgets.clock_y.getValue()
		self.__desktopwidth = getDesktop(0).size().width()-50
		self.__desktopheight = getDesktop(0).size().height()-50
		
		self.onLayoutFinish.append(self.__LayoutFinish)
		
	def __LayoutFinish(self):
		text=_("Clock")
		self.setTitle(text)
		self["title"].setText(text)

	def KeyExit(self):
		self.close()
		
	def KeyOk(self):
		if self.__onoff:
			self.__onoff=False
		else:
			self.__onoff=True
		gScreenstarter.setShowHide(self.__onoff)
		
	def KeyLeft(self):
		if gScreenstarter.ifShown():
			self.__x -= self.steep
			if self.__x < 0:
				self.__x = 0
			gScreenstarter.setPosition(self.__x,self.__y)
	
	def KeyRight(self):
		if gScreenstarter.ifShown():
			self.__x += self.steep
			if self.__x > self.__desktopwidth:
				self.__x = self.__desktopwidth
			gScreenstarter.setPosition(self.__x,self.__y)
	
	def KeyUp(self):
		if gScreenstarter.ifShown():
			self.__y -= self.steep
			if self.__y < 0:
				self.__y = 0
			gScreenstarter.setPosition(self.__x,self.__y)
	
	def KeyDown(self):
		if gScreenstarter.ifShown():
			self.__y += self.steep
			if self.__y > self.__desktopheight:
				self.__y = self.__desktopheight
			gScreenstarter.setPosition(self.__x,self.__y)
