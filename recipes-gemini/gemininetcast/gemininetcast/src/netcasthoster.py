# -*- coding: utf-8 -*-

try:
	from Plugins.GP5.geminicomm.gcommtools import *
except:
	from coherence.backends.netcastutils import *
	
from Plugins.GP5.gemininetcast.hoster.modulelist import modulelist
	
def getHosterUrls(HosterClass,url):
	val = HosterClass.get_host_and_id(url)
	if val:
		host,mediaid=val
		Log.i("Host=%s mediaid=%s" %(HosterClass.name,mediaid))
		return HosterClass.get_media_url(host,mediaid)
	return None

def searchHoster(hoster,url):
	hlsurl=None
	mp4url=None
	reHeader=None
	try:
		Log.i("______________hoster=%s url=%s" %(hoster,url))
		for x in modulelist:
			func=myImportModule(x)
			if func:
				mediaurl=getHosterUrls(func,url)
				Log.e(mediaurl)
				if mediaurl:
					mediaurlsplit=mediaurl.split("|||")
					if len(mediaurlsplit)>=2:
						reHeader={}
						for x in mediaurlsplit[1].split('&'):
							header=x.split("=",1)
							if len(header)==2:
								reHeader[str(header[0])]=str(header[1])
						Log.e(reHeader)
					if len(mediaurlsplit):
						url=mediaurlsplit[0]
						if url.find('mp4')>0:
							mp4url=str(url)
						else:
							hlsurl=str(url)
					return hlsurl,mp4url,reHeader,True
	except Exception as e:
		Log.e(e)
	return None,None,None,False#hlsurl,mp4url,reHeader,hosterfound
	
def prioHoster(hoster):
	if hoster=="streamtape":
		return 10
	elif hoster=="clipboard":
		return 9
	elif hoster=="voe":
		return 8
	return 1
