# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _

from Screens.Screen import Screen
from Components.ActionMap import NumberActionMap
from Components.Pixmap import Pixmap, MultiPixmap
from Components.Label import Label

from enigma import eTimer

class GBPinBox(Screen):
	IS_DIALOG=True
	def __init__(self, session, logo, ConfigVodItem, noCheck=False):
		#self.skin=tskin
		Screen.__init__(self, session)
		self.skinName = self.__class__.__name__

		self["actions"] = NumberActionMap( [ "SetupActions" ],
		{
			"cancel": self.quit,
			"1": self.keyNumberGlobal,
			"2": self.keyNumberGlobal,
			"3": self.keyNumberGlobal,
			"4": self.keyNumberGlobal,
			"5": self.keyNumberGlobal,
			"6": self.keyNumberGlobal,
			"7": self.keyNumberGlobal,
			"8": self.keyNumberGlobal,
			"9": self.keyNumberGlobal,
			"0": self.keyNumberGlobal
		})

		self["text"] = Label()
		self["Logo"] = Pixmap()
		self["Pos0"] = MultiPixmap()
		self["Pos1"] = MultiPixmap()
		self["Pos2"] = MultiPixmap()
		self["Pos3"] = MultiPixmap()
		
		self.__noCheck=noCheck
		self.__pos=0
		self.__waittime=3000
		self.__Pincode=""
		self.__Logo=logo
		self.__ConfigVodItem=ConfigVodItem
		
		self.Timer = eTimer()
		self.Timer.callback.append(self.cleanScreen) if hasattr(self.Timer, 'callback') else setattr(self, '_tconn', self.Timer.timeout.connect(self.cleanScreen))
		self.onLayoutFinish.append(self.cleanScreen)
		
	def quit(self):
		Log.e("Pin incorrect or Exit")
		self.close(False)
		
	def cleanScreen(self):
		self["Logo"].setPixmap(self.__Logo)
		self["text"].setText(_("Enter Pincode"))
		self["Pos0"].setPixmapNum(0)
		self["Pos1"].setPixmapNum(0)
		self["Pos2"].setPixmapNum(0)
		self["Pos3"].setPixmapNum(0)
		
	def keyNumberGlobal(self, number):
		if self.Timer.isActive():
			return

		self.__Pincode+=str(number)
		if self.__pos<4:
			self["Pos%d" %self.__pos].setPixmapNum(1)
			if self.__pos==3:
				if self.__ConfigVodItem:
					if self.__noCheck:
						self.close(self.__Pincode)
					elif self.__Pincode==self.__ConfigVodItem.getValue():
						self.close(True)
					else:
						self["text"].setText(_("Pincode incorrect, wait %d seconds") %(self.__waittime/1000))
						self.Timer.start(self.__waittime, True)

						self.__pos=-1
						self.__Pincode=""
						self.__waittime+=self.__waittime
				else:
					self.close(self.__Pincode)
		self.__pos+=1
