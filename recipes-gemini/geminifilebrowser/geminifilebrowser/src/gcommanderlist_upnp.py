# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, GeminiSpinner, QRscreenLister
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen
from Plugins.GP5.geminicomm.GeminiBouquetClass import GPBouquet, createService4Enigma
from .gcommanderhelp import CommanderHelpClass

from Screens.EpgSelection import EPGSelection
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry
from enigma import eServiceReference

from HTMLParser import HTMLParser

#-------------------------------------------------

def unescapeStr(val):
	if val:
		return HTMLParser().unescape(val).encode("utf-8")
	return None
	
def getBitrate(data):
	if data>1024:
		return "%d kBit/s" % (data/1024)
	return "%d Bit/s" % data
	

class GcommanderListUpnp(GPTileListScreen,GeminiSpinner,CommanderHelpClass,GPBouquet):
	def __init__(self, session):
		self.itemlist=[]
		self.skinname=gpconfset.gcommander.upnp_skinname.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		self.MainLogo=myLoadPixmap("gpicon_upnpbrowser.svg", GBROWSER_IMAGES)
		GeminiSpinner.__init__(self,self,self.MainLogo)
		GPBouquet.__init__(self, session)
		
		self.running=False
		upnpbrowser.onListReady.append(self.__NewList)
		upnpbrowser.DeviceFound.append(self.ServerListChanged)
		upnpbrowser.onBrowseError.append(self.__BrowseError)
		
	def getRunning(self):
		return self.running

	def firstStart(self):
		self.__readSettings(True)
		self.setLCDWidgets("LabelLCDTitle",_("UPnP/DLNA"))
		#self["LogoSpinner"].setPixmap(myLoadPixmap("gpicon_upnpbrowser.svg", GBROWSER_IMAGES))
		self.marketIcon=myLoadPixmap("star.svg", GBROWSER_IMAGES)
		self["Icon1"].hide()
		self.getServerEntry()
		self.afterMakeScreen()
		Log.i("ItemListLen=%d" %len(self.itemlist))
		self.WidgetList.clear()
		self.fillWidgetList()
		self["Icon0"].hide()
		self["Icon1"].instance.setPixmap(myLoadPixmap("add_green.svg", GCOMM_IMAGES))
		self.setSpinnerLogo()
		
		
	def InternExit(self,restart=False,force=False):
		if self.UseShortExit==False and self.menuLevel!="main" and restart==False and len(self.WidgetList):
			item=self.WidgetList.get(0)
			if item:
				if isinstance(item["item"],CBackItem):
					self.NaviIndex[0]=0
					self.KeyOk()
					return
		del self.picLoads
		del self.picLoads_conn
		upnpbrowser.History=[]
		upnpbrowser.onBrowseError.remove(self.__BrowseError)
		upnpbrowser.DeviceFound.remove(self.ServerListChanged)
		upnpbrowser.onListReady.remove(self.__NewList)

		self.close(restart,self.session)
		cleanModul("Plugins.GP5.geminicomm.GPTileListScreen",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)
		
	def getServerEntry(self):
		self.itemlist=[]
		if len(upnpbrowser.getServerList()):
			self["Icon3"].show()
		self["Icon0"].show()

		for x in upnpbrowser.getServerList():
			item=CDirItem(None,unescapeStr(x.get_friendly_name()))
			item.staticPic="server.svg"
			item.upnpItem=x
			item.ID="-1"
			if item.upnpItem.icons and len(item.upnpItem.icons):#Url vom größten Bild raussuchen
				currmaxwidth=0
				for icon in item.upnpItem.icons:
					width = icon.get('width')
					url = icon.get('url')
					if width and url:
						if int(width)>currmaxwidth:
							currmaxwidth=int(width)
							item.dynPicUrl=str(url)
				if item.dynPicUrl:
					item.dynPicPath=self.CacheDir + "/upnp_" + CreateMD5(md5str=item.dynPicUrl) + getUrlExtension(item.dynPicUrl)
			host = item.upnpItem.get_host()
			if host:
				item.metadata['Hostname']=unescapeStr(host)
			desc=item.upnpItem.model_description
			if desc:
				item.metadata['Description']=unescapeStr(desc)
			self.itemlist.append(item)
		
	def __BrowseError(self,err):
		self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)

	def ServerListChanged(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CDirItem) and isinstance(item.upnpItem,RootDevice):
			self.getServerEntry()
			self.WidgetList.clear()
			self.NaviIndex=[0,0,0,-1]
			self.fillWidgetList()

	def __NewList(self,upnplist,item):
		self["Icon3"].hide()
		self["Icon0"].hide()
		self.itemlist=[]

		bitem=CBackItem()
		bitem.name=_("Parent Directory")
		bitem.staticPic="goup.svg"
		bitem.parentID=item.name
		self.itemlist.append(bitem)

		if upnplist:	
			for x in upnplist:
				tname=_(unescapeStr(x.title)) or _("unknown")
				tname=tname.replace("\n","")#\n im Titel entfernen
				
				if isinstance(x,DIDLLite.StorageFolder) or isinstance(x,DIDLLite.Container):
					ditem=CDirItem(None,tname)
					ditem.upnpItem=x
					ditem.staticPic="folder.svg"
					ditem.size=x.childCount or 0
					ditem.ID=x.id
					ditem.parentID=x.parentID
					if x.albumArtURI:
						ditem.dynPicUrl=x.albumArtURI
						ditem.dynPicPath=self.CacheDir + "/upnp_" + CreateMD5(md5str=ditem.dynPicUrl) + getUrlExtension(ditem.dynPicUrl)
					if x.description:
						ditem.metadata['Description'] = unescapeStr(x.description)
					if x.genre:
						ditem.metadata['Genre'] = unescapeStr(x.genre)
					
					self.itemlist.append(ditem)

				if isinstance(x,DIDLLite.Item):
					ditem=CStreamItem()
					ditem.name=tname
					ditem.upnpItem=x
					if x.albumArtURI:
						ditem.dynPicUrl=x.albumArtURI
						ditem.dynPicPath=self.CacheDir + "/upnp_" + CreateMD5(md5str=ditem.dynPicUrl) + getUrlExtension(ditem.dynPicUrl)
					if x.artist:
						ditem.metadata['Artist'] = unescapeStr(x.artist)
					if x.genre:
						ditem.metadata['Genre'] = unescapeStr(x.genre)
					if x.album:
						ditem.metadata['Album'] = unescapeStr(x.album)
					if x.date:
						ditem.metadata['Date'] = unescapeStr(x.date)
					if x.description:
						ditem.metadata['Description'] = unescapeStr(x.description)
						
					resources=x.res
					if resources and len(resources)>=1:
						res=resources[0]#Hauptdatei
						ditem.url=res.data
						if res.size:
							ditem.size=int(res.size)
						if res.resolution:
							ditem.metadata['Resolution'] = str(res.resolution)
						if res.duration:
							try:
								ditem.metadata['Duration'] =  str(res.duration).split(".")[0]
							except:
								pass
						if res.bitrate:
							ditem.metadata['Bitrate'] = getBitrate(int(res.bitrate))
								
						#Bild
						#Log.e("-------")
						for reses in resources:#Thumbnail
							proto = reses.protocolInfo.split(":")
							#Log.e(reses.data)
							if len(proto)>=3:
								if proto[2]=="image/jpeg" or proto[2]=="image/png": 
									protoORG_PN=proto[3].split(";")
									if len(protoORG_PN):
										for protoORG_PNdata in protoORG_PN:
											if protoORG_PNdata=="DLNA.ORG_PN=JPEG_TN" or protoORG_PNdata=="DLNA.ORG_PN=PNG_TN":
												ditem.dynPicUrl=reses.data
												ditem.dynPicPath=self.CacheDir + "/upnp_" + CreateMD5(md5str=ditem.dynPicUrl) + getUrlExtension(ditem.dynPicUrl)

					if isinstance(ditem.upnpItem,DIDLLite.Photo):
						ditem.staticPic="picture.svg"
						ditem.mediatype="picture"
						ditem.fullname=self.CacheDir + "/upnp_" + CreateMD5(md5str=ditem.url) + getUrlExtension(ditem.url)
					elif isinstance(ditem.upnpItem,DIDLLite.AudioItem):
						ditem.metadata['Title']=ditem.name
						ditem.staticPic="music.svg"
						ditem.mediatype="music"
					elif isinstance(ditem.upnpItem,DIDLLite.VideoItem):
						if gpconfset.gcommander.upnp_ts_as_movie.getValue():
							extension=getExtension(ditem.url)
							if extension.lower()==".ts":
								ditem.metadata['ForceMovie'] = True
						ditem.staticPic="movie.svg"
						ditem.mediatype="movie"
						ditem.staticCover="no_cover.svg"
						createService4Enigma(ditem,Servicetyp=eServiceReference.idGST)
					if isinstance(ditem.upnpItem,DIDLLite.VideoBroadcast):
						ditem.mediatype="videobroadcast_upnp"
						ditem.staticCover="no_cover.svg"
						createService4Enigma(ditem)
					self.itemlist.append(ditem)
		
		self.WidgetList.clear()
		self.NaviIndex=[0,0,0,-1]
		if isinstance(item,CBackItem) and len(upnpbrowser.History):
			lastHistory=upnpbrowser.History.pop()
			#Log.e(lastHistory)
			self.fillWidgetList(setnew_fillScreen=False)
			self.SetBackPositionPath(lastHistory[1])
		else:
			self.fillWidgetList()
			
		self.running=False
		self.setSpinnerLogo()

#-------------------------------Info------------------------------

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item:
			if isinstance(item.upnpItem,DIDLLite.VideoBroadcast) and item.EnigmaService:
				EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
				if EventID:
					self.session.open(EPGSelection, eServiceReference(item.EnigmaService))
			else:
				if isinstance(item.upnpItem,DIDLLite.VideoItem) or isinstance(item.upnpItem,DIDLLite.StorageFolder) or isinstance(item.upnpItem,DIDLLite.Container):
					self.session.openWithCallback(self.__infopressed, GeminiInfoScreen, item, self.itemlist,canPlay=True)
			
	
	def __infopressed(self,val):
		self.SetBackPositionPath(val)
		if isinstance(val,CDirItem) and hasattr(val,"playnow") and val.playnow:
			val.playnow=False
			self.KeyOk()
#-------------------------------Yellow------------------------------

	def ExtSortCallback(self, what=None):
		if what[1].startswith("gcommanderlist_"):
			gpconfset.gcommander.upnp_skinname.setValue(what[1])
			self.KeyExitUp(True)

	def KeyCommand(self):
		item=self.getCurrentEntry()
		if item and isinstance(item,CStreamItem) and isinstance(item.upnpItem,DIDLLite.VideoBroadcast):
			self.fillCommandList(item,[],[],"gcommanderlist_icon0",True)

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		item=self.getCurrentEntry()
		if len(upnpbrowser.History)==0:
			if item and isinstance(item,CDirItem) and isinstance(item.upnpItem,RootDevice):
				menu.append((_("Settings"), "settings"))
				menu.append((_("Remove Cachefiles"), "removecache"))
		elif item and isinstance(item,CStreamItem) and isinstance(item.upnpItem,DIDLLite.VideoBroadcast):
			menu.append((_("Show Streaminfos"), "streaminfos",item))
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="settings":
			clist = []
			clist.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.gcommander.upnp_long_exit))
			clist.append(getConfigListEntry(_("Exit immediately with the 'Exit' button"), gpconfset.gcommander.upnp_short_exit))
			clist.append(getConfigListEntry(_("TS-Stream always as a movie"), gpconfset.gcommander.upnp_ts_as_movie))
			clist.append(getConfigListEntry(_("Show only remote Upnp"), gpconfset.gcommander.upnp_only_remote))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, clist, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="removecache":
			err=RemoveCacheFiles("upnp")
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
		elif what[1]=="streaminfos":
			self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, what[2])
				
	def __readSettings(self, what=None):
		if what:
			self.UseLongExit=gpconfset.gcommander.upnp_long_exit.getValue()
			self.UseShortExit=gpconfset.gcommander.upnp_short_exit.getValue()
			
#-------------------------------Green------------------------------

	def KeyGreen(self):
		menu=[]
		item=self.getCurrentEntry()
		if item and isinstance(item,CStreamItem) and isinstance(item.upnpItem,DIDLLite.VideoBroadcast) and item.EnigmaService:
			self.createBouquetMenu(item,menu)#Plugins.GP5.geminicomm.GeminiBouquetClass
			
		if len(menu):
			skinname=self.getMenueButtonSkin() %"green"
			self.session.openWithCallback(self.BouquetMenuCallback, GeminiCBox, list=menu, BorderColor="green", SelectionPicture="cursor_green.svg", extraExit="green", iconPic=myLoadPixmap("star.svg", GCOMM_IMAGES), skinname=skinname, custom_animation=searchAnimation(skinname))

#-------------------------------Red------------------------------

	def KeyRed(self):
		if len(upnpbrowser.History)==0:
			qrlist=[]
			qrlist.append(("iMediaShare (Apple-APP-Store)", "https://apps.apple.com/de/app/imediashare/id710578942"))
			qrlist.append(("iMediaShare (Google-Play-Store)", "https://play.google.com/store/apps/details?id=com.bianor.amspersonal"))
			QRscreenLister(self.session,qrlist,"gcommanderlist_icon0", "DLNA-Server")
		else:
			item=self.getCurrentEntry()
			if item and (isinstance(item,CDirItem) or isinstance(item,CBackItem)):
				self.FavoMenu(CHidefile.UpnpFavo,upnpbrowser.currentDevice.friendly_name)
			
	def ExtFavoCallback(self,what):
		item=what[2]
		if what[1]=="add":
			CHidefile.AddUpnpFavo("{'name':'%s','server':'%s','id':'%s'}" %(item.name, upnpbrowser.currentDevice.friendly_name, item.ID))
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].setPixmap(self.bookmarkIcon)
				self[widget_symbol].show()
		elif what[1]=="favo":
			ser=what[2]
			if upnpbrowser.currentDevice.friendly_name==ser.get('server'):
				ditem=CDirItem(None,ser.get('name'))
				upnpbrowser.browse(ditem, ObjectID=ser.get('id'), device=upnpbrowser.currentDevice)
			else:
				self.session.open(MessageBox, _("Wrong Upnp-Server!"), MessageBox.TYPE_ERROR, timeout=5)
		elif what[1]=="remove":
			CHidefile.RemoveUpnpFavo(item)
			pos=self.getCurrentPosition()
			if pos:
				widget_symbol="List%dSym%d" %(pos[1],pos[0])
				self[widget_symbol].hide()
		elif what[1]=="removeall":
			CHidefile.UpnpFavo=[]
			self.WidgetList.clear()
			self.fillWidgetList()

#-------------------------------Ok------------------------------

	def KeyOk(self):
		item=self.getCurrentEntry()
		#Log.e(item)
		if item and isinstance(item,CDirItem):
			self.menuLevel="sub"
			if isinstance(item.upnpItem,RootDevice):
				upnpbrowser.currentDevice=item.upnpItem
				upnpbrowser.History=[]
				upnpbrowser.History.append((item.ID,item.name))
				upnpbrowser.browse(item, ObjectID="0", device=upnpbrowser.currentDevice)
			elif isinstance(item.upnpItem,DIDLLite.StorageFolder)or isinstance(item.upnpItem,DIDLLite.Container):#Ordner
				upnpbrowser.History.append((item.parentID,item.name))
				upnpbrowser.browse(item, ObjectID=item.ID, device=upnpbrowser.currentDevice)
				self.running=True
				self.setSpinnerLogo()
		elif item and isinstance(item,CBackItem):
			if len(upnpbrowser.History):
				lastHistory=upnpbrowser.History[-1]
				if lastHistory[0]=="-1":
					self.getServerEntry()
					self.WidgetList.clear()
					self.NaviIndex=[0,0,0,-1]
					self.fillWidgetList(setnew_fillScreen=False)
					self.SetBackPositionPath(lastHistory[1])
					upnpbrowser.History=[]
					self.menuLevel="main"
				else:
					upnpbrowser.browse(item, ObjectID=lastHistory[0], device=upnpbrowser.currentDevice)
		elif item and isinstance(item,CStreamItem):
			if isinstance(item.upnpItem,DIDLLite.Photo):
				from Plugins.GP5.geminicomm.GeminiPicPlayer import GeminiPicPlayer
				GEMINIPLAYERRUNNING["PicPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiPicPlayer, item, self.itemlist)
			elif isinstance(item.upnpItem,DIDLLite.VideoItem):
				from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
				GEMINIPLAYERRUNNING["MoviePlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiMoviePlayer, item, self.itemlist)
			elif isinstance(item.upnpItem,DIDLLite.MusicTrack) or isinstance(item.upnpItem,DIDLLite.AudioItem):
				#Log.e(item.url)
				from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
				GEMINIPLAYERRUNNING["SoundPlayer"]=self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, item, self.itemlist)
			else:
				Log.e(type(item.upnpItem))

#------------------------------------

	def setScreenIcons(self,item):
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["Icon3"].hide()
		self["IconInfo"].hide()
		self["HighlightInfo"].hide()
		if isinstance(item,CStreamItem):
			if item.dynPicPath and pathExists(item.dynPicPath):
				self.setLCDWidgets("PictureLCD",myLoadPixmap(item.dynPicPath, "/"))
			if isinstance(item.upnpItem,DIDLLite.VideoItem) and len(item.metadata):#Videos
				if 'Description' in item.metadata:
					self["HighlightInfo"].setText(item.metadata['Description'])
					self["HighlightInfo"].show()
		else:
			if 'Description' in item.metadata:
				self["HighlightInfo"].setText(item.metadata['Description'])
				self["HighlightInfo"].show()
			if item.staticPic and len(item.staticPic):
				self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
			else:
				self.setLCDWidgets("PictureLCD",myLoadPixmap("unknown.svg", GBROWSER_IMAGES))
		
		#Icons
		if len(upnpbrowser.History)==0:
			self["Icon0"].setPixmap(myLoadPixmap("qrcode_red.svg", GCOMM_IMAGES))
			self["Icon0"].show()
			self["Icon3"].show()
		else:
			if item and (isinstance(item,CDirItem) or isinstance(item,CBackItem)):
				self["Icon0"].setPixmap(myLoadPixmap("favo_red.svg", GCOMM_IMAGES))
				self["Icon0"].show()
		#EPG
		if isinstance(item,CStreamItem):
			if isinstance(item.upnpItem,DIDLLite.VideoBroadcast) and item.EnigmaService:
				self["Icon1"].show()
				self["Icon3"].show()
				if self.MAX_X>1:
					EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
					if EventID:
						self["HighlightInfo"].setText("%s-%s    %s: %s" %(EventStart,EventEnd,EventName,EventDesc))
						self["HighlightInfo"].show()
						self["IconInfo"].show()
				else:
					EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService,1)
					if EventID:
						self["HighlightInfo"].setText("%s %s-%s    %s: %s" %(_("next"),EventStart,EventEnd,EventName,EventDesc))
						self["HighlightInfo"].show()
						self["IconInfo"].show()
			else:
				self["IconInfo"].show()
		elif isinstance(item,CDirItem) and (isinstance(item.upnpItem,DIDLLite.VideoBroadcast) or isinstance(item.upnpItem,DIDLLite.StorageFolder) or isinstance(item.upnpItem,DIDLLite.Container)):
				self["IconInfo"].show()

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=True):
		if widget_title:
			self[widget_title].setText(item.name)
			self.setLCDWidgets("LabelLCDTitle",item.name)
		if widget_text_list:
			self[widget_text_list].setText(item.name)
			self[widget_text_list].show()
			
		if isinstance(item,CBackItem):
			if widget_info:
				text=""
				for x in upnpbrowser.History:
					text+="%s/" %(x[1])
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_pic:
				self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
				self[widget_pic].show()
		elif isinstance(item,CDirItem):
			if isinstance(item.upnpItem,RootDevice):#Server
				if widget_title and self.MAX_X>1 and 'Hostname' in item.metadata:
					name="%s/IP: %s" %(_("Hostname"),item.metadata['Hostname'])
					if not item.upnpItem.is_remote():
						name += " (%s)" %_("local")
					self[widget_title].setText(name)
					self[widget_title].show()
					self.setLCDWidgets("LabelLCDInfo",item.metadata['Hostname'])
				if widget_desc_list and self.MAX_X==1 and 'Hostname' in item.metadata:
					name="%s/IP: %s" %(_("Hostname"),item.metadata['Hostname'])
					if not item.upnpItem.is_remote():
						name += " (%s)" %_("local")
					self[widget_desc_list].setText(name)
					self[widget_desc_list].show()
				if widget_info and 'Description' in item.metadata:
					self[widget_info].setText("%s: %s" %(_("Description"),item.metadata['Description']))
					self[widget_info].show()
			if isinstance(item.upnpItem,DIDLLite.StorageFolder) or isinstance(item.upnpItem,DIDLLite.Container):
				if widget_desc_list and self.MAX_X==1 and item.size>0:
					self[widget_desc_list].setText("%d %s" %(item.size, _("entry(s) found")))
					self[widget_desc_list].show()
				if widget_info and self.MAX_X>1 and item.size>0:
					self[widget_info].setText("%d %s" %(item.size, _("entry(s) found")))
					self[widget_info].show()
				if widget_symbol:#Ist Dir ein Favo
					for favo in CHidefile.UpnpFavo:
						favoval=ast.literal_eval(favo)
						if item.ID==favoval.get('id') and upnpbrowser.currentDevice and upnpbrowser.currentDevice.friendly_name==favoval.get('server'):
							self[widget_symbol].setPixmap(self.bookmarkIcon)
							self[widget_symbol].show()
							break
			
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if item.dynPicPath and pathExists(item.dynPicPath):
					pass
				else:
					if item.PicLoaded==False:
						if item.dynPicUrl and item.dynPicPath:
							item.PicLoaded=True
							item.widget_name=widget_pic
							#Log.e("start Download url=%s file=%s" %(item.dynPicUrl, item.dynPicPath))
							self.DownloadCounter[0]+=1
							gpDownloader().start(item.dynPicUrl,self.ListPicDownloaded,item,item.dynPicPath)
				if not self.createPicPages(item,widget_pic):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
		elif isinstance(item,CStreamItem):#Einträge
			self["IconInfo"].show()
			if isinstance(item.upnpItem,DIDLLite.MusicTrack) and len(item.metadata):#Musik
				if widget_desc_list and self.MAX_X==1 and 'Artist' in item.metadata:
					self[widget_desc_list].setText("%s: %s" %(_("Artist"),item.metadata['Artist']))
					self[widget_desc_list].show()
				if widget_info and self.MAX_X>1 and 'Artist' in item.metadata:
					self[widget_info].setText("%s: %s" %(_("Artist"),item.metadata['Artist']))
					self[widget_info].show()
			elif isinstance(item.upnpItem,DIDLLite.Photo) and len(item.metadata):#Bilder
				if widget_desc_list and self.MAX_X==1 and 'Resolution' in item.metadata:
					self[widget_desc_list].setText("%s: %s" %(_("Resolution"),item.metadata['Resolution']))
					self[widget_desc_list].show()
				if widget_info and self.MAX_X>1 and 'Resolution' in item.metadata:
					self[widget_info].setText("%s: %s" %(_("Resolution"),item.metadata['Resolution']))
					self[widget_info].show()
			elif isinstance(item.upnpItem,DIDLLite.VideoItem) and len(item.metadata):#Videos
				if widget_desc_list and self.MAX_X==1:
					text=""
					if 'Duration' in item.metadata:
						text+="%s: %s     " %(_("Duration"),item.metadata['Duration'])
					if 'Resolution' in item.metadata:
						text+="%s: %s     " %(_("Resolution"),item.metadata['Resolution'])
					if 'Genre' in item.metadata:
						text+="%s: %s" %(_("Genre"),item.metadata['Genre'])
					self[widget_desc_list].setText(text)
					self[widget_desc_list].show()
			elif isinstance(item.upnpItem,DIDLLite.VideoBroadcast):
				if item.EnigmaService and self.MAX_X==1:
					if widget_desc_list:
						EventID,EventName,EventDesc,EventStart,EventEnd = getEnigma2EPGfromEpgRef(item.EnigmaService)
						if EventID:
							self[widget_desc_list].setText("%s %s-%s    %s: %s" %(_("current"),EventStart,EventEnd,EventName,EventDesc))
							self[widget_desc_list].show()
			#else:
			#	Log.e(type(item.upnpItem))
			
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				#Log.e(item.dynPicPath)
				if item.dynPicPath and pathExists(item.dynPicPath):
					pass
				else:
					if item.PicLoaded==False:
						if item.dynPicUrl and item.dynPicPath:
							item.PicLoaded=True
							item.widget_name=widget_pic
							#Log.e("start Download url=%s file=%s" %(item.dynPicUrl, item.dynPicPath))
							self.DownloadCounter[0]+=1
							gpDownloader().start(item.dynPicUrl,self.ListPicDownloaded,item,item.dynPicPath)
				
				if not self.createPicPages(item,widget_pic):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
