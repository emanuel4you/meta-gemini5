# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcastfile import *
from .netcasttools import _

from .gVersion import gVersion

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner, GeminiSetupSmall, GeminiCBox, startPackageInstall, GeminiTBox, gUniSetup, GPMessagebox
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiMoveScreen import GeminiMoveScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GeminiBouquetClass import GPBouquet, createService4Enigma, ServiceTypMenue
from Plugins.GP5.geminicomm.linkparser import contentparser
from Plugins.GP5.geminicomm.gcommplaylist import createPlaylistMenu
from .netcastepg import gpepgloader

from Screens.EpgSelection import EPGSelection
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.config import getConfigListEntry, config

#-----------------------------------------------------------------------

class Netcast(GPTileListScreen,GeminiSpinner,GPBouquet):
	def __init__(self, session):
		self.skinname=gpconfset.gemininetcast.skin_name.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		self.MainLogo=myLoadPixmap("gpicon_netcast.svg", GNETCAST_IMAGES)
		GeminiSpinner.__init__(self,gcommthread,self.MainLogo)
		GPBouquet.__init__(self, session)

	def __readSettings(self, what=None):
		if what:
			self.UseLongExit=gpconfset.gemininetcast.long_exit.getValue()
			self.UseShortExit=gpconfset.gemininetcast.short_exit.getValue()
			self.SortingEntries = gpconfset.gemininetcast.sortNetcast.getValue()
			self.ShowDisplayPics = gpconfset.gemininetcast.display_pics.getValue()
		
	def firstStart(self):
		self.__readSettings(True)
		try:
			readServerList()
		except Exception as e:
			Log.e("firstStart %s" %str(e))
		self.menuLevel=0
		
		self.newConfig=False
		self.newFavo=False
		self.AutostartFolder=gpconfset.gemininetcast.autostart_netcast.getValue()
		readNetcastFavolist()
		self.Mainlist=getMainlist()

		serverlist=[]
		#Externe Module laden
		self.__serverFunctionList={}
		for ser,val in NETCASTSERVER.items():
			try:
				if val.mediatype=="api":
					importclass=ser.split("_")[1]
					func=myImportModule("Plugins.GP5.lib.%s_lister:%s" %(importclass,importclass))
					if func:
						func.setInstance(val,self)
						self.__serverFunctionList[importclass]=func
				serverlist.append(val)
			except Exception as e:
				Log.e("serverlist %s" %str(e))

		self.Mainlist.extend(serverlist)
		#Sortieren
		sortlist=gpconfset.gemininetcast.sort_netcast.getValue()
		index=0
		for sort in sortlist.split(","):
			index+=1
			for x in self.Mainlist:
				if sort==x.ID:
					x.sortPara=index
					break
		self.Mainlist.sort()

		self.__livePic=myLoadPixmap("state_live.svg",GCOMM_IMAGES)
		self.__trailerPic=myLoadPixmap("state_trailer.svg",GCOMM_IMAGES)
		self.__recPic=myLoadPixmap("state_rec.svg",GCOMM_IMAGES)
		self.__upcomingPic=myLoadPixmap("state_upcoming.svg",GCOMM_IMAGES)
		self.__sortPic=myLoadPixmap("sort_yellow.svg",GCOMM_IMAGES)
		self.__bookmarkPic=myLoadPixmap("bookmark.svg", GCOMM_IMAGES)
		
		self.itemlist=self.Mainlist[:]
		self.setSpinnerLogo()
		self.afterMakeScreen()
		self.fillWidgetList()
		
		self["Icon0"].instance.setPixmap(myLoadPixmap("remove_red.svg", GCOMM_IMAGES))
		self["Icon1"].instance.setPixmap(myLoadPixmap("add_green.svg", GCOMM_IMAGES))
		self["Icon0"].hide()
		#Autostart
		
		count=0
		index=-1
		for x in self.Mainlist:
			if x.ID==self.AutostartFolder:
				index=count
			count+=1
		if index>=0:
			self.NaviIndex=[int(index),0,0,-1]
			self.KeyOk()
		
	def InternExit(self,restart=False, force=False):
		if self.UseShortExit==False and self.menuLevel>0 and restart==False and len(self.WidgetList):
			item=self.WidgetList.get(0)
			if item:
				if isinstance(item["item"],CBackItem):
					self.NaviIndex[0]=0
					self.KeyOk()
					return
		#Externe Module entfernen
		try:
			for name, func in self.__serverFunctionList.items():
				if func and hasattr(func,"NetcastExit"):
					func.NetcastExit()
				pos=str(func).find("_lister.")
				if pos:
					#print str(func)[1:pos+7]
					cleanModul(str(func)[1:pos+7])
				del func
		except Exception as e:
			Log.e(e)
		#Favo
		if self.newFavo:
			writeNetcastFavolist()
		del NETCASTFAVORITELIST[:]
		#Config
		if self.newConfig:
			gpconfset.gemininetcast.autostart_netcast.setValue(self.AutostartFolder)
			sortlist=[]
			for x in self.Mainlist:
				sortlist.append(x.ID)
			gpconfset.gemininetcast.sort_netcast.setValue(",".join(sortlist))
			
		if gpconfset.gemininetcast.remove_tmpdir.getValue():
			RemoveCacheFiles()

		gpconfset.gemininetcast.save()

		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul(__name__,GNETCASTDEBUG)

#-------------------------------------------------

	def ExternNewPage(self,pageid):
		for ID,api in self.__serverFunctionList.items():
			if api and hasattr(api,"NewPage"):
				api.NewPage()

	def setScreenIcons(self,item):
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["Icon2"].hide()
		self["Icon3"].hide()
		self["IconInfo"].hide()

		#Daten für ein Item nachladen
		if isinstance(item,CStreamItem) or isinstance(item,CDirItem):
			ID=item.metadata.get("Server-ID")
			if ID:
				api=ID.split("_")[1]
				func=self.__serverFunctionList.get(api)
				if func and hasattr(func,"NewItem"):
					func.NewItem(item)
		
		#LCD
		self.setLCDWidgets("LabelLCDTitle",item.name)
		if self.ShowDisplayPics and isinstance(item,CStreamItem):
			if self.PictureLCD and item.dynPicPath and pathExists(item.dynPicPath):
				if not getExtension(item.dynPicPath):#Keine Extension
					realtype=CreateRealFileType(item.dynPicPath)
					if realtype:
						if not pathExists(realtype):
							copyfile(item.dynPicPath,realtype)
						self.setLCDWidgets("PictureLCD",myLoadPixmap(realtype, "/"))
				else:
					self.setLCDWidgets("PictureLCD",myLoadPixmap(item.dynPicPath, "/"))
			
		#Icons
		if isinstance(item,CDirItem):
			if self.menuLevel==0:
				self["Icon2"].show()
				self["Icon3"].show()
				if item.ID==self.AutostartFolder:
					self["Icon0"].show()
				else:
					self["Icon1"].show()
			else:
				if item.metadata.get('YT-Trailer'):
					self["Icon3"].show()
				if item.metadata.get('Description'):
					self["IconInfo"].show()
			if item.metadata.get("Favo"):
				self["Icon0"].show()
				if self.menuLevel==1:
					self["Icon2"].show()
			else:
				if(item.metadata.get("CanFavoSerie") or item.metadata.get('CanFavoGenre') or item.metadata.get('CanFavo')) and item.url:
					self["Icon1"].show()
		elif isinstance(item,CStreamItem) and self.menuLevel==1:
			if item.metadata.get('Favo') and not item.metadata.get('UserFavo'):
				self["Icon0"].show()
				if item.metadata.get('Live'):
					self["Icon1"].show()
				self["Icon2"].show()
				self["Icon3"].show()
			if not item.metadata.get('Favo') and item.metadata.get('Live'):
				self["Icon1"].show()
		elif isinstance(item,CStreamItem) and self.menuLevel>1:
			if item.metadata.get('Favo'):
				self["Icon0"].show()
			else:
				if item.url:
					self["Icon1"].show()
			if item.metadata.get('YT-Trailer'):
				self["Icon3"].show()
		
		#EPG
		if isinstance(item,CStreamItem):
			createService4Enigma(item)
			EventID=None
			if item.EnigmaService:
				EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
				if EventID:
					if self.MAX_X>1:
						self["HighlightInfo"].setText("%s-%s    %s: %s" %(EventStart,EventEnd,EventName,EventDesc))
					else:
						EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService,1)
						self["HighlightInfo"].setText("%s: %s-%s    %s: %s" %(_("next"),EventStart,EventEnd,EventName,EventDesc))
					self["IconInfo"].show()
			if not EventID and self.MAX_X>1:
				text=""
				if "Provider" in item.metadata:
					text+="%s/%s: %s     " %(_("Server"),_("Provider"),item.metadata['Provider'])
				if "Description" in item.metadata:
					text+=item.metadata['Description']
				self["HighlightInfo"].setText(text)
				self["IconInfo"].show()
				
		#Beschreibung
		if isinstance(item,CDirItem) or isinstance(item,CFileItem):
			text=""
			if hasattr(item,"items") and len(item.items) and self.MAX_X>1:
				text+="%d %s     " %(len(item.items),_("Entrie(s)"))
			if "Provider" in item.metadata:
				text+="%s/%s: %s     " %(_("Server"),_("Provider"),item.metadata['Provider'])
			if "Description" in item.metadata:
				text+=item.metadata['Description']
			self["HighlightInfo"].setText(text)

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=None):
		#Log.e("%s %s %s %s %s" %(widget_title,widget_info,widget_text_list,widget_desc_list,widget_symbol))
		#Symbol
		if widget_symbol:
			pic=None
			if isinstance(item,CDirItem) and self.menuLevel==0 and item.ID==self.AutostartFolder:
				pic=self.__bookmarkPic
			elif isinstance(item,CDirItem) and item.metadata.get("Symbol"):
				pic=myLoadPixmap(item.metadata["Symbol"],GCOMM_IMAGES)
			elif isinstance(item,CStreamItem) and item.metadata.get("Symbol"):
				pic=myLoadPixmap(item.metadata["Symbol"],GCOMM_IMAGES)
			elif isinstance(item,CStreamItem) and item.metadata.get("Live"):
				pic=self.__livePic
			if pic:
				self[widget_symbol].setPixmap(pic)
				self[widget_symbol].show()
			else:
				self[widget_symbol].hide()
		#Bild
		if widget_pic:
			pic=None
			if isinstance(item,CBackItem) or isinstance(item,CNextItem):
				pic=myLoadPixmap(item.staticPic, GCOMM_IMAGES)
			elif isinstance(item,CStreamItem) or isinstance(item,CDirItem) or isinstance(item,CFileItem):
				if item.dynPicPath and pathExists(item.dynPicPath):
					if not item.PicLoaded:
						self.picLoads.startDecode(item.dynPicPath)
				else:
					if not item.PicLoaded:
						if item.dynPicUrl and item.dynPicPath and not item.metadata.get('nopicload'):
							item.PicLoaded=1
							item.widget_name=widget_pic
							self.DownloadCounter[0]+=1
							gpDownloader().start(item.dynPicUrl,self.ListPicDownloaded,item,item.dynPicPath)
				if not self.createPicPages(item,widget_pic):
					if not item.staticPic:
						pic=self.MainLogo
					else:
						if item.staticPic and item.staticPicFolder:
							pic=myLoadPixmap(item.staticPic, item.staticPicFolder)
						elif pathExists(GCOMM_IMAGES+item.staticPic):
							pic=myLoadPixmap(item.staticPic, GCOMM_IMAGES)
						else:
							pic=myLoadPixmap(item.staticPic, GNETCAST_IMAGES)
			if pic:
				self[widget_pic].setPixmap(pic)
				self[widget_pic].show()
				
		#Titel
		if widget_title:
			self[widget_title].setText(item.name)
			self[widget_title].show()
		if widget_text_list:
			self[widget_text_list].setText(item.name)
			self[widget_text_list].show()
		#Beschreibung
		if widget_desc_list:
			text=""
			if isinstance(item,CStreamItem):
				createService4Enigma(item)#Plugins.GP5.geminicomm.GeminiBouquetClass
				if item.EnigmaService:
					EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
					if EventID:
						text="%s-%s    %s: %s" %(EventStart,EventEnd,EventName,EventDesc)
					elif self.MAX_X==1 and item.metadata.get('Description'):
						text=item.metadata.get('Description')
			elif isinstance(item,CDirItem):
				if hasattr(item,"items") and len(item.items) and self.MAX_X==1:
					text="%d %s" %(len(item.items),_("Entrie(s)"))
			elif isinstance(item,CFileItem):
				text=item.metadata.get('Description')
			if text:
				self[widget_desc_list].setText(text)
				self[widget_desc_list].show()
			else:
				self[widget_desc_list].hide()

#-------------------------------Info------------------------------
	
	def KeyInfo(self):#EPG-Info
		item=self.getCurrentEntry()
		if isinstance(item,CStreamItem):
			createService4Enigma(item)#Plugins.GP5.geminicomm.GeminiBouquetClass
			if item.EnigmaService:
				EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
				if EventID:
					self.session.open(EPGSelection, eServiceReference(item.EnigmaService))
					return
			self.session.openWithCallback(self.__MediaInfoExit, GeminiInfoScreen, item, self.itemlist, canPlay=True)
		elif isinstance(item,CDirItem) and item.metadata.get('Description'):
			self.session.openWithCallback(self.__MediaInfoExit, GeminiInfoScreen, item, self.itemlist, canPlay=True)
			
	def __MediaInfoExit(self,val=None):
		if val and isinstance(val, CStreamItem):
			self.SetBackPositionPath(val)
			if hasattr(val,"playnow") and val.playnow:
				val.playnow=False
				self.KeyOk()

#-------------------------------Red------------------------------

	def KeyRed(self):#zu Favo
		menu=[]
		item=self.getCurrentEntry()

		if item and self.menuLevel==0 and item.ID==self.AutostartFolder:
			menu.append((_("Switch off autostart"), "startfolderoff", item))
		if item and (isinstance(item, CStreamItem) or isinstance(item, CDirItem)) and item.metadata.get('Favo'):
			text = _("Are you sure?\n") + _("Delete this favorit entry?")
			self.session.openWithCallback(boundFunction(self.__DeleteFavoItem, item), GPMessagebox, text, timeout=7, default=True)
			
		if len(menu):
			skinname=self.getMenueButtonSkin() %"red"
			self.session.openWithCallback(self.__RedMenuCallback, GeminiCBox, list=menu, BorderColor="red", SelectionPicture="cursor_red.svg", extraExit="green", iconPic=myLoadPixmap("star.svg", GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))
			
	def __RedMenuCallback(self, what=None):
		if what is None:
			return
		item=what[2]
		#Autostart
		if what[1]=="startfolderoff":
			self.AutostartFolder=""
			self.newConfig=True
			self.UpdateCurrEntry()

	def __DeleteFavoItem(self, item=None, isok=None):
		if isok and item:
			try:
				NETCASTFAVORITELIST.remove(item)
				lastHistory=self.ListHistory[-1]
				
				self.loadItemsData(lastHistory[0],(self.NaviIndex[0]-1, self.NaviIndex[1],self.NaviIndex[2]))
				self.newFavo=True
			except Exception as e:
				Log.e(e)

#-------------------------------Green------------------------------

	def KeyGreen(self):#zu Favo
		menu=[]
		item=self.getCurrentEntry()
		if item and self.menuLevel==0 and item.ID!=self.AutostartFolder:
			menu.append((_("Switch on autostart"), "startfolderon", item))
		if item and isinstance(item,CDirItem) and not item.metadata.get("Favo"):
			if item.metadata.get("CanFavoSerie")  and item.url:
				menu.append((_("Add to %s-favorites") %_("Series"),"add2favo",item))
			if item.metadata.get("CanFavoGenre") and item.url:
				menu.append((_("Add to %s-favorites") %_("Genres"),"add2favo",item))
			if item.metadata.get("CanFavo") and item.url:
				menu.append((_("Add to favorites"),"add2favo",item))
		if item and isinstance(item,CStreamItem):
			if item.mediatype.startswith("videobroadcast") and not item.metadata.get("Favo") and item.url:
				menu.append((_("Add to %s-favorites") %_("Video"),"add2favo",item))
			elif item.mediatype.startswith("musicbroadcast") and not item.metadata.get("Favo") and item.url:
				menu.append((_("Add to %s-favorites") %_("Music"),"add2favo",item))

			createService4Enigma(item)
			if item.metadata.get("Favo") and item.metadata.get("Live") and self.menuLevel==1:
				menu.append((_("Set EPG reference"), "setepgref", item))
				if item.EnigmaService and item.mediatype.startswith("videobroadcast"):
					try:
						reftyp = GetServicetype(CreateNeutralRef(item.EnigmaService)[0])
						if not reftyp:
							reftyp = int(item.EnigmaService.split(":", 1)[0])
					except:
						reftyp = 1
					ServiceTypMenue(menu, reftyp, item, _("Set Servicetype"))
			if item.metadata.get("Live"):
				self.createBouquetMenu(item,menu)#Plugins.GP5.geminicomm.GeminiBouquetClass
		if len(menu):
			skinname=self.getMenueButtonSkin() %"green"
			self.session.openWithCallback(self.BouquetMenuCallback, GeminiCBox, list=menu, BorderColor="green", SelectionPicture="cursor_green.svg", extraExit="green", iconPic=myLoadPixmap("star.svg", GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))
			
	def GreenMenuCallback(self, what=None):
		item=what[2]
		if not item:
			return
		if what[1]=="startfolderon":
			self.AutostartFolder=item.ID
			self.newConfig=True
			self.WidgetList.clear()
			self.fillWidgetList()
		#Favo add/remove
		elif what[1]=="add2favo":
			Log.i("add to Favo '%s'" %item.name)
			item.metadata['Favo']=True
			NETCASTFAVORITELIST.append(item)
			self.newFavo=True
			self.UpdateCurrEntry()
		elif what[1]=="setepgref":
			from .netcastsetepg import ChangeEPGAssign
			self.session.openWithCallback(boundFunction(self.__backChangeEPGAssign, item),ChangeEPGAssign, None, None, item)
		elif what[1]=="newservicetyp":
			item=what[2]
			reftyp=what[3]
			SetServicetype(CreateNeutralRef(item.EnigmaService)[0],reftyp)

	def __backChangeEPGAssign(self,item,ref):
		if ref:
			item.EnigmaService="%s:%s" %(ref,urllib.parse.quote(item.url))
			self.newFavo=True
			self.WidgetList.clear()
			self.fillWidgetList()
			
#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		item=self.getCurrentEntry()
		if self.menuLevel==0:
			menu.append(("%s %s" %(_("Dreamnetcast"),_("Setup")), "netcastsetup"))
			menu.append(("EPG-Loader %s" %(_("Functions")), "epgloadersetup"))
			menu.append(("Streamripper %s (%s)" %(_("Setup"),_("Music")), "rippersetup"))
			menu.append(("Streamrecord %s (%s)" %(_("Setup"),_("Video")), "recordsetup"))
			if isinstance(item,CDirItem):#API-Setup
				if item.ID and len(item.ID)>14:
					api=item.ID.split("_")[1]
					func=self.__serverFunctionList.get(api)
					if func and hasattr(func,"KeyBlue"):
						func.KeyBlue(menu=menu,func=func)
			menu.append((" ", "----"))
			menu.append((_("Delete picon and assignments"), "cleanhelpfiles"))
			
		else:
			if (isinstance(item,CDirItem) or isinstance(item,CStreamItem)) and item.metadata.get('YT-Trailer'):
				menu.append((_("Start Youtube trailer"), "startYTTrailer", item))
			if isinstance(item,CStreamItem) and self.menuLevel>0 and item.metadata.get('Favo'):
				menu.append((_("Rename"), "changename", item))
				menu.append((_("change logo"), "changeicon",item))

	def ExtMenuCallback(self, what=None):
		if what[1]=="cleanhelpfiles":
			menu=[]
			menu.append((_("Netcast-Picons"),RemoveCacheFiles))
			menu.append(("%s %s " %(_("Servicetype"), _("assignments")), ClearServicetype))
			menu.append(("DVB%s - TVGid %s" %(_("Channels"), _("assignments")),ClearDVB2TVGid))
			skinname=self.getMenueButtonSkin() %"green"
			self.session.openWithCallback(self.__cleanBackMenu, GeminiCBox, list=menu, text="%s..." %_("Remove"), custom_animation=searchAnimation("gcomm_setup_screen"))
			
		elif what[1]=="rippersetup":
			from .ripper import GSripper
			self.session.open(GSripper)
		elif what[1]=="recordsetup":
			from .NetcastRec import RecordStreamSetup
			self.session.open(RecordStreamSetup)
		elif what[1]=="epgloadersetup":
			from .netcastinfoepg import EPGupdateSetup
			self.session.open(EPGupdateSetup)
		elif what[1]=="netcastsetup":
			clist=[]
			clist.append(getConfigListEntry(_("Delete cache when closing"), gpconfset.gemininetcast.remove_tmpdir))
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gemininetcast.long_exit))
			clist.append(getConfigListEntry(_("Exit immediately with the 'Exit' button"), gpconfset.gemininetcast.short_exit))
			clist.append(getConfigListEntry(_("Show expanded display-images"), gpconfset.gemininetcast.display_pics))
			clist.append(getConfigListEntry(_("Sort playlists"), gpconfset.gemininetcast.sort_playlist))
			clist.append(getConfigListEntry(_("Limit for toplist"), gpconfset.gemininetcast.limit))
			clist.append(getConfigListEntry("*** %s (SHOUTcast, TuneIn) ***" %_("only by")))
			clist.append(getConfigListEntry(_("Sort by"), gpconfset.gemininetcast.sortNetcast))
			clist.append(getConfigListEntry(_("Minimum Bitrate"), gpconfset.gemininetcast.bitrate))
			clist.append(getConfigListEntry(_("Only MPEG-Streams"), gpconfset.gemininetcast.onlympeg))
			clist.append(getConfigListEntry("*** Upnp ***"))
			clist.append(getConfigListEntry(_("Render HLS-Stream (default off)"), gpconfset.gemininetcast.hls_render))
			clist.append(getConfigListEntry(_("Enable/Disable") + _(" (Restart Enigma required)"), gpconfset.gemininetcast.upnp_playlist))
			
			self.session.openWithCallback(self.__readSettings,GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="startYTTrailer":
			item=what[2]
			contentparser.ParseContent("https://youtu.be/"+item.metadata.get("YT-Trailer"))
		elif what[1]=="changename":
			item=what[2]
			self.session.openWithCallback(boundFunction(self.__NewRename, item), gUniSetup, title=what[0], entry0=(_("Name"), cutExtension(item.name)))
		elif what[1]=="externsetup":
			clist=[]
			what[2].KeyBlue(setuplist=clist)
			self.session.openWithCallback(what[2].KeyBlue,GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="changeicon":
			item=what[2]
			self.session.openWithCallback(boundFunction(self.__callbackLogoChange, item), SmallFileBrowser, gpconfset.gemininetcast.last_icon_path.getValue(), showFiles=True, matchingPattern="^.*\.(png|svg|jpg)", custom_animation=searchAnimation("gcomm_file_browser"))

	def __callbackLogoChange(self, item=None, picture=None):
		if picture and item:
			self.newFavo=True
			gpconfset.gemininetcast.last_icon_path.setValue(picture)
			item.dynPicPath=picture
			self.WidgetList.clear()
			self.fillWidgetList()

	def __NewRename(self, item=None, newname=None):#Umbenennen
		if newname and item:
			self.newFavo=True
			item.name=newname
			self.WidgetList.clear()
			self.fillWidgetList()
	
	def __cleanBackMenu(self, what):
		if what:
			what[1]()

#------------------------------------yellow-----------------------

	def ExternSort(self,menu,icon):
		if self.menuLevel>0:
			del menu[:]
		
		item=self.getCurrentEntry()
		if isinstance(item,CDirItem) and self.menuLevel==0:
			menu.append((" ", "----"))
			menu.append((_("Move entries"), "moveentries", item))
		elif (isinstance(item,CStreamItem) or isinstance(item,CDirItem)) and item.metadata.get("Favo"):
			menu.append((_("Move entries"), "moveentries", item))

	def ExtSortCallback(self, what=None):
		if what[1].startswith("gcommanderlist_"):
			gpconfset.gemininetcast.skin_name.setValue(what[1])
			self.KeyExitUp(True)
		elif what[1]=="moveentries":
			item=what[2]
			index=self.NaviIndex[0]
			if self.menuLevel>0:
				index=self.NaviIndex[0]-1#eins weniger wegen BackItem
			self.session.openWithCallback(boundFunction(self.__callbackMove,item), GeminiMoveScreen, self.itemlist, index, pluginfolder=GNETCAST_IMAGES, custom_animation=searchAnimation("gcomm_move_screen"))
			
	def __callbackMove(self,item=None,newlist=None):#Verschieben
		if newlist:
			#Mainlist
			if self.menuLevel==0:
				count=0
				self.Mainlist=newlist
				for x in self.Mainlist:
					x.sortPara=count
					count+=1
				self.Mainlist.sort()
				
				self.itemlist=newlist
				self.WidgetList.clear()
				self.fillWidgetList()
				self.newConfig=True
			#Favos
			elif self.menuLevel==1 and (isinstance(item,CStreamItem) or isinstance(item,CDirItem)) and item.metadata.get("Favo"):
				count=0
				for x in newlist:
					x.sortPara=count
					if x.metadata.get('UserFavo'):
						x.sortPara=1000
					count+=1
				newlist.sort()
				self.itemlist=newlist
				if item.mediatype.startswith("videobroadcast"):
					self.FavolistVideo=newlist[:]
				else:
					self.FavolistMusic=newlist[:]
				self.itemlist.insert(0,CBackItem())
				self.WidgetList.clear()
				self.fillWidgetList()
				self.newFavo=True

#------------------------------------Ok-----------------------

	def KeyOk(self):
		item=self.getCurrentEntry()
		if item:
			#Next
			if isinstance(item,CNextItem) and len(self.ListHistory):
				lastItem=self.ListHistory[-1][0]#letzte Item holen
				self.loadItemsData(item)
			#Dir
			elif isinstance(item,CDirItem):
				cacheData=self.ListCache.get(item.ID)
				if cacheData:
					self.ListHistory.append((item, self.itemlist[:]))
					self.itemlist=cacheData
					self.NaviIndex=[0,0,0,-1]
					self.WidgetList.clear()
					self.fillWidgetList()
					Log.i("cache used")
				elif hasattr(item,"items") and len(item.items):
					self.ListHistory.append((item, self.itemlist[:]))
					self.itemlist=[]
					self.itemlist.append(CBackItem())

					if len(item.items):
						self.itemlist.extend(item.items)
					
					self.NaviIndex=[0,0,0,-1]
					self.WidgetList.clear()
					self.fillWidgetList()
					self.menuLevel+=1
				else:
					self.loadItemsData(item)
				self["Icon2"].setPixmap(self.__sortPic)
			#Back
			elif isinstance(item,CBackItem):
				self.itemlist=[]
				lastHistory=self.ListHistory.pop()
				if len(self.ListHistory)==0:#Zurück zur Mainliste
					self["Icon2"].setPixmap(myLoadPixmap("skin_tile_yellow.svg" if (self.MAX_X==1) else "skin_list_yellow.svg", GCOMM_IMAGES))
					self.GeminiLogo=self.MainLogo
					self[self.WidgetName].setPixmap(self.MainLogo)
					self.menuLevel=0
					self.itemlist=self.Mainlist[:]
				else:
					self.itemlist=lastHistory[1]
				if len(self.itemlist):
					self.menuLevel+=-1
					if self.menuLevel<0:
						self.menuLevel=0
					self.WidgetList.clear()
					self.fillWidgetList(setnew_fillScreen=False)
					if hasattr(lastHistory[0],"mediatype") and lastHistory[0].mediatype.startswith("playlist"):
						self.SetBackPositionPath(lastHistory[0].fullname)
					else:
						self.SetBackPositionPath(lastHistory[0].name)
			#Stream
			elif isinstance(item,CStreamItem):
				if item.mediatype.startswith("music"):
					from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
					GEMINIPLAYERRUNNING["SoundPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, item, self.itemlist, serverFunctionList=self.__serverFunctionList)
				elif item.mediatype.startswith("videobroadcast") or item.mediatype.startswith("movie"):
					for x in self.itemlist:#Wegen EPG
						createService4Enigma(x)
					#Log.e(item.EnigmaService)
					#print "ID",item.ID
					#print item.metadata
					#print "URL",item.url
					from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
					GEMINIPLAYERRUNNING["MoviePlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiMoviePlayer, item, self.itemlist, serverFunctionList=self.__serverFunctionList)
			#Playlisten als Datei
			elif isinstance(item,CFileItem):#Nur Videos
				from Plugins.GP5.geminicomm.gcommplaylist import PlayListParser
				streamlist, GroupTitleFound = PlayListParser(CreateFileToBytes(item.fullname),item)
				self.checkSubGroups(streamlist, GroupTitleFound, item)
#-------------------------------------------------------------------

	def checkSubGroups(self, streamlist, GroupTitleFound, item):
		if len(streamlist):
			if GroupTitleFound:#Nicht sofort starten erst Menü erstellen
				self.createNewList(createPlaylistMenu(item, streamlist, gpconfset.gemininetcast.sort_playlist.getValue()),item)
			else:
				if gpconfset.gemininetcast.sort_playlist.getValue():
					streamlist.sort(key=lambda n: (n.name.lower()))
				self.createNewList(streamlist,item)
		else:
			self.session.open(GPMessagebox, _("No streams found"), timeout=5, iserror=True)

	def __SearchCallback(self, item, results=None):
		if results:
			self.menuLevel+=1
			index=results[0]+1
			tlist=results[1]
		
			self.ListHistory.append((item, self.itemlist[:]))
			self.itemlist=[]
			self.itemlist.append(CBackItem())
			self.itemlist.extend(tlist)
			self.NaviIndex=[index,0,0,-1]
			self.WidgetList.clear()
			self.fillWidgetList()

	def loadItemsData(self,item,pos=None):#Daten ONline holen oder aus Dateien wie Favo, History
		if GNETCASTDEBUG:
			Log.e("ID = %s" %item.ID)
		if not item or not item.ID:
			return
		#Suche
		if item.ID.find("_search")>0:
			try:
				importclass=item.ID.split("_")[1]
				func=myImportModule("Plugins.GP5.lib.%s_search:CSearch" %importclass)
				if func:
					self.session.openWithCallback(boundFunction(self.__SearchCallback,item), func, gpconfset.gemininetcast.search_netcast, item, self.GeminiLogo, self.itemlist, custom_animation=searchAnimation("search_menu")) 
			except Exception as e:
				Log.e(e)
		#Favo offline
		elif item.ID=="favouriteslist_music":
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.mediatype=="musicbroadcast":
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		elif item.ID==("favouriteslist_live"):
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.mediatype=="videobroadcast" and x.metadata.get("Live"):
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		elif item.ID==("favouriteslist_video"):
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.mediatype=="videobroadcast" and not x.metadata.get("Live"):
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		elif item.ID=="favouriteslist_channels":
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.metadata.get("ChannelID"):
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		elif item.ID=="favouriteslist_series":
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.metadata.get("CanFavoSerie"):
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		elif item.ID=="favouriteslist_genre":
			tlist=[]
			for x in NETCASTFAVORITELIST:
				if x.metadata.get("CanFavoGenre"):
					tlist.append(x)
			self.createNewList(tlist,item,pos)
			return
		#Playlisten
		elif item.ID=="favouriteslist_playlists":
			pitems=readPlaylistFolder()
			for x in NETCASTFAVORITELIST:
				if x.metadata.get("PlaylistID"):
					pitems.append(x)
			self.createNewList(pitems,item,pos)
		#Server
		elif item.ID.startswith("netcastserver_"):
			#Server ist api
			if item.mediatype=="api":#Nur die Hauptliste laden
				try:
					api=item.ID.split("_")[1]
					myclass=self.__serverFunctionList.get(api)
					if myclass:
						tlist=myclass.getMainlist(item)
						if tlist:
							self.createNewList(tlist,item)
							return
				except Exception as e:
					Log.e(e)
			#Funktion starten
			elif item.mediatype=="func":#Funktionen ausführen
				IDsplit =item.ID.split("_")
				myclass=self.__serverFunctionList.get(IDsplit[1])
				if myclass:
					myclass.FirstAction(item)
			#Server ist playlist
			elif item.mediatype.startswith("playlist"):
				#nicht älter wie 12h neue Playliste holen
				if pathExists(item.fullname) and time.time()-getFileTime(item.fullname) < item.metadata.get("UpdateTime"):
					self["HighlightInfo"].setText("%s %s" %(_("Please wait..."),_("read Playlist")))
					kwargs={'item': item, "type": "parse"}
					gcommthread.add(ThreadItem(kwargs,self.CheckBGAction,simplePlaylistParse))
				else:#online neue Daten holen
					kwargs={'url': item.url,'item': item, 'file':item.fullname, "type": "download"}
					gcommthread.add(ThreadItem(kwargs,None,simpleUrllibDownload))
					self["HighlightInfo"].setText("%s %s" %(_("Please wait..."),_("read Playlist")))
					kwargs={'item': item, "type": "parse"}
					gcommthread.add(ThreadItem(kwargs,self.CheckBGAction,simplePlaylistParse))
			
		self.setSpinnerLogo()

	def InternBGAction(self,rawdata):#Nach Download Daten parsen
		kwargs=rawdata[0]
		data=rawdata[1]
		error=None
		tlist=[]
		item=kwargs.get("item")

		if GNETCASTDEBUG:
			Log.e(item.ID)

		if isinstance(data,tuple) and data[0]=="error":
			error=data[1]

		if not error and item.ID.find("nextitemlist")>0:
			tlist=data
			if isinstance(tlist,str):
				error=tlist
			else:
				lastItem=self.ListHistory[-1][0]#letzte Item holen
				nextitem=self.itemlist.pop()
				self.itemlist.extend(tlist)
				self.fillWidgetList()
				return
		#Server
		elif not error and item.ID.startswith("netcastserver_"):
			if kwargs.get("type")=="func" or kwargs.get("type")=="fillitems":
				IDsplit=item.ID.split("_")
				myclass=self.__serverFunctionList.get(IDsplit[1])
				if myclass:
					ret = myclass.SecoundAction(kwargs,data)
					if not ret:
						return
					tlist=ret
					if isinstance(tlist,str):
						error=tlist
					else:
						if kwargs.get("type")=="fillitems" and  hasattr(item,"items"):
							item.items=tlist[:]
			elif kwargs.get("type")=="parse":#Playlisten parsen
				streamlist, GroupTitleFound = data
				self.checkSubGroups(streamlist, GroupTitleFound, item)
				return
			elif kwargs.get("type")=="Picdownload" or kwargs.get("type")=="EPGdownload":
				self.fillScreen()
				return
			elif kwargs.get("type")=="SingleItem":
				self.UpdateCurrEntry()
				return

		if error:
			self.session.open(GPMessagebox, error, timeout=5, iserror=True)
		else:
			if len(tlist)==0:
				self.session.open(GPMessagebox, _("%s not found") %_("Entrie(s)"), timeout=5, iserror=True)
			else:
				self.createNewList(tlist,item)

	def createNewList(self,tlist,item,pos=None):
		if tlist and len(tlist):
			#wenn dann hier sortieren
			self.NaviIndex=[0,0,0,-1]
			if pos:
				self.NaviIndex=[pos[0],pos[1],pos[2],-1]
			else:
				self.ListHistory.append((item, self.itemlist[:]))
			self.menuLevel+=1
			self.itemlist=[]
			self.itemlist.append(CBackItem())
			self.itemlist.extend(tlist)
			
			self.WidgetList.clear()
			self.fillWidgetList()
			if hasattr(item,"useCache") and item.useCache:
				self.ListCache[item.ID]=self.itemlist[:]
		else:
			if pos:#Nach dem Löschen keine Einträge, Back auslösen
				self.NaviIndex=[pos[0],pos[1],pos[2],-1]
				if isinstance(self.getCurrentEntry(),CBackItem):
					self.KeyOk()
			else:
				self.session.open(GPMessagebox, _("%s not found") %_("Entrie(s)"), timeout=5, iserror=True)
