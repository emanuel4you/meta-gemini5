# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _

from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, crawlDirectory
from Plugins.GP5.geminilocale.gLocale import Log
from Tools.BoundFunction import boundFunction

import gzip, base64, subprocess, pickle

GNETCASTDEBUG=0

GNETCAST_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/gemininetcast/")
GNETCAST_IMAGES= GNETCAST_PATH + "images/"
NETCASTPLAYLISTFOLDER="/data/Netcast"
EXTRALIBPATH="/usr/lib/enigma2/python/Plugins/GP5/lib/"
GNETCAST_PICONPOOL="/data/piconpool/netcastpicon"

try:
	from urllib3.exceptions import InsecureRequestWarning
	#requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
	requests.packages.urllib3.disable_warnings()
except:
	pass

#-------------------------------DVB-Online-EPG-Zuweisung------------------

_DVBCHANNEL_TVGID={}
_DVBCHANNEL_FILE="/etc/enigma2/netcast_dvb2tvgid.json"

def WriteDVB2TVGid():
	try:
		with open(_DVBCHANNEL_FILE, 'w') as cfile:
			cfile.write(json.dumps(_DVBCHANNEL_TVGID))
	except Exception as e:
		Log.e(e)

def ReadDVB2TVGid():
	jdata=readjson(filename=_DVBCHANNEL_FILE)
	if jdata:
		_DVBCHANNEL_TVGID.update(jdata)
		
def ClearDVB2TVGid():
	_DVBCHANNEL_TVGID.clear()
	if GNETCASTDEBUG:
		Log.e("clear DVB2TVGid")
		
def GetDVB2TVGid(tvgid):
	if tvgid in _DVBCHANNEL_TVGID:
		ref=_DVBCHANNEL_TVGID[tvgid]
		if GNETCASTDEBUG:
			Log.e("get ref=%s tvgid=%s" %(ref,tvgid))
		return ref
	return None
	
def SetDVB2TVGid(ref,tvgid):
	_DVBCHANNEL_TVGID[tvgid]=ref
	if GNETCASTDEBUG:
		Log.e("set ref=%s tvgid=%s" %(ref,tvgid))


#-------------------------------Streamzuweisung------------------

_STREAMREFTYPE={}
_STREAMREFFILE="/etc/enigma2/netcast_streamreftype.json"

def SetServicetype(ref,typ):
	if ref!="1_0_0_0_0_0_0_0_0_0":
		_STREAMREFTYPE[ref]=typ
		if GNETCASTDEBUG:
			Log.e("set ref=%s type=%d" %(ref,typ))
	
def GetServicetype(ref):
	if ref in _STREAMREFTYPE:
		typ=_STREAMREFTYPE[ref]
		if GNETCASTDEBUG:
			Log.e("get ref=%s type=%d" %(ref,typ))
		return typ
	return None
	
def ClearServicetype():
	_STREAMREFTYPE.clear()
	if GNETCASTDEBUG:
		Log.e("clear Servicetype")

def WriteServicetype():
	try:
		with open(_STREAMREFFILE, 'w') as cfile:
			cfile.write(json.dumps(_STREAMREFTYPE))
	except Exception as e:
		Log.e(e)

def ReadServicetype():
	jdata=readjson(filename=_STREAMREFFILE)
	if jdata:
		_STREAMREFTYPE.update(jdata)

#-----------------------------------------------------------------

def RemoveCacheFiles():
	try:
		pathRemove(GNETCAST_PICONPOOL)
		CreateDir(GNETCAST_PICONPOOL)
	except Exception as e:
		Log.e(e)
	
def simplePlaylistParse(pump, messages, item):
	streamlist=[]
	GroupTitleFound=False
	from Plugins.GP5.geminicomm.gcommplaylist import PlayListParser
	mainitem=item.kwargs.get("item")
	onlymediatype=None
	Log.e(mainitem.mediatype)
	if mainitem.mediatype and mainitem.mediatype=="playlist_live":
		onlymediatype="videobroadcast_live"
	if mainitem.mediatype and mainitem.mediatype=="playlist_vod":
		onlymediatype="videobroadcast_vod"
	
	streamlist, GroupTitleFound = PlayListParser(CreateFileToBytes(mainitem.fullname),mainitem,onlymediatype)
	Log.i("Streams=%d GroupTitle=%r" %(len(streamlist),GroupTitleFound))
	return item.kwargs,(streamlist,GroupTitleFound)

#---------------------------Rec-----------------------

def StartRipper(cmd):
	try:
		systemdunit="gstreamripper.service"
		with open("/lib/systemd/system/"+systemdunit, 'w') as cfile:
			cfile.write("[Unit]\nDescription=Gemini\n\n")
			#cfile.write("[Service]\nType=simple\n")
			cfile.write("[Service]\nType=forking\n")
			cfile.write("ExecStart=%s\n" %cmd)
			cfile.write("NotifyAccess=main\nNonBlocking=true\n\n")
			cfile.write("\n[Install]\nWantedBy=multi-user.target\n")
				
		subprocess.getoutput("systemctl daemon-reload")
		subprocess.getoutput("systemctl start %s" %systemdunit)
	except Exception as e:
		Log.e(e)

def StopRipper():
	subprocess.getoutput("/usr/bin/killall -SIGTERM gstreamripper")


#---------------------------------Thread-------------------------------

def ffmpegdownloader(pump, messages, item):
	urllist=item.kwargs.get("urllist",())
	finalfile=item.kwargs.get("file")
	stoptime=item.kwargs.get("stoptime")
	headers=item.kwargs.get("headers",{})
	Log.i(finalfile)

	messages.push((item.callback,(item.kwargs,("message","%s %s: %s" %(_("Download"),_("started"),getHumanDate(time.time(),5))))))
	pump.send(0)
	command=["ffmpeg","-y"]
	
	if len(urllist)==1:
		command+=["-i",urllist[0].get('url')]
		command+=["-c", "copy", finalfile]
	if len(urllist)>1:
		command+=["-i",urllist[0].get('url')]
		command+=["-i",urllist[1].get('url')]
		command+=["-c", "copy", "-map", "0:v:0", "-map", "1:a:0", finalfile]

	if headers.get("User-Agent"):
		command+=["-user-agent", headers["User-Agent"]]

	if GNETCASTDEBUG:
		Log.e(command)
		Log.e(StoppAbortDownloadThread)
	else:
		Log.i("start")
	process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr = subprocess.STDOUT)#, encoding='utf8')
	lastsend=0
	while True:
		currenttime=int(time.time())
		output = process.stdout.readline()
		if output == '' and process.poll() is not None:
			Log.e("stop")
			break
		if GNETCASTDEBUG and stoptime:
			Log.e("%d %d" %(time.time(),stoptime))
		if stoptime and time.time()>=stoptime:
			process.terminate()
		if StoppAbortDownloadThread[0] or StoppAbortDownloadThread[1]:
			process.terminate()
			
		if currenttime>lastsend:
			lastsend=currenttime+10
		messages.push((item.callback,("filesize",getFileSize(finalfile))))
		pump.send(0)
			
	if StoppAbortDownloadThread[1]:
		Log.e("remove downloadfile")
		pathRemove(finalfile)
	return item.kwargs,"done"

class gDownloader(Thread):
	def __init__(self):
		Thread.__init__(self)
		Log.i("startet")
		self.__running=False
		self.__killThread=False
		self.__showSymbol=False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump.recv_msg.get().append(self.startCallbackEvent) if hasattr(self.__pump.recv_msg, 'get') else setattr(self, '_pconn', self.__pump.recv_msg.connect(self.startCallbackEvent))
		self.MessageList=[]
		self.ProgressValue=None
		self.SizeValue=None
		self.showNotification=False
		
	def getProgressText(self):
		if self.ProgressValue:
			return "%.1fMB / %.1fMB" %(float(self.ProgressValue[0])/1024/1024, float(self.ProgressValue[1])/1024/1024)
		return " "

	def getSizeValue(self):
		if self.SizeValue:
			return "%s: %s" %(_("Download-Size"),getHumanSize(self.SizeValue))
		return ""
		
	def setMessageList(self,data):
		#Log.e(data)
		if len(data)>1:
			if data[0]=="progress":
				self.ProgressValue=data[1]
			elif data[0]=="filesize":
				self.SizeValue=data[1]
			elif data[1]=="done":
				if self.__showSymbol:
					gcommevent.startEvents("gDownloader",False)
				if self.showNotification:
					Notifications.AddNotificationWithID("DownLoadChain", MessageBox, _("Download finished."), type = MessageBox.TYPE_INFO, timeout=10)
				self.MessageList.append("%s: %s" %(_("Download finished."),getHumanDate(time.time(),5)))
			elif isinstance(data[1],tuple) and data[1][0]=="error":
				if self.__showSymbol:
					gcommevent.startEvents("gDownloader",False)
				Log.e(data[1][1])
				self.MessageList.append(str(data[1][1]))
			elif isinstance(data[1],tuple) and data[1][0]=="message":
				self.MessageList.append(str(data[1][1]))

	def startCallbackEvent(self,msg):
		item = self.__messages.pop()
		if item[0]:
			try:
				item[0](item[1])
			except Exception as e:
				Log.e(e)

	def stopThread(self):
		self.__killThread=True
		StoppAbortDownloadThread[0]=True
		StoppAbortDownloadThread[1]=True

	def IsRunning(self):
		return self.__running

	def add(self, item, Downloadname=None, showSymbol=False, showNotification=False):
		#Log.i("add to list")
		self.__showSymbol=showSymbol
		self.__queue.push(item)
		if not self.__running:
			if self.__showSymbol:
				gcommevent.startEvents("gDownloader",True)
			self.__running = True
			self.MessageList=[]
			self.showNotification=showNotification
			if Downloadname:
				self.MessageList.append(Downloadname)
			self.ProgressValue=None
			self.SizeValue=None
			StoppAbortDownloadThread[0]=False
			StoppAbortDownloadThread[1]=False
			self.start()

	def stop(self):
		Log.i("stop")
		StoppAbortDownloadThread[0]=True
		self.running = False
		self.__queue = ThreadQueue()
		
	def abort(self):
		Log.i("abort")
		StoppAbortDownloadThread[1]=True
		self.running = False
		self.__queue = ThreadQueue()

	def run(self):
		while not self.__queue.empty():
			if not self.__running:
				break
			if self.__killThread:
				break

			item = self.__queue.pop()
			self.__messages.push((item.callback, item.function(self.__pump, self.__messages, item)))

			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)
		
		#Log.i("is emty, done")
		
		if self.__killThread==False:
			Thread.__init__(self)
		
gdownloadthread = gDownloader()
