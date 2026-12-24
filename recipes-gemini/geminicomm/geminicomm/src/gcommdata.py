# -*- coding: utf-8 -*-
from Plugins.GP5.geminilocale.gLocale import _
from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN
from Components.Network import iNetworkInfo
from Components.config import config
from Plugins.GP5.geminilocale.gLocale import Log

GEMINICACHEDIR = "/tmp/.cache/gemini"
GEMINITEMPFILE = GEMINICACHEDIR + "/.geminitempfile"
GCOMM_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminicomm/")
GCOMM_IMAGES = GCOMM_PATH + "images/"
IMAGES_PATH = resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml","/images/"))
COVERFILES=("cover.jpg","cover.png","Cover.jpg","folder.jpg","Folder.jpg", "front.jpg", "folder.png")
GEMINIMOUNTDIR="/media/geminimp"
MAXPICTURESIZE=200000
GCOMM_NOTIFICATIONID = 'gCommID'
#Dreamnetcast
NETCASTSERVER={}
SIGNATURELIST={}
NETCASTFAVORITELIST=[]

import sys, os, hashlib, datetime, time

PYTHONVERS = sys.version_info.major
if PYTHONVERS==3:
	import subprocess
else:
	import commands

def pathExists(path):
	try:
		return os.path.exists(path)
	except Exception as e:
		Log.e(e)
	return False
	
def getDirName(path):
	try:
		return os.path.dirname(path)
	except Exception as e:
		Log.e(e)
	return path

def cutExtension(path):
	try:
		return os.path.splitext(path)[0]
	except Exception as e:
		Log.e(e)
	return path

def getExtension(path):
	try:
		return os.path.splitext(path)[1]
	except Exception as e:
		Log.e(e)
	return path

def getFileSize(path):
	try:
		return os.path.getsize(path)
	except:
		pass
	return 0

def getFSsize(path):
	try:
		space_st = os.statvfs(path)

		avail = space_st.f_frsize * space_st.f_bavail
		capa = space_st.f_frsize * space_st.f_blocks
		used = space_st.f_frsize * (space_st.f_blocks - space_st.f_bfree)
		return capa, avail, used
	except Exception as e:
		Log.e(e)
	return 0,0,0
	
def CreateMD5(path=None,md5str=None,limit=10000):
	try:
		m = hashlib.md5()
		if md5str:
			m.update(md5str)
			return m.hexdigest()
		if path:
			with open(path, 'rb') as afile:
				buf = afile.read(limit)
				if buf:
					m.update(buf)
					return m.hexdigest()
	except Exception as e:
		Log.e(e)
	return None

def SearchFolderPics(item):
	dirname=None
	if isinstance(item,CDirItem):
		dirname=item.fullname
	elif isinstance(item,CFileItem):
		dirname=getDirName(item.fullname)


	if dirname:
		dirsplit=dirname.split("/")
		if dirsplit and len(dirsplit)==2:#Auf Root Ebene nicht in sub suchen
			return
		for f in COVERFILES:
			tfolder=dirname+"/"+f
			if pathExists(tfolder):
				item.dynPicPath=tfolder
				break
				
def GetMyMac():
	deviceid="00:09:34:FF:FF:FF"
	devs = iNetworkInfo.getConfiguredInterfaces()
	for key in devs.keys():
		iface = devs[key]
		deviceid = iface.getEthernet().getMacAddress()
		break
	return deviceid
	
def GetMyIp(cut=0):
	devs = iNetworkInfo.getConfiguredInterfaces()
	if iNetworkInfo.isConnected():
		for key in devs.keys():
			iface = devs[key]
			if cut:
				val = iface.ipv4.address.split('.')
				if len(val)==4:
					if cut==1:
						return "%s.%s.%s" %(val[0],val[1],val[2])
					if cut==2:
						return "%s.%s" %(val[0],val[1])
			else:
				return iface.ipv4.address
	return "None"
#-----------------------------------------------------------------------------

EXTENSIONS = {
		".m4a": "music",
		".mp2": "music",
		".mp3": "music",
		".wav": "music",
		".wma": "music",
		".ogg": "music",
		".flac": "music",
		".aac": "music",
		".mka": "music",

		".jpg": "picture",
		".jpeg": "picture",
		".png": "picture",
#		".bmp": "picture",
		".gif": "picture",
		".svg": "picture",
		".webp": "picture",
#		".tif": "picture",

		".ts": "movie",
		".avi": "movie",
		".divx": "movie",
		".m4v": "movie",
		".mpg": "movie",
		".mpeg": "movie",
		".mkv": "movie",
		".mp4": "movie",
		".mov": "movie",
		".m2ts": "movie",
		".mts": "movie",
		".flv": "movie",
		".wmv": "movie",
		".vb8": "movie",
		".webm": "movie",
		".mjpeg": "movie",
		".vob": "movie",
		
		".txt": "txt",
		".log": "txt",
		".conf": "txt",
		".info": "txt",
		".nfo": "txt",
		".cfg": "txt",
		".bat": "txt",
		".xml": "txt",
		".json": "txt",
		
		".py": "pythonscript",
		".sh": "shellscript",
		
		".gz": "package",
		".bz2": "package",
		".zip": "package",
		".rar": "package",
		".tgz": "package",
		".lzma": "package",
		".xz": "package",
		
		".m3u8": "playlist",
		".m3u": "playlist",
		".pls": "playlist",
		
		".url": "url",
		".html": "url",
		
		".deb": "debpackage",
		".pdf": "pdf",
		".kml": "kml",
		".iso": "iso",
		".mvi": "mvi",
		".img": "package"
	}
	
class CNextItem(object):
	def __init__(self):
		self.ID = ""
		self.staticPic="gonext.svg"
		self.staticPicFolder=None
		self.name=_("Load more")
		self.simpleSort=1000
		self.metadata={}
		self.parentItem=None
		self.fullname=""

class CBackItem(object):
	def __init__(self,path=None,parent=None):
		self.parentDir=None
		self.parentID=parent
		self.staticPic="goup.svg"
		self.staticPicFolder=None
		self.name=_("Parent Directory")
		self.marked=False
		self.islink=False
		self.capacity=0
		self.fullname=""
		self.sortPara=0
		self.simpleSort=0
		self.size=None
		self.date=None
		self.metadata={}
		if path:
			self.parentDir=os.path.dirname(path)
			self.fullname=path+"/.."
			self.currPath=path
			self.capacity,self.available,self.used = getFSsize(path)
		
class CSubStreams(object):
	def __init__(self, ID=0):
		self.id = ID
		self.info = None
		self.language = ""
		self.hoster = ""
		self.codec = ""
		self.selected=False
		self.url=None
		self.hlsurl=None
		#Wenn die URL nochmal verändert werden muss.
		self.proxyurl=None
		self.proxyfunc=None
		self.useragent=None
		self.validtime=0
		self.headers=None

		self.typ = None
		self.bitrate=0
		self.samplerate=0
		self.quality=""
		self.audioChannels=0#Stereo oder Mono
		self.height=0
		self.width=0
		self.fps=0
		self.resolution=""
		self.priority=1
		
	def __lt__(self, other):
		return self.priority > other.priority
		
	def Description(self):
		text="%s %02d " %(("* " if (self.selected) else ""),self.id+1)
		text+=self.quality if self.quality!="" else ""
		text+=" - " + self.hoster if self.hoster!="" else ""
		text+=" - " + self.codec if self.codec!="" else ""
		text+=" - "+self.language if self.language!="" else ""
		text+=" (%dx%d)" %(self.width, self.height) if self.width and self.height else ""
		return text

class CStreamItem(object):
	def __init__(self):
		#Bild
		self.staticPic=None
		self.staticPicFolder=None
		self.staticCover="no_picture.svg"

		self.dynPicUrl=None
		self.dynPicPath=None#Pfad für Download
		self.dynCutPath=None#Pfad für CutFile
		self.widget_name=None
		#-----------
		self.PicLoaded=False
		self.InfoLoaded=False
		self.EPGLoaded=False
		self.StreamsReaded=False
		#-----------
		self.name=""
		self.rawdata=None#pure Daten oder z.B. für ID
		self.url=None
		self.ext=""
		self.fullname=""
		self.size=None
		self.date=None
		self.upnpItem=None
		self.parentID=None
		self.ID=None
		self.EnigmaService=None
		self.mediatype=None
		self.metadata={}
		self.MD5Cache=None
		#Sortierung
		self.sortPara=0
		self.simpleSort=2
		#Streams
		self.AudioStreams=[]
		self.VideoStreams=[]
		self.SubTextStreams=[]
		self.LicensStreams=[]
		
	def __lt__(self, other, reverse=False):
		if reverse:
			return self.sortPara > other.sortPara
		return self.sortPara < other.sortPara
		
	def getMD5Cache(self,text):
		if not self.MD5Cache:
			self.MD5Cache=CreateMD5(md5str=text)
		return self.MD5Cache

class CFileItem(object):
	def __init__(self,full_name,name,badlink=False):
		self.staticPic="unknown.svg"
		self.staticPicFolder=None
		self.staticCover="no_picture.svg"

		self.dynPicPath=None
		self.dynPicUrl=None
		self.dynCutPath=None
		self.name=name
		self.fullname=full_name
		self.badlink=badlink
		if self.badlink:
			self.size=0
			self.date=0
			self.islink=True
		else:
			self.size=os.path.getsize(self.fullname)
			self.date = int(os.path.getmtime(full_name))
			self.islink=os.path.islink(full_name)
		self.marked=False
		self.mediatype=None
		self.metadata={}
		self.ext=""
		self.StreamsReaded=False
		self.PicLoaded=False
		self.CreateCacheFile=False#Für Thumbnail
		self.MD5Cache=None
		self.widget_name=None
		self.simpleSort=2
		#Streams
		self.AudioStreams=[]
		self.VideoStreams=[]
		self.SubTextStreams=[]
	
	def setMediaType(self, mediatype, staticPicPath=None):
		self.mediatype=mediatype
		self.staticPic=mediatype+".svg"
		if staticPicPath:
			self.staticPicFolder=staticPicPath
		if mediatype=="movie" or mediatype=="iso":
			self.dynPicPath=cutExtension(self.fullname)+".jpg"
			self.staticCover="no_cover.svg"
			self.dynCutPath=self.fullname+ ".cuts"
		elif mediatype=="picture":
			self.dynPicPath=self.fullname
			
	def getMD5Cache(self,filename):
		if not self.MD5Cache:
			self.MD5Cache=CreateMD5(filename)
		return self.MD5Cache

class CDirItem(object):
	def __init__(self,full_name=None,name=None):
		self.staticPic="folder.svg"
		self.staticPicFolder=None
		self.staticCover="no_picture.svg"
		
		self.name=name
		self.fullname=full_name
		self.size=0
		self.date=0
		self.start=0
		self.marked=False
		self.islink=False
		self.ID=None
		self.upnpItem=None
		self.metadata={}
		#Dynamisches Bild
		self.dynPicUrl=None
		self.dynPicPath=None
		
		self.PicLoaded=False
		self.InfoLoaded=False
		
		self.CreateCacheFile=False
		self.MD5Cache=None
		self.simpleSort=1
		self.sortPara=0
		self.useCache=False
		#self.useCached=False
		if self.fullname:
			self.islink=os.path.islink(full_name)
			self.date = int(os.path.getmtime(full_name))
			SearchFolderPics(self)

	def __lt__(self, other, reverse=False):
		if reverse:
			return self.sortPara > other.sortPara
		return self.sortPara < other.sortPara
			
	def getMD5Cache(self,filename):
		if not self.MD5Cache:
			self.MD5Cache=CreateMD5(filename)
		return self.MD5Cache
