# -*- coding: utf-8 -*-
from .gaddontools import *
from .gaddontools import _
from .gaddonsIpkg import ScreenIpkg

from .gVersion import gVersion
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner, GeminiSetupSmall, GeminiCBox, GeminiTBox, GPMessagebox
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from Plugins.GP5.geminicomm.GeminiMoveScreen import GeminiMoveScreen

from Screens.Screen import Screen
from Screens.Standby import TryQuitMainloop
from Screens.MessageBox import MessageBox

from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry
from Tools.BoundFunction import boundFunction

class gAddonScreen(GPTileListScreen,GeminiSpinner):
	FUNC_REBOOT=2
	FUNC_RESTART=3

	def __init__(self, session):
		self.skinname=gpconfset.geminiaddon.skin_name.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self,gcommthread,myLoadPixmap("gpicon_addonmanager.svg", GADDON_IMAGES))
		gcommevent.startEvents("Addonmanager", False)#Event löschen
		self.FeedTimeout=gpconfset.geminiaddon.feedtimeout.getValue()

#----------------------------exit--------------------------

	def InternExit(self,restartsort=False,restartenigma=False):
		if restartsort==False and restartenigma==False and self.menuLevel>0 and len(self.WidgetList):
			item=self.WidgetList.get(0)
			if item and isinstance(item["item"],CBackItem):
				self.NaviIndex[0]=0
				self.KeyOk()
				return
				
		if self.menuLevel==0 and len(self.__TaskList):
			self.session.openWithCallback(self.ExitLast, GPMessagebox, _("Ignore tasks?"), timeout=5, default=True)
			return
				
		gpconfset.geminiaddon.save()
			
		del self.picLoads
		del self.picLoads_conn
		
		if self.newConfig:
			self.__AddonConfig={}
			for folder in self.itemlist:
				if isinstance(folder,CBackItem):
					continue
				self.__AddonConfig[folder.name]={}
				self.__AddonConfig[folder.name]['listsort']=folder.sortPara
				self.__AddonConfig[folder.name]['sortbye']=folder.metadata.get('sortbye',ADDONS_SORT_BY_NAME)
			CreateBytesToFile(GADDONSETUP,json.dumps(self.__AddonConfig))
		
		if restartenigma:
			if self.__kernelmodulesinstalled:
				self.session.open(TryQuitMainloop, self.FUNC_REBOOT)
			else:
				self.session.open(TryQuitMainloop, self.FUNC_RESTART)
		else:
			self.close(restartsort,self.session)
			cleanModul(__name__,GADDONDEBUG)

	def ExitLast(self, val=True):
		if val:
			self.__TaskList=[]
			self.InternExit()
		
	def __CheckExit(self,val):
		self.__TaskList=[]
		error=val[0]
		self.__kernelmodulesinstalled=val[1]
		if self.__kernelmodulesinstalled:
			self.session.openWithCallback(self.__CallbackRestart, GPMessagebox, _("Reboot Box required, execute?"), default=True)
		else:
			self.session.openWithCallback(self.__CallbackRestart, GPMessagebox, _("Restart Enigma required, execute?"), default=True)
		
	def __CallbackRestart(self,val=False):
		if val:
			self.InternExit(restartenigma=True)
		
#----------------------------start--------------------------

	def firstStart(self):
		self.__readSettings(True)
		self.__AddonConfig = readjson(filename=GADDONSETUP) or {}
		
		self.session.summary["LabelLCDTitle"].setText(_("Addon-Manager"))
		capa, avail, used = getFSsize("/")
		self.FreeSize=_("%s free of %s") %(getHumanSize(avail),getHumanSize(capa))
		
		self.ico_add = myLoadPixmap("ico_add.svg",GADDON_IMAGES)
		self.ico_remove = myLoadPixmap("ico_del.svg",GADDON_IMAGES)
		self.ico_update = myLoadPixmap("ico_update.svg",GADDON_IMAGES)
		self.ico_install = myLoadPixmap("ico_inst.svg",GADDON_IMAGES)
		
		self.upgrade_green = myLoadPixmap("upgrade.svg", GADDON_IMAGES)
		self.update_red = myLoadPixmap("command_red.svg", GCOMM_IMAGES)
		
		self.add_green = myLoadPixmap("add_green.svg", GCOMM_IMAGES)
		self.remove_red = myLoadPixmap("remove_red.svg", GCOMM_IMAGES)
		self.state_task = myLoadPixmap("state_task.svg", GCOMM_IMAGES)
		
		self.packagepic=myLoadPixmap("addon.svg",GADDON_IMAGES)
		self.packageholdpic=myLoadPixmap("addon_hold.svg",GADDON_IMAGES)
		
		self.newConfig=False
		self.menuLevel=0
		self.__updates=False
		self.__TaskList=[]
		self.__FullList=[]
		
		self.itemlist=ReadFilterConfig(self.__AddonConfig)
		self.afterMakeScreen()
		self.fillWidgetList()
		
		self["IconInfo"].instance.setPixmap(myLoadPixmap("info_neutral.svg", GCOMM_IMAGES))
		self["Icon0"].instance.setPixmap(self.update_red)
		self["Icon1"].instance.setPixmap(self.upgrade_green)
		self["Icon2"].instance.setPixmap(myLoadPixmap("skin_tile_yellow.svg" if (self.MAX_X==1) else "skin_list_yellow.svg", GCOMM_IMAGES))
		self["Icon3"].instance.setPixmap(myLoadPixmap("menu_blue.svg", GCOMM_IMAGES))
		self["Icon0"].hide()
		self["Icon1"].hide()
		
		self["HighlightTitle"].setText(_("Trying to download a new packetlist. Please wait..."))
		self["actions"].setEnabled(False)#Tastatur blocken
		gcommthread.add(ThreadItem({'type': "getPackages"},self.CheckBGAction,createPackageLists))
		self.setSpinnerLogo()
		
	def __readSettings(self, changed=False):
		if changed:
			feedTimeout=gpconfset.geminiaddon.feedtimeout.getValue()
			if self.FeedTimeout!=feedTimeout:
				self.FeedTimeout=feedTimeout
				NewAptConf(self.FeedTimeout)
			self.smallName=gpconfset.geminiaddon.smallname.getValue()
			self.showMessages=gpconfset.geminiaddon.messages.getValue()
	
#--------------------------------Info---------------------------------------

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CStreamItem):
			getPackageInfo(item)
			getMetaInfo(item)
			self.session.open(GeminiInfoScreen, item)

#--------------------------------Blue---------------------------------------

	def ExternMenu(self,menu):
		item=self.getCurrentEntry()
		if self.menuLevel==0:
			menu.append((_("Settings"), "settingsMain"))
			menu.append((_("move category"), "movemode"))
			menu.append((" ", "----"))
			menu.append((_("Show repository/sources"), "repository"))
			menu.append((_("Repair defective packages"), "repair"))
			menu.append((_("Remove unnecessary packages"), "autoremove"))
			menu.append((_("Install local packages"), "installlocal"))
		else:
			if isinstance(item,CStreamItem):
				if item.metadata.get('hold'):
					menu.append((_("Package not hold"), "notholdpackage", item))
				else:
					menu.append((_("Hold package"), "holdpackage", item))
		
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="settingsMain":
			clist = []
			clist.append(getConfigListEntry(_("Show confirmation messages?"), gpconfset.geminiaddon.messages))
			clist.append(getConfigListEntry(_("Shorten package name in packagelist"), gpconfset.geminiaddon.smallname))
			clist.append(getConfigListEntry(_("Feed Timeout"), gpconfset.geminiaddon.feedtimeout))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="movemode":
			index=self.NaviIndex[0]-2
			if index<0:
				index=0
			slist=[]
			self.fixList=[]
			for x in self.itemlist:
				if x.ID=="gaddon_search" or x.ID=="gaddon_task":
					self.fixList.append(x)
				else:
					slist.append(x)
			self.session.openWithCallback(self.__callbackMove, GeminiMoveScreen, slist, index, custom_animation=searchAnimation("gcomm_move_screen"))
		elif what[1]=="holdpackage":
			error=PackageHold(what[2].name, "hold")
			if not error:
				what[2].metadata['hold']=True
				what[2].staticPic="addon_hold.svg"
				self.UpdateCurrEntry()
			else:
				self.session.open(GPMessagebox, error, timeout=5, iserror=True)
		elif what[1]=="notholdpackage":
			error=PackageHold(what[2].name, "unhold")
			if not error:
				what[2].metadata['hold']=False
				what[2].staticPic="addon.svg"
				self.UpdateCurrEntry()
			else:
				self.session.open(GPMessagebox, error, timeout=5, iserror=True)
		elif what[1]=="repository":
			text= getSources()
			self.session.open(GeminiTBox, text, iconPic=myLoadPixmap("gpicon_addonmanager.svg", GADDON_IMAGES), titletext=_("Show repository/sources"), skinname="GeminiTBoxBig", custom_animation=searchAnimation("gcomm_text_box_big"))
		elif what[1]=="repair":
			self.session.open(ScreenIpkg, cmdList=[(IPKG_REPAIR,"")])
		elif what[1]=="autoremove":
			self.session.open(ScreenIpkg, cmdList=[(IPKG_AUTOREMOVE,"")])
		elif what[1]=="installlocal":
			self.session.openWithCallback(self.__callbackBrowser, SmallFileBrowser, gpconfset.geminiaddon.lastlocal.getValue(), showFiles=True, matchingPattern="^.*\.(ipk)", title=_("Select a package"), custom_animation=searchAnimation("gcomm_file_browser"))

	def __callbackMove(self,newlist=None):
		if newlist:
			self.itemlist=self.fixList
			count=0
			for x in newlist:
				x.sortPara=count
				count+=1
			self.itemlist+=newlist
			self.WidgetList.clear()
			self.fillWidgetList()
			self.newConfig=True
			
	def __callbackBrowser(self,package=None):
		if package:
			gpconfset.geminiaddon.lastlocal.setValue(getDirName(package)+"/")
			cmdList = []
			cmdList.append((IPKG_INSTALL_LOCAL,package))
			cmdList.append((IPKG_REPAIR,""))
			self.session.openWithCallback(self.__CheckExit, ScreenIpkg, cmdList)

#--------------------------------Yellow---------------------------------------

	def ExternSort(self,menu,icon):
		if self.menuLevel>0:
			del menu[:]
		if self.menuLevel==1:#Sortierung anzeigen
			lastItem=self.ListHistory[-1][0]#letzte Item holen
			menu.append((("* " if (lastItem.metadata['sortbye'] == ADDONS_SORT_BY_NAME) else "") + _("Sort by ") + _("Name"), ADDONS_SORT_BY_NAME, lastItem))
			menu.append((("* " if (lastItem.metadata['sortbye'] == ADDONS_SORT_BY_INST) else "") + _("Sort by ") + _("installed"), ADDONS_SORT_BY_INST, lastItem))
			menu.append((("* " if (lastItem.metadata['sortbye'] == ADDONS_SORT_BY_NOINST) else "") + _("Sort by ") + _("not installed"), ADDONS_SORT_BY_NOINST, lastItem))
			menu.append((("* " if (lastItem.metadata['sortbye'] == ADDONS_SORT_BY_UPDATE) else "") + _("Sort by ") + _("update"), ADDONS_SORT_BY_UPDATE, lastItem))
			menu.append((("* " if (lastItem.metadata['sortbye'] == ADDONS_SORT_BY_HOLD) else "") + _("Sort by ") + _("hold packages"), ADDONS_SORT_BY_HOLD, lastItem))
			
	def __SortFolder(self,sort,slist):
		try:
			if sort==ADDONS_SORT_BY_NAME:
				slist.sort(key=lambda n: (hasattr(n,"metadata") and n.name))
			elif sort==ADDONS_SORT_BY_INST:
				slist.sort(key=lambda n: (hasattr(n,"metadata") and n.metadata.get('Installed')),reverse=True)
			elif sort==ADDONS_SORT_BY_NOINST:
				slist.sort(key=lambda n: (hasattr(n,"metadata") and n.metadata.get('Installed')))
			elif sort==ADDONS_SORT_BY_UPDATE:
				slist.sort(key=lambda n: (hasattr(n,"metadata") and n.metadata.get('Update')),reverse=True)
			elif sort==ADDONS_SORT_BY_HOLD:
				slist.sort(key=lambda n: (hasattr(n,"metadata") and n.metadata.get('hold')),reverse=True)
		except Exception as e:
			Log.e(e)
			
	def ExtSortCallback(self, what=None):
		if isinstance(what[1],int):
			sort=what[1]
			lastitem=what[2]
			if lastitem.metadata['sortbye'] != sort:
				lastitem.metadata['sortbye']=sort
				self.newConfig=True
				
				self.__SortFolder(sort,lastitem.items)
				self.itemlist=lastitem.items[:]
				self.itemlist.insert(0,CBackItem())
				self.WidgetList.clear()
				self.fillWidgetList()

		elif what[1].startswith("gcommanderlist_"):
			gpconfset.geminiaddon.skin_name.setValue(what[1])
			self.KeyExitUp(True)

#--------------------------------Green---------------------------------------
	
	def KeyGreen(self):
		if self.menuLevel==0 and self.__updates:
			self.session.openWithCallback(self.__startUpgrade, GPMessagebox, _("Start upgrade? Reboot or Restart after 'Upgrade' !!!"), default=True)
		else:
			item=self.getCurrentEntry()
			if item and isinstance(item,CStreamItem) and (not item.metadata.get('Installed') or item.metadata.get('action')==IPKG_REMOVE):
				if item.metadata.get('action')==IPKG_REMOVE:
					item.metadata['action']=0
				else:
					item.metadata['action']=IPKG_INSTALL
					if self.showMessages:
						self.session.open(GPMessagebox, _("marked to install"), timeout=2)
				self.UpdateCurrEntry()
				cleanTasklist(self.__TaskList,item)
				self.__UpdateTaskWidgetList()
			
	def __startUpgrade(self,ret=None):
		if ret:
			self.session.openWithCallback(self.__CheckExit, ScreenIpkg, cmdList=[(IPKG_UPGRADE,"")])

#--------------------------------Red-----------------------------------------
	
	def KeyRed(self):
		item=self.getCurrentEntry()
		if self.menuLevel==0:
			if len(self.__TaskList):
				text=_("Start tasks")+"?\n"
				install=0
				remove=0
				update=0
				for x in self.__TaskList:
					if x.metadata.get('action')==IPKG_UPDATE:
						if x.metadata.get('hold'):
							continue
						update+=1
					if x.metadata.get('action')==IPKG_INSTALL:
						install+=1
					if x.metadata.get('action')==IPKG_REMOVE:
						remove+=1
						
				if remove:
					text+="\n %s: %d %s" %(_("Remove"),remove, _("Package(s)"))
				if update:
					text+="\n %s: %d %s" %(_("Update"),update, _("Package(s)"))
				if install:
					text+="\n %s: %d %s" %(_("Install"),install, _("Package(s)"))

				self.session.openWithCallback(self.__startUpdate, MessageBox, text)
			return
		
		if item and isinstance(item,CStreamItem) and item.metadata.get('action')==IPKG_UPDATE:
			self.session.openWithCallback(boundFunction(self.__cancelUpdate, item), GPMessagebox, _("Do not update package '%s'?") %item.name, default=False)
		elif item and isinstance(item,CStreamItem) and (item.metadata.get('Installed') or item.metadata.get('action')==IPKG_INSTALL):
			if item.metadata.get('action')==IPKG_INSTALL:
				item.metadata['action']=0
			else:
				item.metadata['action']=IPKG_REMOVE
				if self.showMessages:
					self.session.open(GPMessagebox, _("marked to remove"), timeout=2)
			self.UpdateCurrEntry()
			cleanTasklist(self.__TaskList,item)
			self.__UpdateTaskWidgetList()

	def __startUpdate(self, isok=None):
		if isok:
			cmdList=[]
			for x in self.__TaskList:
				if x.metadata.get('action')==IPKG_UPDATE:#bei Update vom Paket reicht Install
					if not x.metadata.get('hold'):#wenn gehalten kein Update
						cmdList.append((IPKG_INSTALL,x.name))
				else:
					cmdList.append((x.metadata.get('action'),x.name))
			if len(cmdList):
				self.session.openWithCallback(self.__CheckExit, ScreenIpkg, cmdList=cmdList)
			
	def __cancelUpdate(self, item=None, isok=None):
		if isok:
			item.metadata['action']=0
			self.UpdateCurrEntry()
			cleanTasklist(self.__TaskList,item)
			self.__UpdateTaskWidgetList()
			
	def __UpdateTaskWidgetList(self):
		if self.menuLevel==1:
			lastItem=self.ListHistory[-1][0]#letzte Item holen
			if lastItem.ID=="gaddon_task":
				if len(self.__TaskList):
					self.itemlist=[]
					self.itemlist.append(CBackItem())
					self.itemlist.extend(self.__TaskList)
					self.NaviIndex=[0,0,0,-1]
					self.WidgetList.clear()
					self.fillWidgetList()
				else:
					self.KeyExitUp()

#-----------------------------------------------------------------------
	
	def __callbackSearch(self,NewTaskList=None):
		if NewTaskList:
			self.WidgetList.clear()
			self.fillWidgetList()
		
	def setScreenIcons(self,item):
		if isinstance(item,CStreamItem) and not item.metadata.get('Description'):
			getPackageInfo(item)
			
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["IconInfo"].hide()
		
		if self.menuLevel==0:
			self.setLCDWidgets("LabelLCDTitle","%s v%s" %(_("Addon-Manager"),gVersion))
			if self.__updates:
				self["Icon1"].show()
			if len(self.__TaskList):
				self["Icon0"].show()
		else:
			if isinstance(item,CStreamItem):
				if self.smallName and item.metadata.get("filtername"):
					self.setLCDWidgets("LabelLCDTitle",item.metadata.get("filtername"))
				if item.metadata.get('hold'):
					self.setLCDWidgets("PictureLCD",self.packageholdpic)
				else:
					self.setLCDWidgets("PictureLCD",self.packagepic)

		if isinstance(item,CDirItem):
			text=""
			if hasattr(item,"items") and len(item.items):
				text="%d %s" %(len(item.items),_("Entrie(s)"))
			if item.ID=="gaddon_task":
				text="%d %s" %(len(self.__TaskList),_("Entrie(s)"))
			if self.MAX_X>1:
				text+="\n"+item.metadata.get('Description',"")
			else:
				text+="\n"+self.FreeSize
			self["HighlightInfo"].setText(text)
		elif isinstance(item,CStreamItem):
			self["IconInfo"].show()
			text="%s: %s" %(_("Version"),item.metadata.get('Version',""))
			if 'oldVersion' in item.metadata:
				text+=" -> %s %s" %(_("old"),item.metadata['oldVersion'])
			if 'Description' in item.metadata:
				text+="\n%s: %s" %(_("Description"),item.metadata.get('Description',""))
			self["HighlightInfo"].setText(text)
			
			if item.metadata.get('Installed'):
				self["Icon0"].show()
				self["Icon1"].hide()
			else:
				self["Icon1"].show()
				self["Icon0"].hide()
				
			if item.metadata.get('action')==IPKG_INSTALL:
				self["Icon1"].hide()
				self["Icon0"].show()
				
			if item.metadata.get('action')==IPKG_REMOVE:
				self["Icon0"].hide()
				self["Icon1"].show()

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list, widget_desc_list, widget_pic, widget_symbol, widget_rating=False):
		#Log.e("%s %s %s %s %s %s %r" %(widget_title, widget_info, widget_text_list, widget_desc_list, widget_pic, widget_symbol, widget_rating))
		
		if widget_symbol:
			pic=None
			if isinstance(item,CStreamItem):
				if item.metadata.get('Installed'):
					pic=self.ico_install
				#if item.metadata.get('Update'):
				#	pic=self.ico_update
					
				if 'action' in item.metadata:
					if item.metadata['action']==IPKG_UPDATE:
						pic=self.ico_update
					if item.metadata['action']==IPKG_REMOVE:
						pic=self.ico_remove
					if item.metadata['action']==IPKG_INSTALL:
						pic=self.ico_add
			elif isinstance(item,CDirItem) and item.ID=="gaddon_task" and len(self.__TaskList):
				pic=self.state_task
			
			if pic:
				self[widget_symbol].setPixmap(pic)
				self[widget_symbol].show()
			else:
				self[widget_symbol].hide()
			
		if widget_pic:
			pic=None
			if isinstance(item,CBackItem):
				pic=myLoadPixmap(item.staticPic, GCOMM_IMAGES)
			elif isinstance(item,CDirItem) or isinstance(item,CStreamItem):
				if item.staticPic and item.staticPicFolder:
					pic=myLoadPixmap(item.staticPic, item.staticPicFolder)
				elif pathExists(GCOMM_IMAGES+item.staticPic):
					pic=myLoadPixmap(item.staticPic, GCOMM_IMAGES)
				else:
					pic=myLoadPixmap(item.staticPic, GADDON_IMAGES)
			if pic:
				self[widget_pic].setPixmap(pic)
				self[widget_pic].show()
				
		#Titel
		if widget_title:
			if len(self.__TaskList) and self.menuLevel==0:
				self[widget_title].setText(_("Warning %d task(s)... Please start with red button") %len(self.__TaskList))
			else:
				text=item.name
				if isinstance(item,CStreamItem) and self.smallName and item.metadata.get("filtername"):
					text=item.metadata.get("filtername")
				self[widget_title].setText(text)
				self[widget_title].show()
		if widget_text_list:
			text=item.name
			if isinstance(item,CStreamItem) and self.smallName and item.metadata.get("filtername"):
				text=item.metadata.get("filtername")
			if isinstance(item,CDirItem):
				if hasattr(item,"items") and len(item.items):
					text+=" (%d)" %len(item.items)
				if item.ID=="gaddon_task":
					text+=" (%d)" %len(self.__TaskList)
			self[widget_text_list].setText(text)
			self[widget_text_list].show()
		#Beschreibung
		if widget_desc_list:
			text=""
			if isinstance(item,CDirItem):
				text+=item.metadata.get('Description',"")
			if isinstance(item,CStreamItem):
				text+="%s: %s" %(_("Version"),item.metadata.get('Version',""))
				if 'oldVersion' in item.metadata:
					text+=" -> %s %s" %(_("old"),item.metadata['oldVersion'])
			self[widget_desc_list].setText(text)
			self[widget_desc_list].show()
		
	def KeyOk(self):
		item=self.getCurrentEntry()
		if item:
			if isinstance(item,CDirItem):
				if hasattr(item,"items") and len(item.items):
					self["Icon0"].instance.setPixmap(self.remove_red)
					self["Icon1"].instance.setPixmap(self.add_green)
					
					self.ListHistory.append((item, self.itemlist[:]))
					self.itemlist=[]
					self.itemlist.append(CBackItem())
					if len(item.items):
						self.itemlist.extend(item.items)
					self.NaviIndex=[0,0,0,-1]
					self.WidgetList.clear()
					self.fillWidgetList()
					self.menuLevel+=1
				elif item.ID=="gaddon_task":
					self["Icon0"].instance.setPixmap(self.remove_red)
					self["Icon1"].instance.setPixmap(self.add_green)
					if len(self.__TaskList):
						self.ListHistory.append((item, self.itemlist[:]))
						self.itemlist=[]
						self.itemlist.append(CBackItem())
						self.itemlist.extend(self.__TaskList)
						self.NaviIndex=[0,0,0,-1]
						self.WidgetList.clear()
						self.fillWidgetList()
						self.menuLevel+=1
					else:
						self.session.open(GPMessagebox, _("No tasks"), timeout=3)
				elif item.ID=="gaddon_search":
					from .gaddonsearch import AddonSearch
					self.session.openWithCallback(self.__callbackSearch, AddonSearch, gpconfset.geminiaddon.search_addon, self.__FullList, self.__TaskList)
					
			elif isinstance(item,CBackItem):
				self["Icon0"].instance.setPixmap(self.update_red)
				self["Icon1"].instance.setPixmap(self.upgrade_green)
				self.itemlist=[]
				lastHistory=self.ListHistory.pop()
				self.menuLevel=0
				self.itemlist=lastHistory[1]
				self.WidgetList.clear()
				self.fillWidgetList(setnew_fillScreen=False)
				self.SetBackPositionPath(lastHistory[0].name)

			elif isinstance(item,CStreamItem):
				if item.metadata.get('Installed'):
					if item.metadata.get('action')==IPKG_REMOVE:
						item.metadata['action']=0
					else:
						item.metadata['action']=IPKG_REMOVE
						if self.showMessages:
							self.session.open(GPMessagebox, _("marked to remove"), timeout=2)
					self.UpdateCurrEntry()
					cleanTasklist(self.__TaskList,item)
					self.__UpdateTaskWidgetList()
				else:
					if item.metadata.get('action')==IPKG_INSTALL:
						item.metadata['action']=0
					else:
						item.metadata['action']=IPKG_INSTALL
						if self.showMessages:
							self.session.open(GPMessagebox, _("marked to install"), timeout=2)
					self.UpdateCurrEntry()
					cleanTasklist(self.__TaskList,item)
					self.__UpdateTaskWidgetList()

	def InternBGAction(self,rawdata):
		kwargs=rawdata[0]
		data=rawdata[1]
		
		self["actions"].setEnabled(True)
		self["HighlightTitle"].setText("")

		if isinstance(data,tuple) and data[0]=="error":
			self.session.open(GPMessagebox, data[1], timeout=5, iserror=True)
		else:
			if data and kwargs.get("type")=="getPackages":
				self.__fillList(data)
				
				
	def __fillList(self,plist):
		#Log.e(len(plist))
		self.__TaskList=[]
		self.__FullList=plist
		
		for folder in self.itemlist:
			if folder.ID=="gaddon_search":
				continue

			for package in self.__FullList:
				if package.metadata.get('Update'):
					self.__updates=True
					self["Icon1"].show()
					if folder.ID=="gaddon_task":
						self.__TaskList.append(package)
				
				if folder.name=="All":
					folder.items.append(package)
				else:
					for fil in folder.filter:
						if package.name.startswith(fil):
							package.metadata['filtername']=package.name[len(fil):]#Name kürzen
							if len(package.metadata['filtername'])>1 and package.metadata['filtername'][0]=="-":
								package.metadata['filtername']=package.metadata['filtername'][1:]
							folder.items.append(package)

			sort=folder.metadata.get('sortbye',0)
			if sort:
				self.__SortFolder(sort,folder.items)

			self.WidgetList.clear()
			self.fillWidgetList()
