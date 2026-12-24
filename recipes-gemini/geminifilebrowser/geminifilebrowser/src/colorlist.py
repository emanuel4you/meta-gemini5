# -*- coding: utf-8 -*-
from .gcommandertools import *
from Components.HTMLComponent import HTMLComponent
from Components.GUIComponent import GUIComponent
from skin import parseFont, TemplatedColors, colorNames
from enigma import eTimer, eListbox, eListboxPythonMultiContent, eSize, eRect, gFont, RT_HALIGN_RIGHT, RT_HALIGN_LEFT, RT_VALIGN_CENTER, RT_HALIGN_CENTER

#def getColor(val, default):#Farbe im Skin finden sonst Default-Wert
#	if val in colorNames:
#		return colorNames[val]
#	return default

class myColorList(HTMLComponent, GUIComponent):
	def __init__(self, source):
		GUIComponent.__init__(self)
		self.list = source
		self.freeSizeWidth=250
		self.itemHeight=26
		self.InfoWidth=50
		self.PictureSize=0
		self.onSelectionChanged = []
		self.transparent=0
		self.markedlist = []
		
		self.l = eListboxPythonMultiContent()
		self.l.setList(self.list)
		self.l.setFont(0, gFont("Regular", 22))
		self.l.setFont(1, gFont("Regular", 18))
		self.l.setItemHeight(self.itemHeight)
		
		self.ListboxForeground = 0xffffff
		self.ListboxBackground = 0x200d1940
		self.ListboxSelectedForeground = 0xffffff
		self.ListboxSelectedBackground = 0x204176b6

		self.ListboxMarkedForeground = 0x00ff00
		self.ListboxMarkedBackground = 0x200d1940
		self.ListboxMarkedAndSelectedForeground = 0x00ff00
		self.ListboxMarkedAndSelectedBackground = 0x204176b6

	GUI_WIDGET = eListbox
	
	def applySkin(self, desktop, parent):
		attribs = [ ]
		for (attrib, value) in self.skinAttributes:
			if attrib == "ItemHeight":
				self.itemHeight = int(value)
				if self.itemHeight<26:
					self.itemHeight=26
			elif attrib == "FileNameFont":
				self.l.setFont(0, parseFont(value, ((1,1),(1,1))))
			elif attrib == "InfoFont":
				self.l.setFont(1, parseFont(value, ((1,1),(1,1))))
			elif attrib == "InfoWidth":
				self.InfoWidth = int(value)
				if self.InfoWidth<50:
					self.InfoWidth=50
			elif attrib == "FreeSizeWidth":
				self.freeSizeWidth = int(value)
			elif attrib == "PictureSize":
				self.PictureSize = int(value)
			elif attrib == "transparent":
				self.transparent = int(value)
				attribs.append((attrib, value))
			else:
				attribs.append((attrib, value))
		self.skinAttributes = attribs
		return GUIComponent.applySkin(self, desktop, parent)

	def postWidgetCreate(self, instance):
		instance.setContent(self.l)
		instance.setWrapAround(True)
		instance.selectionChanged.append(self.selectionChanged) if hasattr(instance.selectionChanged, 'append') else setattr(self, 'selectionChanged_conn', instance.selectionChanged.connect(self.selectionChanged))
		
	def preWidgetRemove(self, instance):
		instance.setContent(None)
		self.selectionChanged_conn = None
		
	def selectionChanged(self):
		for x in self.onSelectionChanged:
			x()
			
	def setListboxColors(self,ID=0):
		#Farben auslesen von Listbox
		try:
			colors = TemplatedColors(ID).colors
			if "ListboxForeground" in colors:
				self.ListboxForeground = colors["ListboxForeground"]
			if "ListboxBackground" in colors:
				self.ListboxBackground = colors["ListboxBackground"]
			if "ListboxSelectedForeground" in colors:
				self.ListboxSelectedForeground = colors["ListboxSelectedForeground"]
			if "ListboxSelectedBackground" in colors:
				self.ListboxSelectedBackground = colors["ListboxSelectedBackground"]
			#market
			if "ListboxMarkedForeground" in colors:
				self.ListboxMarkedForeground = colors["ListboxMarkedForeground"]
			if "ListboxMarkedBackground" in colors:
				self.ListboxMarkedBackground = colors["ListboxMarkedBackground"]
			if "ListboxMarkedAndSelectedForeground" in colors:
				self.ListboxMarkedAndSelectedForeground = colors["ListboxMarkedAndSelectedForeground"]
			if "ListboxMarkedAndSelectedBackground" in colors:
				self.ListboxMarkedAndSelectedBackground = colors["ListboxMarkedAndSelectedBackground"]
		except Exception as e:
			Log.e(e)
		
	def getCurrent(self):
		return self.l.getCurrentSelection()
		
	def getCurrentIndex(self):
		return self.instance.getCurrentIndex()
	
	def SetIndex(self,index):
		if len(self.list) > 0:
			if index > (len(self.list)-1):
				self.instance.moveSelectionTo(len(self.list)-1)
			else:
				self.instance.moveSelectionTo(index)
				
	def SetPosition(self, filename):
		index=0
		found=False
		for x in range(len(self.list)):
			if self.list[x][0].fullname==filename:
				found=True
				break
			index += 1
		if found and index>0:
			self.instance.moveSelectionTo(index)
		
		
	def ListEntry(self, item, listlength=None):
		res = [ item ]

		if self.PictureSize:
			pic = myLoadPixmap(item.staticPic, GBROWSER_IMAGES, size=eSize(self.PictureSize,self.PictureSize))
			if pic is not None:
				res.append((eListboxPythonMultiContent.TYPE_PIXMAP_ALPHABLEND, 3, (self.itemHeight-self.PictureSize)//2, self.PictureSize, self.PictureSize, pic))
		
		color = [self.ListboxForeground, self.ListboxSelectedForeground, self.ListboxBackground, self.ListboxSelectedBackground]
		if self.transparent>0:
			color = [self.ListboxForeground, self.ListboxSelectedForeground, None, None]

		if item.marked:
			color[0]=self.ListboxMarkedForeground
			color[1]=self.ListboxMarkedAndSelectedForeground
			if self.transparent>0:
				color[2]=None
				color[3]=None
			else:
				color[2]=self.ListboxMarkedBackground
				color[3]=self.ListboxMarkedAndSelectedBackground
		
		#von der Weite fuer Filename - Infofeld, Bildgroesse und 10 Reserve abziehen
		width = self.l.getItemSize().width()
		filenamewidth = width - self.InfoWidth - (self.PictureSize+10) - 10

		text=item.name
		# typ, pos-x, pos-y, Weite, Hoehe, welcher-Font, Ausrichtung, Text, Farben
		res.append((eListboxPythonMultiContent.TYPE_TEXT, self.PictureSize+10, 0, filenamewidth, self.itemHeight, 0, RT_HALIGN_LEFT|RT_VALIGN_CENTER, text, color[0], color[1], color[2], color[3]))
		
		#von der Weite fuer Infofeld Reserve für Scrollbalken
		infostart = width - self.InfoWidth
		if isinstance(item, CBackItem):
			infostart = width - self.freeSizeWidth
		if listlength is not None and self.instance.size().height() < self.itemHeight*listlength:
			infostart -= 27

		if item.islink:
			if isinstance(item, CFileItem) and item.badlink:
				color[0]=0xf23d21
				color[1]=0xf23d21
			res.append((eListboxPythonMultiContent.TYPE_TEXT, infostart, 0, self.InfoWidth, self.itemHeight, 1, RT_HALIGN_RIGHT|RT_VALIGN_CENTER, _("<Link>"), color[0], color[1], color[2], color[3]))
		
		if isinstance(item, CFileItem) and item.islink==False:
			res.append((eListboxPythonMultiContent.TYPE_TEXT, infostart, 0, self.InfoWidth, self.itemHeight, 1, RT_HALIGN_RIGHT|RT_VALIGN_CENTER, getHumanSize(item.size), color[0], color[1], color[2], color[3]))
		elif isinstance(item, CBackItem) and item.capacity and item.available:#Bei goup den freien Speicher anzeigen
			text = _("%s free of %s") %(getHumanSize(item.available), getHumanSize(item.capacity))
			if item.capacity >= item.available:
				proz = (100 * item.available) / item.capacity
				if proz >= 0 and proz <= 100:
					text += " (%d%%)" %proz
					if proz <= 5:
						color[0]=0xf23d21
						color[1]=0xf23d21
			
			res.append((eListboxPythonMultiContent.TYPE_TEXT, infostart, 0, self.freeSizeWidth, self.itemHeight, 1, RT_HALIGN_RIGHT|RT_VALIGN_CENTER, text, color[0], color[1], color[2], color[3]))
		return res
		
	def updateList(self, index):
		self.l.invalidateEntry(index)
		self.selectionChanged()
		
	def getList(self):
		return self.list
		
	def editEntry(self, item):
		self.list[self.getCurrentIndex()] = self.ListEntry(item)
		self.updateList(self.getCurrentIndex())
		
	def markByIndex(self,index,on):
		item=self.list[index][0]
		if on==True and item.marked == 0:
			item.marked = 1
			self.markedlist.append(item)
			self.list[index] = self.ListEntry(item)
			self.l.invalidateEntry(index)
		if on==False and item.marked == 1:
			item.marked = 0
			self.markedlist.append(item)
			self.list[index] = self.ListEntry(item)
			self.l.invalidateEntry(index)
		
	def markAll(self, on, extension=None):#on muss True oder False sein
		for x in range(len(self.list)):
			item=self.list[x][0]
			if isinstance(item, CFileItem):
				if extension:
					if extension==item.ext:
						self.markByIndex(x,on)
				else:
					self.markByIndex(x,on)
		self.selectionChanged()
		
	def invertEntry(self):
		sel = self.getCurrent()
		if sel and not isinstance(sel[0], CBackItem):
			item=sel[0]
			if item.marked == 1:
				#erst loeschen dann aendern
				try:
					self.markedlist.remove(item)
				except Exception as e:
					Log.e(e)
				item.marked = 0
			else:
				item.marked = 1
				self.markedlist.append(item)

			self.editEntry(item)

	def SetList(self):
		self.l.setItemHeight(self.itemHeight)
		self.l.setList(self.list)
		
	def ListUp(self):
		self.l.moveSelection(self.instance.moveUp)
		
	def ListDown(self):
		self.l.moveSelection(self.instance.moveDown)
		
	def PageUp(self):
		self.l.moveSelection(self.instance.pageUp)
		
	def PageDown(self):
		self.l.moveSelection(self.instance.pageDown)
