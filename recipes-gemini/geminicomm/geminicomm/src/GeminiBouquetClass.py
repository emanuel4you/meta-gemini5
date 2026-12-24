# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, gUniSetup, GPMessagebox

from enigma import eServiceCenter, eDVBDB, eServiceReference
import Screens.InfoBar

def ServiceTypMenue(menu, currentTyp, item, text="Reconnect as Servicetype"):
	if currentTyp==eServiceReference.idGST:
		if ArchBox=="aarch64":
			menu.append(("%s (Stream %d)" %(_(text), eServiceReference.idStream),"newservicetyp",item,eServiceReference.idStream))
		menu.append(("%s (DVB %d)" %(_(text), eServiceReference.idDVB),"newservicetyp",item,eServiceReference.idDVB))
	elif currentTyp==8739:#idStream
		menu.append(("%s (GST %d)" %(_(text), eServiceReference.idGST),"newservicetyp",item,eServiceReference.idGST))
		menu.append(("%s (DVB %d)" %(_(text), eServiceReference.idDVB),"newservicetyp",item,eServiceReference.idDVB))
	elif currentTyp==eServiceReference.idDVB:
		menu.append(("%s (GST %d)" %(_(text), eServiceReference.idGST),"newservicetyp",item,eServiceReference.idGST))
		if ArchBox=="aarch64":
			menu.append(("%s (Stream %d)" %(_(text), eServiceReference.idStream),"newservicetyp",item,eServiceReference.idStream))
	elif currentTyp==8193:#idURI
		if ArchBox=="aarch64":
			menu.append(("%s (Stream %d)" %(_(text), eServiceReference.idStream),"newservicetyp",item,eServiceReference.idStream))
		menu.append(("%s (GST %d)" %(_(text), eServiceReference.idGST),"newservicetyp",item,eServiceReference.idGST))
		menu.append(("%s (DVB %d)" %(_(text), eServiceReference.idDVB),"newservicetyp",item,eServiceReference.idDVB))

def CreateBouquetByName(bName, BouquetTyp):
	def __buildBouquetID(str):
		tmp = str.lower()
		name = ''
		for c in tmp:
			if (c >= 'a' and c <= 'z') or (c >= '0' and c <= '9'):
				name += c
			else:
				name += '_'
		return name

	if config.usage.multibouquet.value:
		serviceHandler = eServiceCenter.getInstance()
		if serviceHandler:
			#bName += " (TV)"
			if BouquetTyp.startswith("Stream2NewTVBouquet"):
				bouquet_root = eServiceReference('1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "bouquets.tv" ORDER BY bouquet')
			else:
				bouquet_root = eServiceReference('1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "bouquets.radio" ORDER BY bouquet')
			
			mutableBouquetList = serviceHandler.list(bouquet_root).startEdit()
			
			if BouquetTyp.startswith("Stream2NewTVBouquet"):
				new_bouquet_ref = eServiceReference('1:7:1:0:0:0:0:0:0:0:FROM BOUQUET \"userbouquet.%s.tv\" ORDER BY bouquet'%(__buildBouquetID(bName)))
			else:
				new_bouquet_ref = eServiceReference('1:7:2:0:0:0:0:0:0:0:FROM BOUQUET \"userbouquet.%s.radio\" ORDER BY bouquet'%(__buildBouquetID(bName)))
			
			if mutableBouquetList:
				if not mutableBouquetList.addService(new_bouquet_ref):
					mutableBouquetList.flushChanges()
					eDVBDB.getInstance().reloadBouquets()
					mutableBouquet = serviceHandler.list(new_bouquet_ref).startEdit()
					if mutableBouquet:
						mutableBouquet.setListName(bName)
						Log.i("create Bouquet name='%s'" %bName)
						return (bName,new_bouquet_ref)
	#Log.e("create Bouquet name='%s'" %bName)
	return (None,None)

def createService4Enigma(item,Servicetyp=eServiceReference.idURI):#1=idDVB, 4097=idGST, 8193=idURI, 8739=idStream
	def _AddURLandName(isYT=False):
		server = NETCASTSERVER.get(item.metadata.get("Server-ID"))
		if server:
			url=item.url[len(url_parse.scheme)+1:]#http ersetzen
			item.EnigmaService+=":%s%s%s" %(server.ID,"%3a",urllib.quote(url))
		elif isYT:
			url=item.url[len(url_parse.scheme)+1:]#http ersetzen
			item.EnigmaService+=":%s%s%s" %("gp_youtube","%3a",urllib.quote(url))
		else:
			item.EnigmaService+=":%s" %urllib.quote(item.url)
	
	if not isinstance(item,CStreamItem) or not item.url or item.url=="None":
		return
	try:
		tvgID=item.metadata.get("TVG-ID")
		url_parse = urlparse.urlparse(item.url)
		urlparsesplit = url_parse.path.split(":")
		#Log.e(item.url)
		#URL ist ein Service von Enigma z.B. bei Upnp
		if len(urlparsesplit)==11 and not item.EnigmaService:
			urlparsesplit[0]=urlparsesplit[0][1:]# / abschneiden
			#Picon ermitteln
			serviceicon=""
			for x in range(10):
				serviceicon+=urlparsesplit[x]+"_"
			#Log.e("enigma stream %s" %serviceicon)
			iconpng="%s%s.png" %(config.usage.configselection_piconspath.getValue(),serviceicon[:-1])
			if pathExists(iconpng):#im Enigmapfad suchen 
				item.dynPicPath=iconpng
			else:
				try:
					iconpng="%s/%s.png" %(gpconfset.gwidgets.picon_channel.getValue(),serviceicon[:-1])
					if pathExists(iconpng):#im Geminipfad suchen
						item.dynPicPath=iconpng
				except:
					pass
			
			urlparsesplit[10]=urllib.quote(item.url)
			item.EnigmaService=":".join(urlparsesplit)
			return
		#Wenn TVG-ID vorhanden ist
		if tvgID:
			if not item.EnigmaService:
				item.EnigmaService="%s" %getTVGID2Service(tvgID,Servicetyp)
				_AddURLandName()
				item.EnigmaService+=":%s" %item.name
		else:
			if not item.EnigmaService:
				if item.mediatype=="videobroadcast_youtube":
					item.EnigmaService="%s" %getTVGID2Service(item.metadata.get("VideoID"))
					_AddURLandName(isYT=True)
					item.EnigmaService+=":%s" %item.name
				else:
					item.EnigmaService="%d:0:0:0:0:0:0:0:0:0" %Servicetyp
					_AddURLandName()
					item.EnigmaService+=":%s" %item.name
	except Exception as e:
		Log.e(e)

def Channel2EnigmaBouquet(bouquet,servicestr):
	serviceHandler = eServiceCenter.getInstance()
	list = bouquet and serviceHandler.list(bouquet)
	if list:
		mutableList = list.startEdit()
		if not mutableList is None:
			InfobarInstance = Screens.InfoBar.InfoBar.instance
			
			if InfobarInstance and not mutableList.addService(eServiceReference(servicestr)):
				InfobarInstance.bouquetNumOffsetCache = {}
				mutableList.flushChanges()
				if config.usage.multibouquet.getValue():
					InfobarInstance.servicelist.nextBouquet()
					InfobarInstance.servicelist.prevBouquet()
				return True
	return False

class GPBouquet(object):
	def __init__(self, session):
		self.session=session

	def createBouquetMenu(self,item,menu):
		if item and isinstance(item,CStreamItem):
			if item.EnigmaService:
				if len(menu):
					menu.append((" ", "----"))
				menu.append((_("Add stream to Bouquet?"), "Stream2Bouquet", item))
				if config.usage.multibouquet.getValue():
					#menu.append((" ", "----"))
					if item.mediatype.startswith("music"):
						menu.append((_("Stream to new Radio Bouquet?"), "Stream2NewRadioBouquet", item))
						menu.append((_("New bouquet with all channels?"), "Stream2NewRadioBouquet_ALL", item))
					else:
						menu.append((_("Stream to new TV Bouquet?"), "Stream2NewTVBouquet", item))
						menu.append((_("New bouquet with all channels?"), "Stream2NewTVBouquet_ALL", item))
					
		return menu

	def BouquetMenuCallback(self, what=None):
		if what is None:
			return
		self.service_item=what[2]
		if what[1]=="Stream2Bouquet":
			if self.service_item.mediatype.startswith("music"):
				bouquets=getBouquetList(False,True)
			else:
				bouquets=getBouquetList(True,False)
			if len(bouquets):
				self.session.openWithCallback(self.__Stream2Bouquet, GeminiCBox, bouquets, _("Please select a bouquet"))
		elif what[1].startswith("Stream2NewTVBouquet") or what[1].startswith("Stream2NewRadioBouquet"):
			self.session.openWithCallback(boundFunction(self.__MakeBouquet,what[1]), gUniSetup, title=what[0], entry0=(_("Bouquet"), "new_Bouquet"))
		
		self.GreenMenuCallback(what)
		
	def GreenMenuCallback(self,what):#wegen weiterer Einträge im Plugin
		pass

	def __MakeBouquet(self, typ, newName=None):
		if newName:
			retval=CreateBouquetByName(newName,typ)
			if typ=="Stream2NewRadioBouquet_ALL" or typ=="Stream2NewTVBouquet_ALL":#Mehrere Streams
				if retval:
					bouquet = retval[1]
					for item in self.itemlist:
						if isinstance(item,CStreamItem):
							isok=False
							if typ=="Stream2NewRadioBouquet_ALL" and item.mediatype.startswith("music"):
								isok=True
							if typ=="Stream2NewTVBouquet_ALL" and item.mediatype.startswith("videobroadcast"):
								isok=True
							if isok:
								createService4Enigma(item)
								if item.EnigmaService:
									if Channel2EnigmaBouquet(bouquet,item.EnigmaService):
										Log.i("Channel added %s" %item.name)
									else:
										Log.e("Channel added %s" %item.name)
					eDVBDB.getInstance().reloadBouquets()
			else:
				self.__Stream2Bouquet(retval)#Ein Stream
				
	def __Stream2Bouquet(self, retval=None):
		if retval:
			bouquet = retval[1]
			if self.service_item.EnigmaService:
				if Channel2EnigmaBouquet(bouquet,self.service_item.EnigmaService):
					eDVBDB.getInstance().reloadBouquets()
					self.session.open(GPMessagebox, _("Channel added"), timeout=5)
					
				else:
					self.session.open(GPMessagebox, _("Channel could not be added"), timeout=5, iserror=True)
