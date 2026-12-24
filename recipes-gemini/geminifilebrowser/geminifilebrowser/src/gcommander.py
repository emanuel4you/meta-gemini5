# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner, GeminiCBox, GeminiSetupSmall
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from .gcommanderhelp import CommanderHelpClass
from .colorlist import myColorList
from .gcommanderfilelist import gFileList

from Screens.HelpMenu import HelpableScreen
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox

from Components.config import getConfigListEntry

from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.Pixmap import Pixmap
from Components.config import config
from Tools.BoundFunction import boundFunction

from enigma import eTimer
try:
    from enigma import eFileWatch, eFileEvent
except ImportError:
    class eFileEvent:
        CREATE = 1
        DELETE = 2
        CLOSE_WRITE = 4
        MOVE = 8
        ISDIR = 16
    class eFileWatch:
        def __init__(self, path, recursive, mask):
            self._dir = path
        def startWatching(self):
            pass
        def stopWatching(self):
            pass
        def setDirectory(self, path):
            self._dir = path
        def getDirectory(self):
            return self._dir

#-------------------------------------------------------------------------------------------

class Gcommander(Screen, HelpableScreen, GeminiSpinner, CommanderHelpClass):
	def __init__(self, session):
		#self.skin=tskin
		
		GeminiSpinner.__init__(self, gcommanderthread, myLoadPixmap("gpicon_ecommander.svg", GBROWSER_IMAGES))
		Screen.__init__(self, session)
		self.skinName = [self.__class__.__name__]
		HelpableScreen.__init__(self)

		self["actions"] = ActionMap(["GActions"],
		{
			"yellow": self.KeyUpdate,
			"red": self.KeyCommand,
			"blue": self.KeyMarked,
			"green": self.KeyGreen,
			"up": self.KeyUp,
			"down": self.KeyDown,
			"left": self.PageUp,
			"right": self.PageDown,
			
			"0": self.Key0,
			"1": self.Key1,
			"2": self.Key2,
			"3": self.Key3,
			"4": self.Key4,
			"5": self.Key5,
			"6": self.Key6,
			"7": self.Key7,
			"8": self.Key8,
			
			"nextBouquet": self.SelLList,
			"historyNext": self.SelLList,
			"prevBouquet": self.SelRList,
			"historyBack": self.SelRList,
			"menu": self.KeyMenu,
			"info": self.KeyInfo,
			"exit": self.KeyExit,
			"ok": self.KeyOk
		}, -1)

		self["listl"] = myColorList([])
		self["listr"] = myColorList([])
		self["List0Path"] = StaticText()
		self["List0PathSel"] = Label()
		self["List1Path"] = StaticText()
		self["List1PathSel"] = Label()
		self["MenuPic"] = Pixmap()
		self["InfoPic"] = Pixmap()
		self["LogoSpinner"] = Pixmap()
		
		self["RedButton"] = StaticText(_("Command"))
		self["GreenButton"] = StaticText("")
		self["YellowButton"] = StaticText(_("Update"))
		self["BlueButton"] = StaticText(_("Mark"))
		self["InfoLabel"] = StaticText()
		
		self.__lastpath = {"listl" : "/", "listr" : "/"}
		self.__lastentry = {"listl" : ".", "listr" : "."}

		self.ListTimer = eTimer()
		self.ListTimer.callback.append(self.__UpdateEntry) if hasattr(self.ListTimer, 'callback') else setattr(self, '_tconn', self.ListTimer.timeout.connect(self.__UpdateEntry))
		
		self.UpdateLTimer = eTimer()
		self.UpdateLTimer.callback.append(self.__NowUpdateLSide) if hasattr(self.UpdateLTimer, 'callback') else setattr(self, '_tconn', self.UpdateLTimer.timeout.connect(self.__NowUpdateLSide))
		
		self.UpdateRTimer = eTimer()
		self.UpdateRTimer.callback.append(self.__NowUpdateRSide) if hasattr(self.UpdateRTimer, 'callback') else setattr(self, '_tconn', self.UpdateRTimer.timeout.connect(self.__NowUpdateRSide))

		self.filefilter=None
		self.__sortby=gpconfset.gcommander.sortItems.getValue()
		gcommanderthread.addCallback(self.CheckBGAction)
		self.onLayoutFinish.append(self.__firstStart)
		
	def KeyExit(self):
		#eFilewatch stoppen
		self.LSideWatch.stopWatching()
		self.RSideWatch.stopWatching()

		#letzten Pfad fuer l-Seite speichern
		sel = self["listl"].getCurrent()
		if sel:
			#print self.__lastpath["listl"] + "/.."
			if isinstance(sel[0], CBackItem):
				gpconfset.gcommander.listl_path.value = self.__lastpath["listl"] + "/.."
			else:
				gpconfset.gcommander.listl_path.value = sel[0].fullname
		#letzten Pfad fuer r-Seite speichern
		sel = self["listr"].getCurrent()
		if sel:
			if isinstance(sel[0], CBackItem):
				gpconfset.gcommander.listr_path.value = self.__lastpath["listr"] + "/.."
			else:
				gpconfset.gcommander.listr_path.value = sel[0].fullname

		Notifications.RemovePopup(BROWSER_NOTIFICATIONID)
		gcommanderthread.removeCallback(self.CheckBGAction)
		if gcommanderthread.getRunning():
			gcommanderthread.stop()
		gpconfset.gcommander.save()
		self.close(None)
		cleanModul("Plugins.GP5.geminifilebrowser.gcommanderhelp",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)

	def __firstStart(self):
		self.helpList.append((self["actions"], "GActions", [("menu", _("Menu"))]))
		self.helpList.append((self["actions"], "GActions", [("nextBouquet", _("go to the right list"))]))
		self.helpList.append((self["actions"], "GActions", [("prevBouquet", _("go to the left list"))]))
		self.helpList.append((self["actions"], "GActions", [("historyNext", _("go to the right list"))]))
		self.helpList.append((self["actions"], "GActions", [("historyBack", _("go to the left list"))]))
		self.helpList.append((self["actions"], "GActions", [("info", _("Information"))]))
		
		self.helpList.append((self["actions"], "GActions", [("1", _("Delete"))]))
		self.helpList.append((self["actions"], "GActions", [("2", _("Copy"))]))
		self.helpList.append((self["actions"], "GActions", [("3", _("Move"))]))
		self.helpList.append((self["actions"], "GActions", [("4", _("Permission"))]))
		self.helpList.append((self["actions"], "GActions", [("5", _("Rename"))]))
		self.helpList.append((self["actions"], "GActions", [("6", _("Create Symlink"))]))
		self.helpList.append((self["actions"], "GActions", [("7", _("Create new directory"))]))
		self.helpList.append((self["actions"], "GActions", [("8", _("Create new file"))]))
		self.helpList.append((self["actions"], "GActions", [("exit", _("Exit"))]))

		self["listl"].onSelectionChanged.append(self.selectionChanged)
		self["listl"].setListboxColors(self.session.desktop.getStyleID())
		self["listr"].onSelectionChanged.append(self.selectionChanged)
		self["listr"].setListboxColors(self.session.desktop.getStyleID())
		self["List0PathSel"].show()
		self["List1PathSel"].hide()
		self.setSpinnerLogo()

		watch=eFileEvent.CREATE | eFileEvent.DELETE | eFileEvent.CLOSE_WRITE | eFileEvent.MOVE | eFileEvent.ATTRIB
		#letzten Pfad fuer r-Seite lesen
		self.RSideWatch=None
		self.__currList = "listr"
		self.__lastpath["listr"] = gpconfset.gcommander.listr_path.value
		self.__path = getDirName(self.__lastpath["listr"])
		self.__filllist(self.__path, self.__currList)
		#eFilewatch
		self.RSideWatch = eFileWatch(self.__lastpath["listr"], False, watch);
		self.RSideWatch_conn = self.RSideWatch.fileChanged.connect(self.__UpdateRSide)
		self.RSideWatch.startWatching()

		#letzten Pfad fuer l-Seite lesen
		self.LSideWatch=None
		self.__currList = "listl"
		self.__lastpath["listl"] = gpconfset.gcommander.listl_path.value
		self.__path = getDirName(self.__lastpath["listl"])
		self.__filllist(self.__path, self.__currList)
		#eFilewatch
		self.LSideWatch = eFileWatch(self.__lastpath["listl"], False, watch);
		self.LSideWatch_conn = self.LSideWatch.fileChanged.connect(self.__UpdateLSide)
		self.LSideWatch.startWatching()
		
	def InternBGAction(self,msg):
		if msg and len(msg)>1 and (msg[0]['func']=="createnewplaylist" or msg[0]['func']=="addtoplaylist"):
			if msg[1]==True:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_INFO, timeout=5)
			else:
				self.session.open(MessageBox, msg[2], MessageBox.TYPE_ERROR, timeout=5)

	def getPathOtherPage(self):
		if self.__currList == "listl":
			return self.__lastpath["listr"]
		return self.__lastpath["listl"]
		
	def getMarketList(self):
		if len(self[self.__currList].markedlist)==0:
			sel = self[self.__currList].getCurrent()
			if sel and isinstance(sel[0], CDirItem):
				return ([sel[0]],0,1)
			elif sel and isinstance(sel[0], CFileItem):
				return ([sel[0]],1,0)
		else:
			count_d=count_f=0
			for x in self[self.__currList].markedlist:
				if isinstance(x, CDirItem):
					count_d += 1
				elif isinstance(x, CFileItem):
					count_f += 1
			return (self[self.__currList].markedlist,count_f,count_d)
		return (None, 0, 0)
		
	def SetBackPositionPath(self,item):
		if item:
			self[self.__currList].SetPosition(item.fullname)

#-----------------Update Linke Seite nach Watchevent oder Manuell------------

	def __UpdateLSide(self, watch=None, event=None):
		#print "fileWatchEvent__UpdateLSide", watch.getDirectory(), event.getFullPath()
		self.UpdateLTimer.start(400,True)
			
	def __NowUpdateLSide(self):
		sel = self["listl"].getCurrent()
		if sel:
			path = self.__lastpath["listl"]
			if pathExists(sel[0].fullname):#gefunden
				self.__lastpath["listl"] = sel[0].fullname
				self.__filllist(path, "listl")
			else:#setze neuen Index eins weniger
				index = self["listl"].getCurrentIndex()
				if index:
					self.__filllist(path, "listl", index-1)
			
#-----------------Update Rechte Seite nach Watchevent oder Manuell------------

	def __UpdateRSide(self, watch=None, event=None):
		#print "fileWatchEvent__UpdateRSide", watch.getDirectory(), event.getFullPath()
		self.UpdateRTimer.start(400,True)
		
	def __NowUpdateRSide(self):
		sel = self["listr"].getCurrent()
		if sel:
			path = self.__lastpath["listr"]
			if pathExists(sel[0].fullname):#Nicht gefunden
				self.__lastpath["listr"] = sel[0].fullname
				self.__filllist(path, "listr")
			else:#setze neuen Index eins weniger
				index = self["listr"].getCurrentIndex()
				if index:
					self.__filllist(path, "listr", index-1)

#----------------------------Update der Buttons--------------------------

	def selectionChanged(self):
		self.ListTimer.start(400,True)
		
	def __UpdateEntry(self):
		self["GreenButton"].setText("")
		self["InfoLabel"].setText("")
		self["InfoPic"].hide()
		
		sel = self[self.__currList].getCurrent()
		if sel:
			item = sel[0]
			#InfoLabel
			text=""
			market=1
			if len(self[self.__currList].markedlist):
				market=len(self[self.__currList].markedlist)
			listlen=len(self[self.__currList].list)
			if self.__lastpath[self.__currList] != "/":
				listlen-=1
			if isinstance(item, CBackItem):
				market=0
			else:
				if item.islink:
					text+="> " + getRealPath(item.fullname)
				if isinstance(item, CFileItem):
					text += "%s, %s" %(getHumanDate(item.date), getPermission(item))
					if item.ext!="":
						text += ", *.%s" %item.ext
			self["InfoLabel"].setText(" (%d/%d) %s" %(market,listlen,text))
			
			#green and info button
			if isinstance(item, CDirItem):
				self["InfoPic"].show()
			elif isinstance(item, CFileItem):
				if item.mediatype == "playlist" or item.mediatype == "txt":
					self["GreenButton"].setText(_("Start"))
					if item.size < VIEWMAXSIZE:
						self["InfoPic"].show()
				elif item.mediatype == "pythonscript" or item.mediatype == "shellscript":
					self["GreenButton"].setText(_("Execute"))
					if item.size < VIEWMAXSIZE:
						self["InfoPic"].show()
				elif item.mediatype == "package":
					self["GreenButton"].setText(_("Extract"))
					self["InfoPic"].show()
				elif item.mediatype == "debpackage":
					self["GreenButton"].setText(_("Install"))
					self["InfoPic"].show()
				elif item.mediatype == "kml":
					self["GreenButton"].setText(_("Show"))
				elif item.mediatype == "movie" or item.mediatype == "picture" or item.mediatype == "music":
					self["GreenButton"].setText(_("Start"))
					self["InfoPic"].show()
				elif item.mediatype == "iso":
					self["InfoPic"].show()
				elif item.mediatype == "url":
					self["GreenButton"].setText(_("Start"))
				elif GEMINIPDFFOUND and item.mediatype == "pdf":
					self["InfoPic"].show()
					self["GreenButton"].setText(_("Start"))

#------------------------------------------------------------------------
		
	def KeyUp(self):
		self[self.__currList].ListUp()
	
	def KeyDown(self):
		self[self.__currList].ListDown()
		
	def PageUp(self):
		self[self.__currList].PageUp()
	
	def PageDown(self):
		self[self.__currList].PageDown()
		
	def SelRList(self):
		self.__currList = "listl"
		self.selectionChanged()
		self["List0PathSel"].show()
		self["List1PathSel"].hide()
	
	def SelLList(self):
		self.__currList = "listr"
		self.selectionChanged()
		self["List1PathSel"].show()
		self["List0PathSel"].hide()
		
	def KeyOk(self):
		sel = self[self.__currList].getCurrent()
		if sel:
			if isinstance(sel[0], CBackItem):
				self.__filllist(sel[0].parentDir, self.__currList)
			elif isinstance(sel[0], CDirItem):
				self.__filllist(sel[0].fullname, self.__currList)
			elif gpconfset.gcommander.okisgreen.value:
				self.KeyGreen()
		
	def KeyUpdate(self):
		sel = self[self.__currList].getCurrent()
		if sel:
			path = self.__lastpath[self.__currList]
			self.__lastpath[self.__currList] = sel[0].fullname
			self.__filllist(path, self.__currList)
		
	def KeyMarked(self):
		self[self.__currList].invertEntry()
		self.KeyDown()
		
	def Key0(self):
		self[self.__currList].SetIndex(0)
		
	def setNewPath(self,dirname):
		self.__lastpath[self.__currList]=dirname
		
	def setNewEntry(self,fullname):
		Log.e(fullname)
		self.__lastentry[self.__currList]=getBaseName(fullname)

#---------------Kommandos---------------

	def Key1(self):
		self.commandCallback(("","delete",None))

	def Key2(self):
		self.commandCallback(("","copy",None))

	def Key3(self):
		self.commandCallback(("","move",None))

	def Key4(self):
		sel = self[self.__currList].getCurrent()
		if sel and sel[0] and not isinstance(sel[0], CBackItem):
			self.commandCallback((_("Permission"),"chmod",sel[0]))

	def Key5(self):
		sel = self[self.__currList].getCurrent()
		if sel and sel[0] and not isinstance(sel[0], CBackItem):
			self.commandCallback((_("Rename"),"rename",sel[0]))

	def Key6(self):
		sel = self[self.__currList].getCurrent()
		if sel and sel[0] and not isinstance(sel[0], CBackItem):
			self.commandCallback((_("Create symlink"),"symlink",sel[0]))

	def Key7(self):
		self.commandCallback((_("Create new directory"),"newdir",self.__lastpath[self.__currList]))

	def Key8(self):
		self.commandCallback((_("Create new file"),"newfile",self.__lastpath[self.__currList]))

	def KeyCommand(self):
		sel = self[self.__currList].getCurrent()
		if sel and sel[0] and not isinstance(sel[0], CBackItem):
			self.fillCommandList(sel[0],[],self[self.__currList].markedlist, "gcommander_key_red")
	
	def InternCommand(self,what,item):
		if what[1] == "markallfiles":
			self[self.__currList].markAll(True)
		elif what[1] == "markallext":
			self[self.__currList].markAll(True,item.ext)
		elif what[1] == "removemarks":
			self[self.__currList].markAll(False)
		elif what[1]=="move":
			filelist, cfile, cdir = self.getMarketList()
			if filelist:
				kwargs={'func': "BGmove", 'filelist': findhelpfiles(filelist), 'destdir' : self.getPathOtherPage()}
				if gpconfset.gcommander.ask.value:
					text = _("Are you sure?\n")
					if cfile>0:
						text += "\n" + _("Move %d files(s)?") %cfile
					if cdir>0:
						text += "\n" + _("Move %d directory(s)?") %cdir
					self.session.openWithCallback(boundFunction(self.StartDeleteCopyMove, kwargs), MessageBox, text)
				else:
					self.StartDeleteCopyMove(kwargs,True)
		elif what[1]=="copy":
			filelist, cfile, cdir = self.getMarketList()
			if filelist:
				kwargs={'func': "BGcopy", 'filelist': findhelpfiles(filelist), 'destdir' : self.getPathOtherPage()}
				if gpconfset.gcommander.ask.value:
					text = _("Are you sure?\n")
					if cfile>0:
						text += "\n" + _("Copy %d files(s)?") %cfile
					if cdir>0:
						text += "\n" + _("Copy %d directory(s)?") %cdir
					self.session.openWithCallback(boundFunction(self.StartDeleteCopyMove, kwargs), MessageBox, text)
				else:
					self.StartDeleteCopyMove(kwargs,True)

#---------------Menue Taste---------

	def KeyMenu(self):
		menu=[]
		
		sel = self[self.__currList].getCurrent()
		if sel:
			item=sel[0]
			menu.append((("* " if (self.__sortby == "sortname_a_z") else "") + _("Sort by ") + _("Name") + " (a-z)","sortname_a_z", item))
			menu.append((("* " if (self.__sortby == "sortname_z_a") else "") + _("Sort by ") + _("Name") + " (z-a)","sortname_z_a", item))
			menu.append((("* " if (self.__sortby == "sortdate_0_9") else "") + _("Sort by ") + _("Date") + " (0-9)","sortdate_0_9", item))
			menu.append((("* " if (self.__sortby == "sortdate_9_0") else "") + _("Sort by ") + _("Date") + " (9-0)","sortdate_9_0", item))
			menu.append((("* " if (self.__sortby == "sortsize_0_9") else "") + _("Sort by ") + _("Size") + " (0-9)","sortsize_0_9", item))
			menu.append((("* " if (self.__sortby == "sortsize_9_0") else "") + _("Sort by ") + _("Size") + " (9-0)","sortsize_9_0", item))
			menu.append((" ", "----"))
			#----hide-------
			if isinstance(item, CDirItem):
				menu.append((_("Hide folder"), "hideFolder", item))
			if isinstance(item, CFileItem):
				menu.append((_("Hide file"), "hideFile", item))
				if item.ext!="":
					menu.append((_("Hide all '.%s' files") %item.ext, "hideExt", item))
			if CHidefile.getHideEntrys():
				menu.append((_("Show hidden entries"), "showhide"))
			#----hide-end---
			
		menu.append((_("Settings"), "settings"))
		
		skinname="gcommander_key_menu"
		self.session.openWithCallback(self.__menuCallback, GeminiCBox, list=menu, skinname=skinname, iconPic=myLoadPixmap("menu_neutral.svg", GCOMM_IMAGES), custom_animation=searchAnimation(skinname))
		
	def __menuCallback(self, what=None):
		if what is None:
			return
		
		if what[1].startswith("sort"):
			gpconfset.gcommander.sortItems.setValue(what[1])
			self.__sortby=what[1]
			path = self.__lastpath[self.__currList]
			self.__lastpath[self.__currList] = what[2].fullname
			self.__filllist(path, self.__currList)
		elif what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Show System-Files"), gpconfset.gcommander.ssf))
			clist.append(getConfigListEntry(_("Duration in minutes?"), gpconfset.geminiGlobal.duration_inMin))
			clist.append(getConfigListEntry(_("Ask before delete, move or copy?"), gpconfset.gcommander.ask))
			clist.append(getConfigListEntry(_("Key Ok = Key Green"), gpconfset.gcommander.okisgreen))
			clist.append(getConfigListEntry(_("Cache-Directory") + " " + _("in"), gpconfset.geminiGlobal.cachedir))
			#---------
			#default = "none"
			#menu =[("none", _("Default"))]
			#try:
			#	for name in os.listdir("/usr/share/enigma2/iconpackages/"):
			#		menu.append((name, name))
			#		if name==gpconfset.geminiGlobal.iconpackages.getValue():
			#			default = name
			#except:
			#	pass
			#from Components.config import NoSave, ConfigSelection
			#gpconfset.geminiGlobal.tempIconpack = NoSave(ConfigSelection(default=default, choices = menu))
			#clist.append(getConfigListEntry(_("Iconpackage"), gpconfset.geminiGlobal.tempIconpack))
			#----------
			self.session.openWithCallback(self.__setupCallback, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="hideFolder":
			CHidefile.AddHideFolder(what[2].name)
			self.__NowUpdateLSide()
			self.__NowUpdateRSide()
		elif what[1]=="hideFile":
			CHidefile.AddHideFile(what[2].name)
			self.__NowUpdateLSide()
			self.__NowUpdateRSide()
		elif what[1]=="hideExt":
			CHidefile.AddHideExt(what[2].ext)
			self.__NowUpdateLSide()
			self.__NowUpdateRSide()
		elif what[1]=="showhide":
			menu=[]
			for x in CHidefile.getHideFolder():
				menu.append(("%s - %s" %(_("Folder"),x), x, 1))
			for x in CHidefile.getHideFile():
				menu.append(("%s - %s" %(_("File"),x), x, 2))
			for x in CHidefile.getHideExt():
				menu.append(("%s - '.%s'" %(_("Extension"),x), x, 3))
			self.session.openWithCallback(self.__ShowHideSelCallback, GeminiCBox, text=_("Press ok for visible"), list=menu)

	def __setupCallback(self, what=None):
		if what:
			CheckCacheDir()
			self.__NowUpdateLSide()
			self.__NowUpdateRSide()
			
	def __ShowHideSelCallback(self, what=None):
		if what:
			if what[2]==1:
				CHidefile.RemoveHideFolder(what[1])
			elif what[2]==2:
				CHidefile.RemoveHideFile(what[1])
			elif what[2]==3:
				CHidefile.RemoveHideExt(what[1])
			self.__NowUpdateLSide()
			self.__NowUpdateRSide()

#---------------------------------------------------
	def __filllist(self, path, currList, setindex=0):
		#Log.e(path)
		self[currList].list=[]
		index=setindex
		count=0
		tlist=getDirTree(path,self.__sortby,ssf=gpconfset.gcommander.ssf.getValue())
		if tlist==None:
			return
		tlistlen=len(tlist)
		
		for x in tlist:
			if setindex==0 and x.fullname == self.__lastpath[currList]:#suche nach Vollen Namen
				index = count
			elif setindex==0 and x.name ==  self.__lastentry[currList]:#suche nach Teilname
				index = count
			self[currList].list.append(self[currList].ListEntry(x,tlistlen))
			count += 1
			
		self[currList].SetList()
		self[currList].SetIndex(index)
		self[currList].markedlist=[]
		self.__lastpath[currList]=path
		self.__lastentry[currList]="."

		if currList == "listl":
			self["List0Path"].setText(" " + self.__lastpath["listl"])
			if self.LSideWatch:
				#Log.e("setDirectory LSideWatch %s" %self.__lastpath["listl"])
				self.LSideWatch.stopWatching()
				self.LSideWatch.setDirectory(self.__lastpath["listl"])
				self.LSideWatch.startWatching()
		else:
			self["List1Path"].setText(" " + self.__lastpath["listr"])
			if self.RSideWatch:
				#Log.e("setDirectory RSideWatch %s" %self.__lastpath["listl"])
				self.RSideWatch.stopWatching()
				self.RSideWatch.setDirectory(self.__lastpath["listr"])
				self.RSideWatch.startWatching()

#------------------------------------------------
	def KeyInfo(self):
		sel = self[self.__currList].getCurrent()
		if sel:
			item = sel[0]
			if isinstance(item, CDirItem):
				if item.dynPicPath:
					self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self[self.__currList].getList())
				else:
					total_size, filecount, dircount = FolderSize(item.fullname)
					text = getHumanSize(total_size) + "B " + _("in") + " "
					text += str(dircount) + " " + _("Directory(s)")
					text += " " + _("and") + " " + str(filecount) + " " + _("File(s)")
					self["InfoLabel"].setText(text)
			if isinstance(item, CFileItem):
				if item.size < VIEWMAXSIZE and (item.mediatype == "txt" or item.mediatype == "pythonscript" or item.mediatype == "shellscript" or item.mediatype == "playlist"):
					self.session.open(gFileList, item.fullname, titlename=item.name, skindef="big", custom_animation=searchAnimation("gcommander_file_info"))
				elif item.mediatype == "picture" or item.mediatype == "music" or item.mediatype == "movie" or item.mediatype == "iso" or item.mediatype == "pdf":
					self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self[self.__currList].getList())
				elif item.mediatype == "package":
					size = getPackInfo(item)
					if size:
						self.session.open(MessageBox, _("Needed %s disk space.") %getHumanSize(size), MessageBox.TYPE_INFO, timeout=5)
				elif item.mediatype == "debpackage":
					self.session.open(gFileList, item.fullname, cmdlist = ["opkg info %s" %item.fullname], titlename=_("Info"), extraExit="info", custom_animation=searchAnimation("gcommander_package_info"))

	def KeyGreen(self):
		sel = self[self.__currList].getCurrent()
		if sel:
			item = sel[0]
			if not isinstance(item, CFileItem):
				return
			if item.size < VIEWMAXSIZE and item.mediatype == "txt":#Text-File
				self.commandCallback((None,"showfile",item))
			elif item.mediatype == "pythonscript":#PY-Scripte
				self.commandCallback((None,"pythonscript",item))
			elif item.mediatype == "shellscript":#SH-Script
				self.commandCallback((None,"shellscript",item))
			elif item.mediatype == "kml":
				self.commandCallback((None,"showkml",item))
			elif item.mediatype == "url":
				self.commandCallback((None,"starthtml",item))
			elif item.mediatype == "pdf":#PDF
				self.commandCallback((None,"showpdf",item))
			elif item.mediatype == "package":#Pakete
				self.commandCallback((None,"extractpackage",item))
			elif item.mediatype == "debpackage":
				self.commandCallback((None,"installDebPackage",item))
			elif item.mediatype == "debpackage":
				from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
				startPackageInstall(self.session,item.fullname,True,True)
			elif item.mediatype == "picture":#Bilder
				itemlist=[]
				for x in self[self.__currList].getList():
					if isinstance(x[0], CFileItem) and x[0].mediatype=="picture":
						itemlist.append(x[0])
				from Plugins.GP5.geminicomm.GeminiPicPlayer import GeminiPicPlayer
				GEMINIPLAYERRUNNING["PicPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiPicPlayer, item, itemlist)
			elif item.mediatype == "movie":#Movies
				itemlist=[]
				for x in self[self.__currList].getList():
					if isinstance(x[0], CFileItem) and (x[0].mediatype=="movie" or x[0].mediatype=="iso"):
						itemlist.append(x[0])
				from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
				self.session.openWithCallback(self.SetBackPositionPath, GeminiMoviePlayer, item, itemlist)
			elif item.mediatype == "playlist":#Playlisten
				self.commandCallback((None,"parsePlaylist",item))
			elif item.mediatype == "music":#Sound
				itemlist=[]
				for x in self[self.__currList].getList():
					if isinstance(x[0], CFileItem) and x[0].mediatype=="music":
						itemlist.append(x[0])
				from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
				self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, item, itemlist)
