# -*- coding: utf-8 -*-
from .gaddontools import *
from .gaddontools import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner, GPMessagebox
from Plugins.GP5.geminicomm.GeminiSearchScreen import GeminiSearchScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen

from Tools.BoundFunction import boundFunction

class AddonSearch(GeminiSearchScreen, GeminiSpinner):
	def __init__(self, session, ConfigSearchItem, FullPackagelist, Tasklist):
		GeminiSearchScreen.__init__(self, session, ConfigSearchItem)
		GeminiSpinner.__init__(self,self,myLoadPixmap("gemini_logo.svg", GCOMM_IMAGES))
		self.__FullPackagelist=FullPackagelist
		self.__Tasklist=Tasklist
		self.__NewTaskList=False
		
	def getRunning(self):
		return False
		
	def firstStart(self):
		self["ExtraPic"].setPixmap(myLoadPixmap("info_neutral.svg", GCOMM_IMAGES))
		self["ExtraPic"].hide()
		self.setSpinnerLogo()
		self["Pic"].setPixmap(myLoadPixmap("gpicon_addonmanager.svg", GADDON_IMAGES))
		
	def ExternExit(self,item):
		self.close(self.__NewTaskList)
		cleanModul(__name__,GADDONDEBUG)
		
	def SearchStart(self,keyword):
		searchstr = keyword.lower()
		self["ExtraPic"].hide()
		mlist=[]
		for x in self.__FullPackagelist:
			if len(x.name)>=len(searchstr):
				if x.name.lower().find(searchstr)>=0:
					status=""
					if x.metadata.get("Installed"):
						status=_("installed")
						if x.metadata.get('action')==IPKG_UPDATE:
							status=_("update required")
					if x.metadata.get('action')==IPKG_REMOVE:
						status=_("will be deleted")
					if x.metadata.get('action')==IPKG_INSTALL:
						status=_("to install")

					mlist.append((x, self.seppic, x.name, status, x.metadata.get("Version","")))
		
		if len(mlist):
			self["itemlist"].setList(mlist)
		else:
			self.errDeferred(_("%s not found") %_("Entry"))
		
	def KeyOk(self):
		sel = self["itemlist"].getCurrent()
		if sel:
			item = sel[0]
			if item.metadata.get('action'):
				self.session.openWithCallback(boundFunction(self.__CallbackDelTaskList, item), GPMessagebox, _("Delete from task list?"), default=False)
			else:
				if item.metadata.get("Installed"):
					self.session.openWithCallback(boundFunction(self.__CallbackRemove2TaskList, item), GPMessagebox, _("Remove package")+"?", default=True)
				else:
					self.session.openWithCallback(boundFunction(self.__CallbackAdd2TaskList, item), GPMessagebox, _("Install package")+"?", default=True)

	def __CallbackDelTaskList(self,item,val=False):
		if val:
			self.__NewTaskList=True
			item.metadata['action']=0
			cleanTasklist(self.__Tasklist, item)
			
			newListEntry=(item, self.seppic, item.name, "", item.metadata.get("Version",""))
			self["itemlist"].modifyEntry(self["itemlist"].getIndex(),tuple(newListEntry))
			
	def __CallbackAdd2TaskList(self,item,val=False):
		if val:
			self.__NewTaskList=True
			item.metadata['action']=IPKG_INSTALL
			cleanTasklist(self.__Tasklist, item)
			
			newListEntry=(item, self.seppic, item.name, _("marked for installation"), item.metadata.get("Version",""))
			self["itemlist"].modifyEntry(self["itemlist"].getIndex(),tuple(newListEntry))
			
	def __CallbackRemove2TaskList(self,item,val=False):
		if val:
			self.__NewTaskList=True
			item.metadata['action']=IPKG_REMOVE
			cleanTasklist(self.__Tasklist, item)
			
			newListEntry=(item, self.seppic, item.name, _("marked for deinstallation"), item.metadata.get("Version",""))
			self["itemlist"].modifyEntry(self["itemlist"].getIndex(),tuple(newListEntry))
	
	def UpdateEntry(self):
		item = self.GetCurrentListEntry()
		if item:
			self["ExtraPic"].show()
			if item.dynPicPath:
				if pathExists(item.dynPicPath):
					#Log.e("Start decode %s" %item.dynPicPath)
					self.highlightPic.startDecode(item.dynPicPath)
				else:
					if item.PicLoaded==False:
						item.PicLoaded=True
						self.setSpinnerLogo()
						#Log.e("Start Download %s" %item.dynPicUrl)
						gpDownloader().start(item.dynPicUrl,self.PictureDownload,item,filename=item.dynPicPath)
			elif item.staticPic:
				if pathExists(GCOMM_IMAGES+item.staticPic):
					pic=myLoadPixmap(item.staticPic, GCOMM_IMAGES)
				else:
					pic=myLoadPixmap(item.staticPic, GADDON_IMAGES)
				if pic:
					self["Pic"].setPixmap(pic)
	
	def KeyInfo(self):
		item = self.GetCurrentListEntry()
		if item:
			gpconfset.geminiGlobal.searchTemp.help_window.hide()
			getPackageInfo(item)
			getMetaInfo(item)
			self.session.openWithCallback(self.__afterInfo, GeminiInfoScreen, item)
			
	def __afterInfo(self,val=None):
		gpconfset.geminiGlobal.searchTemp.help_window.show()
