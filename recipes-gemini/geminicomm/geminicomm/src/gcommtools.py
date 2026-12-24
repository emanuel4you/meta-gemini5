# -*- coding: utf-8 -*-
#def cleanModul(name,debug=1):
#def GetLanguage():
#def getIconPackagepath():
#Animationen laden
#def loadSkinHelpVariables(force=0):
#def searchAnimation(skinname):
#def import_from_myfile(path):

#def ServiceTypMenue(menu, currentTyp, item, text="")
#def IsContentPresent(regex, content, getList=False):
#def pathRemove(path):
#def getRealPath(path):
#def pathRename(old,new):
#def getUrlExtension(url):
#def getHostname():
#def CleanString(data):
#def getFileTime(path):
#def cutExtension(path):
#def readjson(jsonstr=None,filename=None):
#def CreateTSName(item):
#def CreateDir(path):
#def GetGeminiCachdir():
#def CheckCacheDir():
#def CreateMD5(path=None,md5str=None,limit=30000):
#def getHumanDate(ctime, what=0):
#def HumanTimeDiffStr(last_time):
#def MountCommand(device, mountpoint, options=""):
#def UnMountCommand(mountpoint):
#def isMount(path):
#def getFilesystems():
#def ProcessRunning(name,pidfile=False):
#def SystemD_is_Active(name):
#def SystemD_Command(com, name):

#def svgResolution(tfile):
#def svgRatio(tfile, size):
#def myLoadPixmap(filename, pluginpath, desktop=None, size=None):
#def RandomTempFile(stringLength=10):

#def getPicInfoData(item):
#def GetMovieGenre(filename):
#def CheckCoverInMatadata(item):
#def CreateNfoFile(path,item):
#def GetMovieNfoFile(path,item):
#def GetMovieInfoFile(path,item):
#def GetMovieTxtFile(path,item):
#def GetMovieCutFile(item):
#def getMovieSoundInfoData(item, read_help_files=True, use_ffmpeg=True):

#def getBouquetList(getTV=False,getRadio=False):
#def getChannelListfromBouquet(bouquet):
#def getEnigma2EPGfromEpgRef(epgref,count=1):
#def getTVGID2Service(tvgID, data2=0, Servicetyp=eServiceReference.idURI, asPicon=False):

#def CreateBytesToFile(path,rawdata):
#def CreateFileToBytes(path):

#class gpDownloader(object):
#class Thread
#class GcommEvent(object):
#class DisplaySetup(object): Für Setup
#class CStreamItem(object):
#class CBackItem(object):
#class CFileItem(object):
#class CDirItem(object):

GCOMM_DEBUG=0

from .gcommdata import *
from Plugins.GP5.geminilocale.gLocale import _, ArchBox, isAIOImage
from .readTSFiles import CutList

from Plugins.GP5.geminilocale.gLocale import Log
from Tools.LoadPixmap import LoadPixmap
from Tools.HardwareInfo import HardwareInfo
from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, SCOPE_CONFIG, prettySize as getHumanSize, createDir, copytree
from Tools.Downloader import downloadWithProgress, url_parse
from Tools import Notifications
from Tools.BoundFunction import boundFunction

from Screens.MessageBox import MessageBox
from Components.config import config, Config, ConfigSubsection, ConfigFile, ConfigText, ConfigInteger, ConfigOnOff, ConfigBoolean, ConfigSubsection
from Components.ScreenAnimations import ScreenAnimations
from enigma import eSize, eServiceReference, ePythonMessagePump, eTimer, eEPGCache
from skin import skinGlobals, dom_skins

import os, stat, time, json, hashlib, re, ssl, random, string, ast, socket, uuid, datetime, struct, errno, urlparse, dateutil, glob

PYTHONVERS = sys.version_info.major
if PYTHONVERS==3:
	import subprocess
else:
	import commands

import xml.etree.cElementTree
from xml.dom import minidom

from shutil import move as sh_move, rmtree, copyfile
from PIL import Image as PILImage
from PIL.ExifTags import TAGS, GPSTAGS
from threading import Thread, Lock
from collections import deque
#Internet
from twisted.web.client import downloadPage as tw_downloadPage, getPage as tw_getPage
from twisted.internet._sslverify import ClientTLSOptions
from twisted.internet import ssl as tw_ssl
from twisted.internet import reactor
from twisted.web.client import Agent, RedirectAgent, readBody, FileBodyProducer, CookieAgent, ContentDecoderAgent, GzipDecoder
from twisted.web.http_headers import Headers
from twisted.python.compat import networkString
from io import BytesIO
import cookielib
import requests, urllib.parse
GPUSERAGENT="Mozilla/5.0 (Windows NT 6.1) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36"

GEMINIPLAYERRUNNING={}
GEMINIPLAYERRUNNING["PicPlayer"]=None
GEMINIPLAYERRUNNING["MoviePlayer"]=None
GEMINIPLAYERRUNNING["SoundPlayer"]=None
GEMINIPLAYERRUNNING["WebBrowser"]=None
GEMINIPLAYERRUNNING["PdfViewer"]=None

createDir(GEMINICACHEDIR,True)


#----------------------Config-File-----------------------------

GEMINICONFIGFILE=resolveFilename(SCOPE_CONFIG, "gpsettings")
gpconfset = Config()

if not os.path.exists(GEMINICONFIGFILE):
	try:
		import os
		fd = os.open(GEMINICONFIGFILE, os.O_RDWR|os.O_CREAT)
		os.close( fd )
	except Exception as e:
		Log.e(e)
gpconfset.loadFromFile(GEMINICONFIGFILE)

#----------------------API-Keys-----------------------------

def API_Key_TMDB():#API-Key fuer TMDB
	def _getDevID():
		return "efe"
	#return "fe519939a075a2a2ce0f498365598efe"
	return "fe" + str(519939) + "a075a2a2ce0f498365598" + _getDevID()
		
def API_Key_OMDB():#API-Key fuer OMDB
	def _getDevID():
		return "24"
	#apikey=797f5b24
	return str(797) + "f5b" + _getDevID()
		
def API_Key_TVDB():#API-Key fuer TVDb
	def _getDevID():
		return "1E9"
	#return "A226845D0E7531E9"
	return "A" + str(226845) + "D0E753" + _getDevID()

#----------------------Plugins abfrage-----------------------------
try:
	from Plugins.GP5.geminiwidgets.gVersion import gVersion
	GEMINIWIDGETS=True
except Exception as e:
	GEMINIWIDGETS=False
	
try:
	from Plugins.GP5.geminibluetooth.gVersion import gVersion
	GEMINIBTFOUND=True
except Exception as e:
	GEMINIBTFOUND=False

try:#GeminiGmaps
	from Plugins.GP5.geminigmaps.gVersion import gVersion
	GEMINIMAPSFOUND=True
except Exception as e:
	GEMINIMAPSFOUND=False
	GEMINIMAPSNAME="Gemini-Maps"
	GEMINIMAPSPACKAGE="geminigmaps"

try:#VOD-Plugin von 
	from Plugins.GP5.geminivod.vodtools import GEMINIVOD_PATH
	Vodpluginfound=True
except:
	Vodpluginfound=False
	
try:#Gemininetcast
	from Plugins.GP5.gemininetcast.gVersion import gVersion
	GEMININETCAST=True
except Exception as e:
	GEMININETCAST=False
	GEMININETCASTNAME="Gemini-Netcast"
	GEMININETCASTPACKAGE="gemininetcast"
	
try:#GeminiFileBrowser
	from Plugins.GP5.geminifilebrowser.gVersion import gVersion
	GEMINIFILEBROWSERFOUND=True
except Exception as e:
	GEMINIFILEBROWSERFOUND=False
	GEMINIFILEBROWSERNAME="Gemini-Filebrowser"
	GEMINIFILEBROWSERPACKAGE="geminifilebrowser"
	
try:#GeminiPDF
	from Plugins.GP5.geminipdf.gVersion import gVersion
	GEMINIPDFFOUND=True
except Exception as e:
	GEMINIPDFFOUND=False
	GEMINIPDFNAME="Gemini-PDF"
	GEMINIPDFPACKAGE="geminipdf"

try:#Enigma-Browser
	from Plugins.Extensions.Browser.Browser import Browser as EnigmaBrowser
	ENIGMABROWSERFOUND=True
except:
	ENIGMABROWSERFOUND=False
	
try:#PluginAssistance
	from Plugins.Extensions.PluginAssistance.mainscreen import directOpenPluginAssistance
	PLUGINASSIFOUND=True
except:
	PLUGINASSIFOUND=False
	
try:#BlueDisc
	from Plugins.Extensions.BludiscPlayer.plugin import BludiscMenu
	ENIGMABLUDISC=True
except:
	ENIGMABLUDISC=False
	ENIGMABLUDISCNAME=_("Bluray-Player")
	ENIGMABLUDISCPACKAGE="enigma2-plugin-extensions-bludiscplayer"
	
try:#DVD-Player
	from Plugins.Extensions.DVDPlayer.plugin import DVDPlayer
	ENIGMADVDPLAYER=True
except:
	ENIGMADVDPLAYER=False
	ENIGMADVDPLAYERNAME=_("DVD-Player")
	ENIGMADVDPLAYERPACKAGE="enigma2-plugin-extensions-dvdplayer"

#--------------------------------------Module----------------------------------

def cleanModul(name,debug=1):
	try:
		if debug==0:
			return
		del sys.modules[name]
	except:
		pass
		
def myImportModule(path):
	try:
		path_parts = path.split(':')
		module = __import__(path_parts[0], fromlist=path_parts[1])
		return getattr(module, path_parts[1])
	except Exception as e:
		if GCOMM_DEBUG:
			Log.e(e)
	return None

#--------------------------------------Icons----------------------------------

def getIconPackagepath():
	return "/usr/share/enigma2/iconpackages/" + gpconfset.geminiGlobal.iconpackages.value + "/"
	
def GetLanguage():
	lang=config.osd.language.getValue()#voll de_DE
	return lang,lang.split("_")[0]
	
#-----------------------------Animationen-----------------------------------

try:
	_defskin = config.skin.primary_skin.getValue()
	loadAni=ScreenAnimations()
	if "Default-HD" in _defskin or "Default-FHD" in _defskin or "Default-WQHD" in _defskin or _defskin=="skin.xml":
		loadAni.fromXML(GCOMM_PATH+"animations.xml")
	else:
		ANIMATIONS_PATH =resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml","/animations.xml"))
		if os.path.exists(ANIMATIONS_PATH):
			loadAni.fromXML(ANIMATIONS_PATH)
	del loadAni
except Exception as e:
	Log.e(e)

#Global aus localer skin.xml lesen
def loadSkinHelpVariables(force=0):
	_defskin = config.skin.primary_skin.getValue()
	if "Default-HD" in _defskin or "Default-FHD" in _defskin or "Default-WQHD" in _defskin or _defskin=="skin.xml" or force>0:
		for (path, skin) in dom_skins:
			if path==GCOMM_PATH:
				for g in skin.findall("globals"):
					for value in g.findall("value"):
						#Log.e("Global skin value : %s" %(value.attrib,))
						skinGlobals[value.attrib["name"]] = value.attrib["value"]
						
	if 'gcomm_player_stop' not in skinGlobals and force==0:
		loadSkinHelpVariables(force=force+1)

def searchAnimation(skinname):
	if gpconfset.geminiGlobal.EnigmaAnimation.getValue()=="on":
		try:
			if skinname in skinGlobals:
				val = ast.literal_eval(skinGlobals[skinname])
				if "ani" in val:
					return val['ani']
		except Exception as e:
			Log.e(e)
	return "simple_fade"
	
config.cmdline = ConfigSubsection()   
config.cmdline.animations = ConfigBoolean(default = False, descriptions={False: _("no"), True: _("yes")})
	
def setEnigma2Animation():
	changed=False
	if gpconfset.geminiGlobal.EnigmaAnimation.getValue()=="off":
		if config.cmdline.animations.value:
			changed=True
			Log.i("disabled animation")
			config.cmdline.animations.value=False
	else:
		if not config.cmdline.animations.value:
			changed=True
			Log.i("enabled animation")
			config.cmdline.animations.value=True
	if changed:
		config.cmdline.animations.save()
	return changed

#--------------------------------------File-Cache----------------------------------

def getGeminiFileCache(filename, timeout, typ="json"):
	if pathExists(filename) and time.time()-getFileTime(filename) < timeout:
		Log.i("read from File %s" %filename)
		if typ=="json":
			return readjson(filename=filename)
		elif typ=="r" or typ=="rb":
			return CreateFileToBytes(filename,typ)
	if typ=="json":
		return dict()
	return None
			
def setGeminiFileCache(filename, value, typ='w'):
	CreateBytesToFile(filename,value,typ)
	
def CreateBytesToFile(path,rawdata,typ='w'):
	try:
		with open(path, typ) as cfile:
			cfile.write(rawdata)
		return pathExists(path)
	except Exception as e:
		Log.e(e)
	return False
	
def CreateFileToBytes(path,typ='r'):
	try:
		rfile = open(path, typ)
		data=rfile.read()
		rfile.close()
		return data
	except Exception as e:
		Log.e(e)
	return None

#-------------------------------------------

def simpleSysCommand(pump, messages, item):
	errorstr="unknown error"
	try:
		val = commands.getstatusoutput(item.kwargs['command'])
		if val and len(val)>1:
			if val[0]==0:
				return item.kwargs,val[0],val[1]
			else:
				errorstr="%d %s" %(val[0],val[1])
	except Exception as e:
		Log.e(e)
		errorstr=str(e)
	return item.kwargs,("error",errorstr)

#--------------------------Download-----------------------------

StoppAbortDownloadThread=[False,False]#Pos1 Stop, Pos2 Abbruch

def simpleUrllibDownload(pump, messages, item):
	url=item.kwargs.get("url")
	headers=item.kwargs.get("headers",{})
	postdata=item.kwargs.get("postdata")
	wFile=item.kwargs.get("file")
	
	params=item.kwargs.get("params")
	timeout=item.kwargs.get("timeout",10)
	wFile=item.kwargs.get("file")
	stoptime=item.kwargs.get("stoptime")
	verify=item.kwargs.get("verify",False)
	authmodul=item.kwargs.get("authmodul")
	method=item.kwargs.get("method","GET")
	onlyHeader=item.kwargs.get("onlyHeader",False)
	getCookies=item.kwargs.get("getCookies",False)

	result=simpleDownloadnoThread(url, method, headers, postdata, True, timeout, params, verify, stoptime, wFile, authmodul, onlyHeader, getCookies)
	if isinstance(result,tuple) and result[0]=="error":
		return item.kwargs,result
	else:
		if wFile:
			return item.kwargs,result
		else:
			return item.kwargs,result
	return item.kwargs,("error","unknown error")
	
def simpleDownloadnoThread(url, method="GET", headers={}, postdata=None, fromThread=False, timeout=8, params=None, verify=False, stoptime=None, wFile=None, authmodul=None, onlyHeader=False, getCookies=False):#postdata und headers sind dict
	response=None
	stream=False

	if not 'User-Agent' in headers:
		headers["User-Agent"] = GPUSERAGENT
	if params:
		url+="?"+urllib.parse.urlencode(params)
	if wFile:
		stream=True
	
	if GCOMM_DEBUG:
		Log.e("url=%s method=%s wFile=%r" %(url,method,wFile))

	with requests.Session() as session:
		try:
			if method=="GET":
				response = session.get(url, data=postdata, headers=headers, timeout=timeout, verify=verify, auth=authmodul, stream=stream)
			elif method=="HEAD":
				response = session.head(url, data=postdata, headers=headers, timeout=timeout, verify=verify, auth=authmodul, stream=stream)
			else:
				response = session.post(url, data=postdata, headers=headers, timeout=timeout, verify=verify, auth=authmodul, stream=stream)
			response.raise_for_status()

		except requests.exceptions.HTTPError as errh:
			Log.e(errh)
			if fromThread:
				return ("error",str(errh))
		except requests.exceptions.ConnectionError as errc:
			Log.e(errc)
			if fromThread:
				return ("error",str(errc))
		except requests.exceptions.Timeout as errt:
			Log.e(errt)
			if fromThread:
				return ("error",str(errt))
		except requests.exceptions.RequestException as err:
			Log.e(err)
			if fromThread:
				return ("error",str(err))

		if response:
			if GCOMM_DEBUG:
				Log.e(response.status_code)
			if onlyHeader:
				return response.headers
			if getCookies:
				return response.cookies
			if wFile and response.status_code==200:#gleich Datei schreiben
				try:
					pathRemove(wFile)
					chunk_size=100*1024
					Log.i("write '%s' with ChunkSize=%d" %(wFile,chunk_size))
					with open(wFile, 'wb') as f:
						for chunk in response.iter_content(chunk_size=chunk_size):
							if StoppAbortDownloadThread[0] or StoppAbortDownloadThread[1]:
								Log.e(StoppAbortDownloadThread)
								response.close()
							if stoptime and time.time()>=stoptime:
								Log.e("Timeout")
								response.close()
							if chunk:
								f.write(chunk)
				except Exception as syse:
					Log.e("error filefunc=%s" %syse)
					if fromThread:
						return ("error",str(syse))
						
				if StoppAbortDownloadThread[1]:#Abbruch, gleich loeschen
					Log.e("remove downloadfile")
					pathRemove(wFile)
				return pathExists(wFile)
			else:
				return response.content

	return response
	

class gpDownloader(object):
	def __init__(self):
		self.__running=False
		
	def isRunning(self):
		return self.__running

	def start(self, url, callback, what, filename=None, contextFactory=None, method="GET", headers={}, timeout=15, body=None, cookies=None, gzip_decoding=True, onlyHeaders=False, postdata=None, cookiesJar=None):
		try:#Eigene SSL
			scheme, host, port, path = url_parse(url)
			if scheme == 'https' and contextFactory is None:
				class myTLSSNIContextFactory(tw_ssl.ClientContextFactory):
					def getContext(self, hostname=None, port=None):
						ctx = tw_ssl.ClientContextFactory.getContext(self)
						ClientTLSOptions(hostname, ctx)
						return ctx
				contextFactory = myTLSSNIContextFactory()
		except Exception as e:
			contextFactory = None
			Log.e(e)
		
		self.__onlyHeaders=onlyHeaders
		if contextFactory:#SSL
			agent = RedirectAgent(Agent(reactor,contextFactory=contextFactory))
		else:
			agent = RedirectAgent(Agent(reactor))
		
		if not "User-Agent" in headers:
			headers["User-Agent"] = [ GPUSERAGENT ]
		
		if gzip_decoding:
			agent = ContentDecoderAgent(agent, [('gzip', GzipDecoder)])
		if cookies:
			agent = CookieAgent(agent, cookielib.CookieJar())
		if cookiesJar:
			agent = CookieAgent(agent, cookiesJar)


		bodyProducer = None
		if body is not None:
			try:
				bodyProducer = FileBodyProducer(BytesIO(body))
			except:
				bodyProducer = FileBodyProducer(body)
		
		def_headers=Headers(headers)
		if cookies:
			def_headers = def_headers.copy()
			def_headers.addRawHeader(b'cookie', networkString(cookies))
		
		try:
			deferred = agent.request(method, url, def_headers, bodyProducer)
			self.__running=True
		except Exception as e:
			Log.e(e)
			self.__running=False
			callback(("error",str(e),what))
			return

		timeoutCall = reactor.callLater(timeout, deferred.cancel)
		def completed(passthrough):
			if timeoutCall.active():
				timeoutCall.cancel()
			return passthrough
		deferred.addBoth(completed)
		deferred.addCallback(self.__innerCallback, callbackArgs=[callback,what,filename])
		deferred.addErrback(self.__ErrorCallback, callbackArgs=[callback,what,filename])
		return deferred
		
	def __innerCallback(self,response, callbackArgs):
		#Log.e(response.headers)
		if (response.code == 200):
			if self.__onlyHeaders:
				callbackArgs[0](("headers",list(response.headers.getAllRawHeaders()),callbackArgs[1]))
			else:
				#Log.e(response)
				readBody(response).addCallback(self.__sendData,callbackArgs)
		else:
			Log.e(response.code)
			self.__running=False
			callbackArgs[0](("error","HTTP-Error %d" %response.code,callbackArgs[1]))
		
	def __sendData(self,data,callbackArgs):
		self.__running=False
		if isinstance(data,str):
			if callbackArgs[2]:
				if CreateBytesToFile(callbackArgs[2], data):
					callbackArgs[0]((callbackArgs[1],callbackArgs[2]))
			else:
				callbackArgs[0]((callbackArgs[1],data.decode("utf-8", "replace")))
		else:
			callbackArgs[0]((callbackArgs[1],data))

	def __ErrorCallback(self,err,callbackArgs):
		self.__running=False
		callbackArgs[0](("error",str(err.value),callbackArgs[1]))

def downloadfin():
	Log.i("download done")

#-----------------------------Zeit-Routinen---------------------------------------

def getSummerTime():
	localtime = time.localtime()
	if localtime.tm_isdst:
		return 3600
	return 0

def getLocalTimeOffset():#DE ist -3600 bei Sommerzeit -7200
	offset = (datetime.datetime.utcnow() - datetime.datetime.now())
	return int(offset.total_seconds())

def getTimeZoneOffset(timezonestr):
	try:
		#zonename = config.timezone.zone.getValue()
		dtime = datetime.datetime(2022, 1, 1, tzinfo=dateutil.tz.gettz(timezonestr))
		if dtime.utcoffset():
			return int(dtime.utcoffset().total_seconds())
	except Exception as e:
		Log.e(e)
	return 0
	
def myTimeParser(datestring,offsetLocalTime,summertime=0):
	try:
		dtime=dateutil.parser.parse(datestring)
		utcoffset=sumoffset=0
		if dtime.utcoffset():
			utcoffset=int(dtime.utcoffset().total_seconds())
		
		if utcoffset==0:
			sumoffset=-offsetLocalTime
		elif utcoffset>0:
			sumoffset=utcoffset+offsetLocalTime
		elif utcoffset<0:
			sumoffset=utcoffset-offsetLocalTime
		
		#Log.e("utcoffset=%d sumoffset=%d summertime=%d" %(utcoffset,sumoffset,summertime))
		return int(time.mktime(dtime.timetuple()))+int(sumoffset)-summertime
	except Exception as e:
		Log.e(str(e))
	return 0
	
#def myTimeParser(datestring,offsetLocalTime):
#	try:
#		dtime=dateutil.parser.parse(datestring)
#		utcoffset=sumoffset=0
#		if dtime.utcoffset():
#			utcoffset=int(dtime.utcoffset().total_seconds())
#		
#		if utcoffset==0:
#			sumoffset=-offsetLocalTime
#		elif utcoffset>0:
#			sumoffset=utcoffset+offsetLocalTime
#		elif utcoffset<0:
#			sumoffset=utcoffset-offsetLocalTime
#			
#		return int(time.mktime(dtime.timetuple()))+int(sumoffset)
#	except Exception as e:
#		Log.e(str(e))
#	return 0

def getTimeOffset(zonename):#------------------------oldint
	try:
		#zonename = config.timezone.zone.getValue()
		default_date = datetime.datetime.combine(datetime.datetime.now(), datetime.time(0, tzinfo=dateutil.tz.gettz(zonename)))
		return int(default_date.utcoffset().total_seconds())
	except Exception as e:
		Log.e(e)
	return 0

def myTimeFormater(datestring, format):#------------------------old
	dtime=0
	try:
		dtime=datetime.datetime.strptime(datestring, format)
		return int(time.mktime(dtime.timetuple()))
	except Exception as e:
		#Log.e("str=%s error=%s" %(datestring,str(e)))
		if str(e).find("\'z\'")==0:# '%Y%m%d%H%M%S %z' %z nicht erlaub unter python <3
			try:
				dtime=datetime.datetime.strptime(datestring[:-6], format[:-3]) #" +0000" und " %z" abschneiden
				dtime=int(time.mktime(dtime.timetuple()))
				z=int(datestring[15:])
				if z:
					return dtime+(z*6*6)
				return dtime
			except:
				Log.e("[myTimeFormater] error")
		else:
			Log.e(str(e))
	return 0

def getHumanDate(ctime, what=0):
	current_time = time.localtime(ctime)
	text=""
	if what==1:#Zeit vergangen Stunden und Minuten
		dtime=int(time.time()-ctime)
		text = "%d:%02d" % (int(dtime / (60 * 60)), int((dtime / 60) % 60))
	elif what==2:#Absolut nur Stunden und Minuten
		text = time.strftime('%H:%M', current_time)
	elif what==3:#Zeit vergangen Tage Stunden Minuten
		dtime=int(time.time()-ctime)
		text = "%dd %02d:%02d" % (int(dtime / (60 * 60 * 24)), int((dtime / 60 / 60) % 24), int((dtime / 60) % 60))
	elif what==4:#Sekunden in Minuten
		if gpconfset.geminiGlobal.duration_inMin.getValue():
			text = "%d %s" %(ctime/60,_("min"))#(ctime/60,ctime%60)
		else:
			text = "%d:%02d" %(ctime/60/60,ctime/60%60)
	elif what==5:#kurze Form
		text = time.strftime('%d.%m.%y %H:%M', current_time)
	elif what==6:#Sekunden in Minuten Sekunden
		text = "%d:%02d" %(ctime/60,ctime%60)
	elif what==7:
		if GetLanguage()[0]=="en":
			text = time.strftime('%Y-%m-%d', current_time)
		else:
			text = time.strftime('%d.%m.%Y', current_time)
	else:#Absolut voll
		text = time.strftime('%Y-%m-%d %H:%M:%S', current_time)
	return text
	
def HumanTimeDiffStr(last_time):
	monthStrSmall=(_("Jan"), _("Feb"), _("Mar"), _("Apr"), _("May"), _("Jun"), _("Jul"), _("Aug"), _("Sep"), _("Oct"), _("Nov"), _("Dec"))
	timestr=""
	diff = time.time() - last_time
	if diff>=0:
		if diff<60:
			timestr = _("just now")
		elif diff<3600:
			timestr = _("%d minute(s) ago") %(diff/60)
		elif diff<86400:
			timestr = _("about %d hour(s) ago") %(diff/3600)
		else:#größer wie 1 Tag
			tm = time.localtime(last_time)
			timestr = "%d.%s.%d - %02d:%02d" %(tm.tm_mday, monthStrSmall[tm.tm_mon-1], tm.tm_year, tm.tm_hour, tm.tm_min)
	return timestr

#--------------------------------------------------------------------

#found = IsContentPresent(r"tvg-name=\"(.*?)\"", content)
def IsContentPresent(regex, content, getList=False):
	try:
		if getList:
			return re.findall(re.compile(regex, flags=re.IGNORECASE), content)
		else:
			match = re.search(re.compile(regex, flags=re.IGNORECASE), content)
			return match.group(1) if match else ""
	except Exception as e:
		Log.e(e)
	return None
	
def CreateRealBufferType(filebuffer):
	try:
		if filebuffer.startswith(b'\211PNG\r\n\032\n'):
			return ".png"
		elif filebuffer[6:10] in (b'JFIF', b'Exif'):
			return ".jpg"
		elif filebuffer.startswith(b'RIFF') and filebuffer[8:12] == b'WEBP':
			return ".webp"
	except Exception as e:
		Log.e(e)
	return ""
	
def CreateRealFileType(filename):
	newfilename=""
	if os.path.isfile(filename):
		for ext in (".png",".jpg",".webp"):
			filepath=filename+ext
			if pathExists(filepath):
				return filepath
		#Log.e(filename)
		if pathExists(filename):
			try:
				h = open(filename, 'rb').read(32)
				if h.startswith(b'\211PNG\r\n\032\n'):
					newfilename=filename+".png"
				elif h[6:10] in (b'JFIF', b'Exif'):
					newfilename=filename+".jpg"
				elif h.startswith(b'RIFF') and h[8:12] == b'WEBP':
					newfilename=filename+".webp"
				if newfilename and not pathExists(newfilename):
					copyfile(filename,newfilename)
			except Exception as e:
				Log.e(e)
	return newfilename
	
def getRealPath(path):
	return os.path.realpath(path)
	
def pathRename(old,new):
	try:
		os.rename(old,new)
	except Exception as e:
		Log.e(e)
		return str(e)
	return None
	
def getHostname():
	try:
		return socket.gethostname()
	except:
		return HardwareInfo().get_device_name()
		
def CleanString(data):
	if data:
		return ''.join([s for s in str(data) if s in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_+-'])
	return None
		
def getUrlExtension(url):
	try:
		parsed = urlparse.urlparse(url)
		if parsed and parsed.path:
			return getExtension(parsed.path).lower()
	except Exception as e:
		Log.e(e)
	return ""
	
def getBaseName(path):
	try:
		return os.path.basename(path)
	except Exception as e:
		Log.e(e)
	return path
	
def getFileTime(path):
	try:
		if pathExists(path):
			return int(os.path.getmtime(path))
	except Exception as e:
		Log.e(e)
	return 0

def readjson(jsonstr=None,filename=None):
	try:
		if filename and pathExists(filename):
			jsonstr=open(filename,'r').read()
		if jsonstr:
			return json.loads(jsonstr)
	except Exception as e:
		Log.e(e)
	return None
	
def pathRemove(path):
	try:
		if pathExists(path):
			if os.path.isdir(path):
				return rmtree(path)
			else:
				return os.remove(path)
	except Exception as e:
		Log.e(e)
	return False

def CreateTSName(item, force=False):
	if (gpconfset.geminiGlobal.onlyTitlebyTS.getValue() or force) and item.ext=="ts":
		try:
			mfile = item.fullname.endswith(".ts") and item.fullname + ".meta" or item.fullname + ".ts.meta"
			if pathExists(mfile):
				metafile = open(mfile, "r")
				if metafile:
					sid = metafile.readline()
					title = metafile.readline().rstrip()
					#descr = metafile.readline().rstrip()
					#rest = metafile.read()
					metafile.close()
            
					if len(title):
						return title
		except Exception as e:
			Log.e(e)
		
		match = re.search('(\d\d\d\d\d\d\d\d) (\d\d\d\d) - (\w)',item.name)
		if match and len(match.groups())==3:
			return item.name[16:]
		match = re.search('(\d\d\d\d\d\d\d\d) - (\w)',item.name)
		if match and len(match.groups())==2:
			return item.name[11:]
		
	return item.name
	
def CreateDir(path):
	try:
		if pathExists(path)==False:
			os.makedirs(path)
	except Exception as e:
		Log.e(e)
		return str(e)
	return None
	
def CheckCacheDir():
	if gpconfset.geminiGlobal.cachedir.value != "none":
		CreateDir(gpconfset.geminiGlobal.cachedir.getValue())
		
def GetGeminiCachdir():
	cachedir=gpconfset.geminiGlobal.cachedir.getValue()
	if cachedir=="none":
		cachedir=GEMINICACHEDIR
	return cachedir
	
def MountCommand(device, mountpoint, options=""):
	return commands.getstatusoutput("mount %s '%s' '%s'" %(options, device, mountpoint))
	
def UnMountCommand(mountpoint):
	return commands.getstatusoutput("umount '%s'" %mountpoint)
	
def isMount(path):
	try:
		return os.path.ismount(path)
	except Exception as e:
		Log.e(e)
	return False
	
def getFilesystems():
	fslist=[]
	fslist.append("swap")
	try:
		fsfile = open("/proc/filesystems")
		for x in fsfile.readlines():
			fs = x.strip().split("\t")
			if len(fs) == 1:
				fslist.append(fs[0])
			if len(fs) == 2:
				fslist.append(fs[1])
		fsfile.close()

		#Link mount.exfat ist falsch 
		if pathExists("/usr/sbin/mount.exfat") and pathExists("/sbin/mount.exfat")==False:
			try:
				os.symlink("/usr/sbin/mount.exfat", "/sbin/mount.exfat")
			except Exception as e:
				Log.e(e)
				
		if pathExists("/sbin/mount.ntfs"):
			fslist.append("ntfs")
		if pathExists("/sbin/mount.exfat"):
			fslist.append("exfat")
	except Exception as e:
		Log.e(e)
	return fslist

def ProcessRunning(name, pidfile=False):
	try:
		pids = [pid for pid in os.listdir('/proc') if pid.isdigit()]
		for pid in pids:
			com = open(os.path.join('/proc', pid, 'cmdline'), 'rb').read()
			if name in com:
				if pidfile==False or pathExists(pidfile):#gibt es das entsprechende PID-File
					return True
	except Exception as e:
		Log.e(e)
	return False
	
def SystemD_is_Active(name):
	val=commands.getstatusoutput("systemctl is-active --quiet %s" %name)
	if len(val) and val[0]==0:
		return True
	return False
	
def SystemD_Command(com, name):
	return commands.getstatusoutput("systemctl %s %s" %(com,name))

#----------------------------Bild laden------------------------------------------

def svgResolution(tfile):
	try:
		svg_width=""
		svg_height=""
		node=xml.etree.cElementTree.parse(tfile).getroot()
		if node:
			val = node.attrib.get('width', '')
			for i in val:
				if i.isdigit():
					svg_width += i
				elif i=='.':
					break
			val = node.attrib.get('height', '')
			for i in val:
				if i.isdigit():
					svg_height += i
				elif i=='.':
					break

			return int(svg_width), int(svg_height)
		
	except Exception as e:
		Log.e(e)
	return 0,0

def svgRatio(tfile, size):
	svg_width, svg_height = svgResolution(tfile)
		
	if svg_width > 0 and svg_height > 0:
		if (size.width() / svg_width) < (size.height() / svg_height):
			return eSize(size.width(), svg_height * size.width() / svg_width)
		else:
			return eSize(svg_width * size.height() / svg_height, size.height())	
	return size

def myLoadPixmap(filename, pluginpath, desktop=None, size=None):
	if filename and len(filename):
		picfile=None
		iconpackagepath = getIconPackagepath()

		if filename[0]=="/" and pathExists(filename):
			picfile=filename
		elif pathExists(iconpackagepath + filename):
			picfile=iconpackagepath + filename
		elif pathExists(IMAGES_PATH + filename):
			picfile=IMAGES_PATH + filename
		elif pathExists(pluginpath + filename):
			picfile=pluginpath + filename

		if picfile:
			if size:
				return LoadPixmap(path=picfile, desktop=desktop, cached=False, size=svgRatio(picfile, size))
			return LoadPixmap(path=picfile, desktop=desktop, cached=False)
	return None

def RandomTempFile(stringLength=10):
	letters = string.ascii_lowercase
	name=''.join(random.choice(letters) for i in range(stringLength))
	return "/tmp/"+name

#---------------------------------------Bild-Infos-lesen--------------------------------

def getPicInfoData(item):
	if GCOMM_DEBUG:
		Log.e(item.name)
	try:
		gps_data={}
		exifdata = None
		
		def _convert2Degress(value):
			d = float(value[0][0]) / float(value[0][1])
			m = float(value[1][0]) / float(value[1][1])
			s = float(value[2][0]) / float(value[2][1])
			return d + (m / 60.0) + (s / 3600.0)

		def _ifKeyexist(data, key):
			if key in data:
				return data[key]
			return None
		
		def _getExif(img):
			try:
				return img._getexif()
			except Exception as e:
				Log.w(e)
				return None
		
		if isinstance(item, CFileItem):
			if item.ext=="svg":#python-imaging unterstuetzt nicht SVG
				item.metadata['width'], item.metadata['height'] = svgResolution(item.fullname)
			else:
				img=PILImage.open(item.fullname)
				item.metadata['width'], item.metadata['height'] = img.size
				exifdata = _getExif(img)
		elif isinstance(item, CStreamItem):
			if item.rawdata:#Binar-Daten, z.B. von Airplay
				img=PILImage.open(item.fullname)
				item.metadata['width'], item.metadata['height'] = img.size
				exifdata = _getExif(img)
			elif item.upnpItem:#Upnp
				img=PILImage.open(item.fullname)
				item.metadata['width'], item.metadata['height'] = img.size
				exifdata = _getExif(img)
			elif item.url:#URL
				img=PILImage.open(item.dynPicPath)
				item.metadata['width'], item.metadata['height'] = img.size
				exifdata = _getExif(img)
					
		if exifdata:
			for tag, value in exifdata.items():
				tstr = TAGS.get(tag, tag)
				tagname =str(tstr).lower()
						
				if tagname=="gpsinfo":
					for t in value:
						sub_decoded = GPSTAGS.get(t, t)
						gps_data[sub_decoded] = value[t]
				elif tagname=="make":
					item.metadata['Producer']=str(value)
				elif tagname=="software":
					item.metadata['Software']=str(value)
				elif tagname=="isospeedratings":
					item.metadata['ISO Speed Rating']=str(value)
				elif tagname=="lightsource":
					item.metadata['Light Source']=str(value)
				elif tagname=="orientation":
					item.metadata['Orientation']=int(value)
				elif tagname=="meteringmode":
					item.metadata['Meteringmode']=int(value)
				elif tagname=="flash":
					item.metadata['Flash']=int(value & 7)
				elif tagname=="datetime":
					item.metadata['Date']=str(value)
				elif tagname=="model":
					item.metadata['Model']=str(value)
				elif tagname=="exposureprogram":
					item.metadata['Exposure-Program']=int(value)
							
			if len(gps_data):
				gps_latitude = _ifKeyexist(gps_data, 'GPSLatitude')
				gps_latitude_ref = _ifKeyexist(gps_data, 'GPSLatitudeRef')
				gps_longitude = _ifKeyexist(gps_data, 'GPSLongitude')
				gps_longitude_ref = _ifKeyexist(gps_data, 'GPSLongitudeRef')
						
				if gps_latitude and gps_latitude_ref and gps_longitude and gps_longitude_ref:
					lat = _convert2Degress(gps_latitude)
					if gps_latitude_ref != "N":
						lat = 0 - lat
					lng = _convert2Degress(gps_longitude)
					if gps_longitude_ref != "E":
						lng = 0 - lng
					item.metadata['GPS-Latitude']=str(lat)
					item.metadata['GPS-Longitude']=str(lng)
						
				gps_altitude = _ifKeyexist(gps_data, 'GPSAltitude')
				gps_altitude_ref = _ifKeyexist(gps_data, 'GPSAltitudeRef')
				if gps_altitude and not gps_altitude_ref==None:
					if GCOMM_DEBUG:
						Log.e("%r ref=%r" %(gps_altitude,gps_altitude_ref))
					alt=gps_altitude[0] / gps_altitude[1]
					if gps_altitude_ref!=0:
						alt = 0-alt
					item.metadata['GPS-Altitude']=str(alt)
	except Exception as e:
		Log.e(e)
		
#---------------------------------------Movie-Infos-lesen--------------------------------

def GetMovieGenre(filename):
	try:
		infofile = cutExtension(filename)+".nfo"
		if pathExists(infofile):
			try:
				node=xml.etree.cElementTree.parse(infofile).getroot()
				if node.tag=="movie":
					return str(node.find('genre').text)
			except:
				return None
		infofile = cutExtension(filename)+".info"
		if pathExists(infofile):
			file = open(infofile, 'r')
			lines = file.readlines()
			file.close()
			for x in lines:
				line = x.strip()
				entry=line.split(': ',1)
				if len(entry)==2:
					if entry[0]=="Genre" or entry[0]==_("Genre"):
						return entry[1]
						
		metafile = filename + ".ts.meta"
		if pathExists(metafile):
			file = open(metafile, "r")
			lines = file.readlines()
			file.close()
			if len(lines)>=3:
				return lines[2].rstrip().replace(" ",", ")
	except Exception as e:
		Log.e(e)
	return None

def CheckCoverInMetadata(item):
	try:
		mdata=item.metadata.get('streamdata')
		#Log.e(json.dumps(mdata))
		if mdata:
			for x in mdata:
				if "tags" in x and "index" in x:
					pictyp=None
					
					if x.get('codec_name')=="mjpeg" or x.get('codec_name')=="jpeg" or x.get('codec_name')=="jpg":
						pictyp=".jpg"
					elif x.get('codec_name')=="png":
						pictyp=".png"
						
					if pictyp:
						if item.dynPicPath==None:#Bei Sound Cachefile ermitteln
							md5 = item.getMD5Cache(item.fullname)
							if md5:
								item.dynPicPath = GetGeminiCachdir() + "/sound_" + md5 + pictyp
						
						#Log.e(item.dynPicPath)
						if item.dynPicPath and pathExists(item.dynPicPath)==False:
							Log.i("%s in Stream found" %pictyp)
							cmd = "ffmpeg -v quiet -i \"%s\" -map 0:%d -c copy \"%s\" -y" %(item.fullname, x['index'], GEMINITEMPFILE+pictyp)
							val = commands.getstatusoutput(cmd)
							if val and len(val) and val[0]==0 and pathExists(GEMINITEMPFILE+pictyp):
								sh_move(GEMINITEMPFILE+pictyp, item.dynPicPath)
						break
	except Exception as e:
		Log.e(e)
		
def myXMLprettify(elem):
	rough_string = xml.etree.ElementTree.tostring(elem, 'utf-8')
	reparsed = minidom.parseString(rough_string)
	return reparsed.toprettyxml(indent="  ")
	
def checkFlagIcons(ditem,name):
	flag=None
	if name.lower().startswith("german"):
		flag="de"
	elif name.lower().startswith("france"):
		flag="fr"
	elif name.lower().startswith("poland"):
		flag="pl"
	elif name.lower().startswith("spain"):
		flag="es"
	elif name.lower().startswith("italy"):
		flag="it"
	elif name.lower().startswith("portugal"):
		flag="pt"
	elif name.lower().startswith("romania"):
		flag="ro"
	elif name.lower().startswith("russia"):
		flag="ru"
	elif name.lower().startswith("turkey"):
		flag="tr"
	elif name.lower().startswith("united king"):
		flag="uk"
	elif name.lower().startswith("latin"):
		flag="lv"
	elif name.lower().startswith("netherland"):
		flag="nl"
	elif name.lower().startswith("hungary"):
		flag="hu"
	elif name.lower().startswith("bulgaria"):
		flag="bg"
	elif name.lower().startswith("albania"):
		flag="al"
	
	if flag:
		folder=GCOMM_IMAGES+"/flags/"
		flagfile="%s%s.svg" %(folder,flag)
		if pathExists(flagfile):
			if ditem:
				ditem.staticPic=flag+".svg"
				ditem.staticPicFolder=folder
			else:
				return flagfile
		else:
			folder="/usr/share/enigma2/countries/"
			flagfile="%s%s.svg" %(folder,flag)
			if pathExists(flagfile):
				if ditem:
					ditem.staticPic=flag+".svg"
					ditem.staticPicFolder=folder
				return flagfile
	else:
		if ditem:
			ditem.staticPic="folder_local.svg"
			ditem.staticPicFolder=GCOMM_IMAGES
	return None

def CreateNfoFile(path,item):
	try:
		top = xml.etree.ElementTree.Element('movie')
		if "Title" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'title').text=item.metadata["Title"]
		if "Description" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'plot').text=item.metadata["Description"]
		if "Date" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'capturedate').text=item.metadata["Date"]
			xml.etree.ElementTree.SubElement(top, 'year').text=item.metadata["Date"]
		if "Genre" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'genre').text=item.metadata["Genre"]
		if "Country" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'country').text=item.metadata["Country"]
		if "Rating" in item.metadata:
			xml.etree.ElementTree.SubElement(top, 'userrating').text=item.metadata["Rating"]
			ratings = xml.etree.ElementTree.SubElement(top, 'ratings')
			rating = xml.etree.ElementTree.SubElement(ratings, 'rating', name='imdb', max="10", default="true")
			xml.etree.ElementTree.SubElement(rating,'value').text=item.metadata["Rating"]
			#SubElement(rating,'votes')
		
		with open(path, 'w') as cfile:
			cfile.write(myXMLprettify(top))
	except Exception as e:
		Log.e(e)
		
def GetMovieNfoFile(path,item):
	try:
		node=xml.etree.cElementTree.parse(path).getroot()
		def _checkValue(what):
			try:
				return node.find(what).text
			except:
				return None
		if node.tag=="movie":
			title = _checkValue('title')
			plot = _checkValue('plot')
			country = _checkValue('country')
			genre = _checkValue('genre')
			capturedate = _checkValue('capturedate')
			try:
				rating = node.find('ratings').find('rating').find('value').text
			except:
				rating = None
			if item:
				if title:
					item.metadata["Title"] = str(title)
				if plot:
					item.metadata["Description"] = str(plot)
				if country:
					item.metadata["Country"] = str(country)
				if genre:
					item.metadata["Genre"] = str(genre)
				if capturedate:
					item.metadata["Date"] = str(capturedate)
				if rating:
					item.metadata["Rating"] = str(rating)
	except Exception as e:
		Log.e(e)

def GetMovieInfoFile(path,item):
	try:
		file = open(path, 'r')
		lines = file.readlines()
		file.close()
		for x in lines:
			line = x.strip()
			entry=line.split(': ',1)
			if len(entry)==2:
				if entry[0]=="Description" or entry[0]==_("Description"):
					item.metadata["Description"] = entry[1]
				elif entry[0]=="Rating" or entry[0]==_("Rating"):
					item.metadata["Rating"] = entry[1]
				elif entry[0]=="Country" or entry[0]==_("Country"):
					item.metadata["Country"] = entry[1]
				elif entry[0]=="Genre" or entry[0]==_("Genre"):
					item.metadata["Genre"] = entry[1]
				elif entry[0]=="Date" or entry[0]==_("Date"):
					item.metadata["Date"] = entry[1]
				elif entry[0]=="Title" or entry[0]==_("Title"):
					item.metadata["Title"] = entry[1]
	except Exception as e:
		Log.e(e)

def GetMovieMetaFile(path,item):
	try:
		file = open(path, "r")
		lines = file.readlines()
		file.close()
		if len(lines)>=3:
			item.metadata["Genre"] = lines[2].rstrip().replace(" ",", ")
		if len(lines)>=5:
			item.metadata["FSK"] = lines[4].rstrip()
			
	except Exception as e:
		Log.e(e)
		
def GetMovieTxtFile(path,item):
	try:
		file = open(path, 'r')
		lines = file.readlines()
		file.close()
		for x in lines:
			line = x.strip()
			entry=line.split('=',1)
			if len(entry)==2:
				if entry[0]=="title":
					item.metadata["Title"] = entry[1]
				if entry[0]=="long-description":
					item.metadata["Description"] = entry[1]
				if entry[0]=="duration":
					item.metadata['Length']=int(entry[1])
					item.metadata['Seconds']=item.metadata['Length']
					item.metadata['Duration']=getHumanDate(item.metadata['Length'],4)
	except Exception as e:
		Log.e(e)
		
def GetMovieCutFile(item):
	cut = CutList(item.fullname+ ".cuts")
	if cut:
		item.metadata['LastPlayed']=cut.getCutListLast()
		item.metadata['LastSeen']=cut.getCutListMTime()
		if 'Length' not in item.metadata:
			item.metadata['Length']=cut.getCutListLength()
			item.metadata['Duration']=getHumanDate(item.metadata['Length'],4)
			del cut

def getMovieSoundInfoData(item, read_help_files=True, use_ffmpeg=True):
	#Log.e("read_help_files=%r use_ffmpeg=%r name=%s"%(read_help_files, use_ffmpeg, item.fullname))
	soundInfofile=None
	try:
		def _getDuration(data):
			item.metadata['Seconds']=int(float(data))
			item.metadata['Length']=int(float(data))
			item.metadata['Duration']=getHumanDate(item.metadata['Length'],4)
				
		def _getBitrate(data):
			if int(data)>1024:
				item.metadata['Bitrate']="%d kBit/s" % (int(data)/1024)
		
		def _getTags(data):
			if data:
				a = data.get('artist') or data.get('ARTIST') or data.get('Artist') 
				if a:
					item.metadata['Artist']=str(a)
				a = data.get('title') or data.get('TITLE') or data.get('Title')
				if a:
					item.metadata['Title']=str(a)
				a = data.get('genre') or data.get('GENRE') or data.get('Genre')
				if a:
					item.metadata['Genre']=str(a)
				a = data.get('album') or data.get('ALBUM') or data.get('Album')
				if a:
					item.metadata['Album']=str(a)
				a = data.get('date') or data.get('DATE') or data.get('Date')
				if a:
					item.metadata['Date']=str(a)
				a = data.get('description') or data.get('DESCRIPTION') or data.get('Description')
				if a:
					item.metadata['Description']=str(a)
				a = data.get('date_release') or data.get('DATE_RELEASE') 
				if a:
					item.metadata['Date']=str(a)

				try:
					if soundInfofile and pathExists(soundInfofile)==False:
						if 'Artist' in item.metadata or 'Album' in item.metadata:
							with open(soundInfofile, "wb") as f:
								f.write(json.dumps(item.metadata, ensure_ascii=False, encoding='utf8'))
				except Exception as e:
					Log.e(e)
				
		item.metadata["Title"]=cutExtension(item.name)
		#Info oder TXT Datei lesen
		if item.mediatype=="music" and read_help_files:
			soundInfofile=GetGeminiCachdir() + "/sound_" + item.getMD5Cache(item.fullname) + ".info"
			if pathExists(soundInfofile):
				_getTags(readjson(filename=soundInfofile))
			else:
				use_ffmpeg=True
				
			if not item.dynPicPath:
				md5 = item.getMD5Cache(item.fullname)
				if md5:
					jpgCache=GetGeminiCachdir() + "/sound_" + md5 + ".jpg"
					if pathExists(jpgCache):
						item.dynPicPath=jpgCache
					else:
						pngCache=GetGeminiCachdir() + "/sound_" + md5 + ".png"
						if pathExists(pngCache):
							item.dynPicPath=pngCache
			if not item.dynPicPath:
				use_ffmpeg=True
				
		elif (item.mediatype=="movie" or item.mediatype=="iso") and read_help_files:
			switchNFO=gpconfset.geminiGlobal.removeInfoFile.getValue()
			#Suche Cut-Datei
			GetMovieCutFile(item)
			#Suche EIT-Datei
			eitFile = cutExtension(item.fullname)+".eit"
			if pathExists(eitFile):
				from readTSFiles import EitList
				eit = EitList(eitFile)
				if eit:
					item.metadata['EitFile']=True
					item.metadata['Description']=eit.getEitDescription()
					item.metadata['Title']=eit.getEitName()
					del eit
			
			#Suche in NFO-Datei
			infofile = cutExtension(item.fullname)+".info"
			nfofile = cutExtension(item.fullname)+".nfo"
			if pathExists(nfofile):
				GetMovieNfoFile(nfofile,item)
				if switchNFO:
					pathRemove(infofile)
			else:
				#Suche in Info-Datei
				if pathExists(infofile):
					GetMovieInfoFile(infofile,item)
				else:
					#Suche in Txt-Datei
					txtfile = cutExtension(item.fullname)+".txt"
					if pathExists(txtfile):
						GetMovieTxtFile(txtfile,item)
					#Suche in Meta-Datei
					if item.metadata.get('Genre')==None:
						metafile = item.fullname + ".ts.meta"
						if pathExists(metafile):
							GetMovieMetaFile(metafile,item)
							
				#Save in NFO
				if item.metadata.get('Description') and item.metadata.get('Title'):
					CreateNfoFile(nfofile,item)
			#Info-File loeschen
			if switchNFO and pathExists(nfofile):
				pathRemove(infofile)
		
		if use_ffmpeg:#Metadaten mit ffprobe holen für Sound und Filme
			item.StreamsReaded=True
			if item.mediatype=="movie" or item.mediatype=="iso" or item.mediatype=="music":
				val = commands.getstatusoutput("ffprobe -v quiet -print_format json -show_format -show_chapters -show_streams -show_entries stream_tags=language \"%s\"" %item.fullname)
			else:
				if isinstance(item, CStreamItem):
					val = commands.getstatusoutput("ffprobe -v quiet -print_format json -show_format -show_streams -show_entries stream_tags=language \"%s\"" %item.url)
				else:
					val = commands.getstatusoutput("ffprobe -v quiet -print_format json -show_format \"%s\"" %item.fullname)
			if val and len(val) and val[0]==0:
				jdata = readjson(val[1])
				#Log.e(json.dumps(jdata))
				if jdata:
					formats=jdata.get('format')
					if formats:
						a = formats.get('duration')
						if a:
							_getDuration(a)
						a = formats.get('bit_rate')
						if a:
							_getBitrate(a)
						a = formats.get('tags')
						if a:
							_getTags(a)
						a = formats.get('format_long_name')
						if a:
							item.metadata['Format']=str(a)
					item.metadata['Chapters']=jdata.get('chapters')
					item.metadata['streamdata']=jdata.get('streams')
					#if streams and len(streams):
					#	a = streams[0].get('duration')
					#	if a:
					#		_getDuration(a)
					#	a = streams[0].get('bit_rate')
					#	if a:
					#		_getBitrate(a)
					#	#bei ogg sind die tags im streams
					#	a = streams[0].get('tags')
					#	if a:
					#		_getTags(a)
					#	a = streams[0].get('width')
					#	if a:
					#		item.metadata['Width']=int(a)
					#	a = streams[0].get('height')
					#	if a:
					#		item.metadata['Height']=int(a)
					#	item.metadata['streamdata']=streams

				if item.dynPicPath==None or pathExists(item.dynPicPath)==False:#Bilder in den Streamdaten suchen
					CheckCoverInMetadata(item)
			
			if isinstance(item, CFileItem):
				SearchFolderPics(item)

	except Exception as e:
		Log.e(e)

#------------------------Sender zu Bouquet----------------------------

def getBouquetList(getTV=False,getRadio=False,getAll=False):
	from enigma import eServiceCenter
	from Screens.ChannelSelection import service_types_tv, service_types_radio

	bouquets = []
	serviceHandler = eServiceCenter.getInstance()
	if config.usage.multibouquet.value:
		#TV
		if getTV:
			list = serviceHandler.list(eServiceReference('1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "bouquets.tv" ORDER BY bouquet'))
			if list:
				while True:
					s = list.getNext()
					if not s.valid():
						break
					if s.flags & eServiceReference.isDirectory:
						info = serviceHandler.info(s)
						if info:
							bouquets.append((info.getName(s), s))
		if getTV and getRadio and len(bouquets):
			bouquets.append((_("Radio Bouquet"), "----"))
			
		#Radio
		if getRadio:
			list = serviceHandler.list(eServiceReference('1:7:1:0:0:0:0:0:0:0:FROM BOUQUET "bouquets.radio" ORDER BY bouquet'))
			if list:
				while True:
					s = list.getNext()
					if not s.valid():
						break
					if s.flags & eServiceReference.isDirectory:
						info = serviceHandler.info(s)
						if info:
							bouquets.append((info.getName(s), s))
	else:
		#TV
		if getTV:
			bouquet_tv = eServiceReference('%s FROM BOUQUET "userbouquet.favourites.tv" ORDER BY bouquet' %(service_types_tv))
			info = serviceHandler.info(bouquet_tv)
			if info:
				bouquets.append((info.getName(bouquet_tv), bouquet_tv))
		#Radio
		if getRadio:
			bouquet_radio = eServiceReference('%s FROM BOUQUET "userbouquet.favourites.radio" ORDER BY bouquet' %(service_types_radio))
			info = serviceHandler.info(bouquet_radio)
			if info:
				bouquets.append((info.getName(bouquet_radio), bouquet_radio))
	
	if getAll:
		if getTV:
			bouquets.append((_("All"),eServiceReference('%s ORDER BY name'%(service_types_tv))))
		if getTV and getRadio and len(bouquets):
			bouquets.append((_("Radio Bouquet"), "----"))
		if getRadio:
			bouquets.append((_("All"),eServiceReference('%s ORDER BY name'%(service_types_radio))))

	return bouquets

def getChannelListfromBouquet(bouquet,addProvider=False):
	from enigma import eServiceCenter, iServiceInformation
	from ServiceReference import ServiceReference
	channelist=[]
	serviceHandler = eServiceCenter.getInstance()
	servicelist = bouquet and serviceHandler.list(bouquet)
	if servicelist:
		for service in servicelist.getContent('R', True):
			playable = not (service.flags & (eServiceReference.isDirectory|eServiceReference.isMarker))
			if playable:
				text=ServiceReference(service).getServiceName()
				if addProvider:
					info=ServiceReference(service).info()
					if info:
						text+=" (%s)" %info.getInfoString(service,iServiceInformation.sProvider)
				channelist.append((text,service))
	return channelist

def getEnigma2EPGfromEpgRef(epgref,nownext=0):
	if GCOMM_DEBUG:
		Log.e(epgref)
	EventDesc=""
	EventName=""
	EventStart=""
	EventEnd=""
	EventID=0
	event = eEPGCache.getInstance().lookupEventTime(eServiceReference(epgref), -1, nownext)
	if event:
		length_sec=event.getDuration()
		starttime=event.getBeginTime()
		endtime=starttime + length_sec
		EventID=event.getEventId()
		EventDesc=str(event.getExtendedDescription())
		EventName=str(event.getEventName())
		EventStart = datetime.datetime.fromtimestamp(starttime).strftime('%H:%M')
		EventEnd = datetime.datetime.fromtimestamp(endtime).strftime('%H:%M')

	#epglist=eEPGCache.getInstance().lookupEvent(["IBDCTSERN" , (epgref, 0, -1, -1)])
	return EventID,EventName,EventDesc,EventStart,EventEnd

def getTVGID2Service(tvgID, Servicetyp=eServiceReference.idURI, data2=0, asPicon=False):
	channelID = str(int(hashlib.sha1(tvgID.encode("utf-8")).hexdigest(), 16) % (10 ** 12))
	sid=channelID[0:2]
	tsid=channelID[2:4]
	onid=channelID[4:6]
	dvbnamespace=channelID[6:]
	if asPicon:
		return "1_0_%d_%d_%d_%d_%d_0_0_0" %(data2, int(sid), int(tsid), int(onid), int(dvbnamespace))
	return "%d:0:%d:%d:%d:%d:%d:0:0:0" %(int(Servicetyp), data2, int(sid), int(tsid), int(onid), int(dvbnamespace))
	
def CreateNeutralRef(ref):
	try:
		channelname=""
		x = ref.split(':')
		if len(x)<10:
			x = ref.split('_')
		if len(x)>=12:
			channelname=x[10:]
		if len(x)<10:
			return "",""
		x[0]='1'
		x[1]='0' #replace flags field
		#Log.e(x[:10])
		return '_'.join(x[:10]).strip('_'), channelname
	except Exception as e:
		Log.e(e)
	return "",""
	
#-------------------------Thread------------------------

class ThreadItem:
	def __init__(self, kwargs = None, callback = None, function = None):
		self.kwargs = kwargs
		self.callback = callback
		self.function = function

class ThreadQueue:
	def __init__(self):
		self.__queue = deque()
		self.__lock = Lock()

	def empty(self):
		return not self.__queue

	def push(self, val):
		lock = self.__lock
		lock.acquire()
		self.__queue.append(val)
		lock.release()

	def pop(self):
		lock = self.__lock
		lock.acquire()
		if self.__queue:
			ret = self.__queue.popleft()
		else:
			ret = None
		lock.release()
		return ret

class GCommThread(Thread):
	def __init__(self):
		Thread.__init__(self)
		if GCOMM_DEBUG:
			Log.e("startet")
		self.__running=False
		self.__killThread=False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump_recv_msg_conn = self.__pump.recv_msg.connect(self.__startCallbackEvent)
		self.__LastUriServer=""
		self.__session=None

	#---------------callbacks-------------------------------------

	def __startCallbackEvent(self,msg):
		item = self.__messages.pop()
		if item and item[0]:
			try:
				item[0](item[1])
			except Exception as e:
				Log.e(e)
	#--------------------------------------------------------------

	def stopThread(self):
		self.__killThread=True
		if GCOMM_DEBUG:
			Log.e("stopped")

	def getRunning(self):
		return self.__running

	def add(self, item):
		self.__queue.push(item)
		if self.getRunning()==False:
			self.__running = True
			self.start()

	def stop(self):
		Log.i("stop")
		self.__running = False
		self.__queue = ThreadQueue()
		
	def run(self):
		while not self.__queue.empty():
			if not self.__running:
				break
			if self.__killThread:
				break

			item = self.__queue.pop()
			if GCOMM_DEBUG:
				Log.e("GCommThread " + str(item.function))
			try:
				self.__messages.push((item.callback, item.function(self.__pump, self.__messages, item)))
			except Exception as e:
				Log.e(e)

			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)
		
		#Log.e("is emty, done")

		if self.__killThread==False:
			Thread.__init__(self)

#----------------------------------------------

	def getLastUriServer(self):
		return self.__LastUriServer
		
	def setLastUriServer(self,server):
		self.__LastUriServer=server
			
gcommthread = GCommThread()

#---------------------------------------------------------------------------------------

class GcommEvent(object):
	def __init__(self):
		self.__globalEvent=[]
		
	def startEvents(self, what, data):
		retdata=None
		for callback in self.__globalEvent:
			try:
				if callback[0] == what:
					if callable(callback[1]):
						retdata=callback[1](what, data)
			except Exception as e:
				Log.e(e)
				self.removeCallback(callback)
		return retdata
				
	def addCallback(self,callback):
		self.__globalEvent.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__globalEvent.remove(callback)
		except Exception as e:
			Log.e(e)

gcommevent = GcommEvent()

#----------------------------für-Setups-----------------

class DisplaySetup(object):
	# for summary:
	def changedEntry(self):
		for x in self.onChangedEntry:
			x()

	def getCurrentEntry(self):
		return self["config"].getCurrent()[0]

	def getCurrentValue(self):
		return str(self["config"].getCurrent()[1].getText())

	def createSummary(self):
		from Screens.Setup import SetupSummary
		return SetupSummary

