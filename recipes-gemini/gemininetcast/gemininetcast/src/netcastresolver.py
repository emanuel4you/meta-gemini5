# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _
from .netcasttools import GetServicetype, GNETCASTDEBUG

from enigma import eServiceCenter
try:
    from enigma import iUriService, eUriResolver, StringList
except ImportError:
    iUriService = object
    class eUriResolver:
        def __init__(self, schemas=None):
            pass
    def StringList(x):
        return x
from Components.config import config
import Screens.InfoBar

class NetcastUriResolver(eUriResolver):
	instance = None
	def __init__(self,schemas):
		eUriResolver.__init__(self, StringList(schemas))
		Log.i(schemas)
		self.__lastService=None
		self.__ServiceTyp=4097
		self.__func=None
		
	def __CleanFunc(self):
		if GNETCASTDEBUG and self.__func:
			try:
				pos=str(self.__func).find("_lister.")
				if pos:
					cleanModul(str(self.__func)[1:pos+7])
				del self.__func
				self.__func=None
			except Exception as e:
				Log.e(e)

	def resolve(self, service, uri):
		self.__lastService=service
		self.__ServiceTyp=eServiceReference.idGST
		newurl=None
		urisplit = uri.split("://")
		if GNETCASTDEBUG:
			Log.e("uri=%s" %urisplit)
		if len(urisplit)==2:
			server=NETCASTSERVER.get(urisplit[0])
			refstring=None
			if server:
				#Typ/Scheme
				headers={}
				newurl="http://" + str(urisplit[1])
				#http oder https
				urltype=server.metadata.get("StreamUrlType")
				if urltype:
					newurl="%s://%s" %(str(urltype),str(urisplit[1]))
				#-------------Name------------------
				
				try:#im eServiceCenter suchen
					InfobarInstance = Screens.InfoBar.InfoBar.instance
					cur = InfobarInstance.servicelist.getCurrentSelection()
					serviceHandler = eServiceCenter.getInstance()
					info = serviceHandler.info(cur)
					sname = info and info.getName(cur) or ""
					service.setResolvedName(sname.replace('\xc2\x86', '').replace('\xc2\x87', ''))
					refstring=cur.toString()
				except Exception as e:
					Log.e(e)
				#-------------UserAgent-------------
				
				useragent=server.metadata.get("UserAgent")
				if useragent:
					headers={"User-Agent":str(useragent)}
					if 'setResolvedUserAgent' in [func for func in dir(iUriService) if callable(getattr(iUriService, func))]:#getht z.Z nur im UNI-IMage
						service.setResolvedUserAgent(useragent)
				
				#-------------URL erweitern-------------
				
				attachurl=server.metadata.get("AttachURL")
				if attachurl:
					newurl+=attachurl
				
				#-------------ServiceTyp-------------
				
				LastChannelMode=config.servicelist.lastmode.getValue()
				if LastChannelMode=="tv":
					TVServiceTyp=server.metadata.get("TVServiceType")#erst beim Server nach vorgabe suchen
					if TVServiceTyp:
						self.__ServiceTyp=TVServiceTyp
				else:
					RadioServiceTyp=server.metadata.get("RadioServiceType")#erst beim Server nach vorgabe suchen
					if RadioServiceTyp:
						self.__ServiceTyp=RadioServiceTyp
					
				if refstring:#dann bei Manueller Vorgabe
					self.__ServiceTyp=GetServicetype(CreateNeutralRef(refstring)[0]) or self.__ServiceTyp
				
				#-------------user pass-------------
				#if newurl.find("{username}")>0 and newurl.find("{password}")>0 and 'Username' in server.metadata and 'Password' in server.metadata:
				#	newurl=newurl.format(username=server.metadata["Username"],password=server.metadata["Password"])
				
				try:#Module laden
					if server.mediatype=="api":
						importclass=urisplit[0].split("_")[1]
						self.__func=myImportModule("Plugins.GP5.lib.%s_lister:%s" %(importclass,importclass))
						
						kwargs={'url': newurl,'headers': headers, "Server":server, "Mode":LastChannelMode}
						result=self.__func.GetResolver(callback=self.__getResolverStreams,kwargs=kwargs)
						if GNETCASTDEBUG:
							Log.e("result=%r" %result)
						if isinstance(result,str) and len(result):#Nur URL ermitteln
							newurl=result
						elif isinstance(result,dict) and len(result):#url und UserAgent
							newurl=result.get('url')
							useragent=result.get("useragent")
							if useragent:
								if 'setResolvedUserAgent' in [Urifunc for Urifunc in dir(iUriService) if callable(getattr(iUriService, Urifunc))]:#getht z.Z nur im UNI-IMage
									service.setResolvedUserAgent(useragent)
						else:
							return True#Thread gestartet
				except Exception as e:
					newurl=None
					Log.e(e)

		if newurl:
			self.__CleanFunc()
			if GNETCASTDEBUG:
				Log.e("serviceTyp=%d newurl=%s" %(self.__ServiceTyp,newurl))
			service.setResolvedUri(newurl, self.__ServiceTyp)
			return True
		else:
			service.failedToResolveUri()
			return False
		
	def __getResolverStreams(self,rawdata):
		kwargs=rawdata[0]
		#Log.e(rawdata[1])
		Streams=None
		
		if isinstance(rawdata,tuple) and rawdata[0]=="error":
			Log.e(rawdata[1])
		elif isinstance(rawdata,tuple) and isinstance(rawdata[1],list) and len(rawdata[1]):#ist ein SubStream
			Streams=rawdata[1]
		elif isinstance(rawdata,tuple) and isinstance(rawdata[1],CStreamItem):#ist ein StreamItem
			vItem=rawdata[1]
			if 'dashManifestUrl' in vItem.metadata:
				self.__CleanFunc()
				self.__lastService.setResolvedUri(vItem.metadata['dashManifestUrl'], self.__ServiceTyp)
				return True
			elif len(rawdata[1].VideoStreams):
				Streams=vItem.VideoStreams
				
		if Streams:
			self.__CleanFunc()
			if GNETCASTDEBUG:
				Log.e("serviceTyp=%d streamurl=%s" %(self.__ServiceTyp,Streams[0].url))
			if not self.__lastService.ptrValid():
				Log.e("Service became invalid!")
				return False
			else:
				self.__lastService.setResolvedUri(Streams[0].url, self.__ServiceTyp)
				return True
			
		self.__lastService.failedToResolveUri()
		return True
