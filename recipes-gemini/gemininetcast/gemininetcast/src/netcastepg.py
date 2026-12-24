# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _
from .netcasttools import *

from Components.config import config

import hashlib, zlib
from enigma import eTimer, eEPGCache, eServiceCenter
try:
    from enigma import cachestate
except ImportError:
    class cachestate:
        stopped = 1
        deferred = 3
from sqlite3 import dbapi2 as sqlite
import dateutil.parser, dateutil.tz, base64
from io import BytesIO as StringIO

GEMININETCASTEPG=0

class ChannelItem(object):
	def __init__(self, cid, name, ref=None):
		self.id = cid
		self.name = name
		self.ref = ref#für DVB-Zuweisung
		
	def __hash__(self):#z.B. für set()
		return hash(self.id)
    
	def __eq__(self, other):#z.B. für set()
		if isinstance(other, ChannelItem):
			return self.id == other.id
		return False

	def __ne__(self, other):
		return (not self.__eq__(other))
		
	def __lt__(self, other):#z.B. für set()
		if len(self.name) and len(other.name):
			return self.name.lower() < other.name.lower()
		return False
		
class EPGEventItem(object):
	def __init__(self):
		self.title=""
		self.desc=""
		self.subtitle=""
		self.channelID=""
		self.starttime=0
		self.stoptime=0
		self.duration=0
		
	def __str__(self):
		return "start = %d stop = %d channelID=%s Text='%s'" %(self.starttime, self.stoptime, self.channelID, self.title)

def getTVGIDChannelList(refStr=None):#Channels von denen ich das EPG habe
	channellist=[]
	#clist=set()
	clist=[]
	for dirname,filename in crawlDirectory(NETCASTPLAYLISTFOLDER+"/server","epgChannelList_"):
		jsonfile=os.path.join(dirname,filename)
		if pathExists(jsonfile) and time.time()-getFileTime(jsonfile) > 172800:#2 Tage
			pathRemove(jsonfile)
		else:
			jdata=readjson(filename=jsonfile)
			if jdata:
				name=str(jdata.get('name',_("unknown")))
				for x in jdata.get('entrys',[]):
					clist.append((ChannelItem(str(x.get("id","")),str(x.get("name","")),refStr),name))
	if len(clist):
		for x,name in sorted(clist):
			channellist.append(("%s (%s)" %(x.name,name),x))
	return channellist

#---------------------------------------------------------------------
	
def check_epgdb():
	Log.i("CHECKS EPG database")
	text_result=""
	connection = sqlite.connect(config.misc.epgcache_filename.value, timeout=10)
	connection.text_factory = str
	cursor = connection.cursor()
	try:
		cursor.execute("PRAGMA quick_check")
		result=cursor.fetchall()
		text_result=""
		for res in result:
			text_result=text_result+str(res[0])
	except MySQLdb.Error as e:
		text_result="Error [%d]: %s" % (e.args[0], e.args[1])
	cursor.close()
	connection.close()
	Log.i("check EPG-DB result=%s" %text_result)
	return text_result
	
def resetEPG():
	epgfile=config.misc.epgcache_filename.getValue()
	pathRemove(epgfile)

	connection = sqlite.connect(epgfile, timeout=10)
	connection.text_factory = str
	cursor = connection.cursor()
	cursor.execute("CREATE TABLE T_Service (id INTEGER PRIMARY KEY, sid INTEGER NOT NULL, tsid INTEGER, onid INTEGER, dvbnamespace INTEGER, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Source (id INTEGER PRIMARY KEY, source_name TEXT NOT NULL, priority INTEGER NOT NULL, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Title (id INTEGER PRIMARY KEY, hash INTEGER NOT NULL UNIQUE, title TEXT NOT NULL, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Short_Description (id INTEGER PRIMARY KEY, hash INTEGER NOT NULL UNIQUE, short_description TEXT NOT NULL, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Extended_Description (id INTEGER PRIMARY KEY, hash INTEGER NOT NULL UNIQUE, extended_description TEXT NOT NULL, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Event (id INTEGER PRIMARY KEY, service_id INTEGER NOT NULL, begin_time INTEGER NOT NULL, duration INTEGER NOT NULL, source_id INTEGER NOT NULL, dvb_event_id INTEGER, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE TABLE T_Data (event_id INTEGER NOT NULL, title_id INTEGER, short_description_id INTEGER, extended_description_id INTEGER, iso_639_language_code TEXT NOT NULL, changed DATETIME NOT NULL DEFAULT current_timestamp)")
	cursor.execute("CREATE INDEX data_title ON T_Data (title_id)")
	cursor.execute("CREATE INDEX data_shortdescr ON T_Data (short_description_id)")
	cursor.execute("CREATE INDEX data_extdescr ON T_Data (extended_description_id)")
	cursor.execute("CREATE INDEX service_sid ON T_Service (sid)")
	cursor.execute("CREATE INDEX event_service_id_begin_time ON T_Event (service_id, begin_time)")
	cursor.execute("CREATE INDEX event_dvb_id ON T_Event (dvb_event_id)")
	cursor.execute("CREATE INDEX data_event_id ON T_Data (event_id)")
	cursor.execute("CREATE TRIGGER tr_on_delete_cascade_t_event AFTER DELETE ON T_Event FOR EACH ROW BEGIN DELETE FROM T_Data WHERE event_id = OLD.id; END")
	cursor.execute("CREATE TRIGGER tr_on_delete_cascade_t_service_t_event AFTER DELETE ON T_Service FOR EACH ROW BEGIN DELETE FROM T_Event WHERE service_id = OLD.id; END")
	cursor.execute("CREATE TRIGGER tr_on_delete_cascade_t_data_t_title AFTER DELETE ON T_Data FOR EACH ROW WHEN ((SELECT event_id FROM T_Data WHERE title_id = OLD.title_id LIMIT 1) ISNULL) BEGIN DELETE FROM T_Title WHERE id = OLD.title_id; END")
	cursor.execute("CREATE TRIGGER tr_on_delete_cascade_t_data_t_short_description AFTER DELETE ON T_Data FOR EACH ROW WHEN ((SELECT event_id FROM T_Data WHERE short_description_id = OLD.short_description_id LIMIT 1) ISNULL) BEGIN DELETE FROM T_Short_Description WHERE id = OLD.short_description_id; END")
	cursor.execute("CREATE TRIGGER tr_on_delete_cascade_t_data_t_extended_description AFTER DELETE ON T_Data FOR EACH ROW WHEN ((SELECT event_id FROM T_Data WHERE extended_description_id = OLD.extended_description_id LIMIT 1) ISNULL) BEGIN DELETE FROM T_Extended_Description WHERE id = OLD.extended_description_id; END")
	cursor.execute("CREATE TRIGGER tr_on_update_cascade_t_data AFTER UPDATE ON T_Data FOR EACH ROW WHEN (OLD.title_id <> NEW.title_id AND ((SELECT event_id FROM T_Data WHERE title_id = OLD.title_id LIMIT 1) ISNULL)) BEGIN DELETE FROM T_Title WHERE id = OLD.title_id; END")
	cursor.execute("INSERT INTO T_Source (id,source_name,priority) VALUES('0','Sky Private EPG','0')")
	cursor.execute("INSERT INTO T_Source (id,source_name,priority) VALUES('1','DVB Now/Next Table','0')")
	cursor.execute("INSERT INTO T_Source (id,source_name,priority) VALUES('2','DVB Schedule (same Transponder)','0')")
	cursor.execute("INSERT INTO T_Source (id,source_name,priority) VALUES('3','DVB Schedule Other (other Transponder)','0')")
	cursor.execute("INSERT INTO T_Source (id,source_name,priority) VALUES('4','Viasat','0')")
	connection.commit()
	cursor.close()
	connection.close()
	eEPGCache.getInstance().load()
	Log.i("new EPG-DB created")

class gpEPGloader(Thread):
	def __init__(self):
		Thread.__init__(self)
		self.source_id=None
		self.connection=None
		self.cursor=None
		self.newEPGcreated=False#Damit nur einmal die DB neu erstellt wird.
		self.locked=False
		self.__InfoDict={}
		self.__EPGUpdateDict = readjson(filename="/etc/enigma2/netcastlastepgupdate.json") or {}
		self.ExternEPGData=[]
		self.forceUpdate=False

		self.__running = False
		self.__killThread=False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump.recv_msg.get().append(self.startCallbackEvent) if hasattr(self.__pump.recv_msg, 'get') else setattr(self, '_pconn', self.__pump.recv_msg.connect(self.startCallbackEvent))
		self.__gepgNotifier=[]
		
		self.RunTimer = eTimer()
		self.RunTimer.callback.append(self.CheckFileEPGNow) if hasattr(self.RunTimer, 'callback') else setattr(self, '_tconn', self.RunTimer.timeout.connect(self.CheckFileEPGNow))
		self.RunTimer.start(1000*5)#5 Sek.
		self.__LastSave=2280
		
		self.myEpgCacheInstance = eEPGCache.getInstance()
		if hasattr(self.myEpgCacheInstance, 'cacheState'): self.EpgCacheStateChanged_conn = self.myEpgCacheInstance.cacheState.connect(self._onCacheStateChanged)
		
	def RefreshEPGupdateTime(self, epgID, UpdateTime, force=False):
		currtenttime=int(time.time())
		retValue=False
		
		if epgID not in self.__EPGUpdateDict:#ist neu
			newtime=currtenttime+(UpdateTime)
			self.__EPGUpdateDict[epgID]=newtime
			return self.__EPGUpdateDict[epgID]
		
		if epgID in self.__EPGUpdateDict:
			if self.__EPGUpdateDict[epgID]<currtenttime or force:
				self.__EPGUpdateDict[epgID]=currtenttime+(UpdateTime)
				Log.i("id='%s' nextUpdate=%s" %(epgID,getHumanDate(self.__EPGUpdateDict[epgID])))
				return self.__EPGUpdateDict[epgID]
		
		return False
		
	def IsNewEPGUpdate(self,serverID):
		return self.__EPGUpdateDict.get(serverID)

	def CheckFileEPGNow(self):
		if self.locked:
			return
			
		#Server
		if len(self.ExternEPGData):
			epgDict=self.ExternEPGData.pop()
			serverID=epgDict[0]
			UpdateTime=epgDict[1]
			epgItems=epgDict[2]
			force=epgDict[3]
			nextUpdate = self.RefreshEPGupdateTime(serverID, UpdateTime, force)
			Log.i("ServerID=%s UpdateTime=%d epgItemslen=%d forces=%r, nextUpdate=%r" %(serverID,UpdateTime,len(epgItems),force,nextUpdate))
			if nextUpdate:
				self.add(ThreadItem({'func': "ListEpgStart", 'epgItems':epgItems, 'ServerID':serverID },None))
		
		#Files
		if not gpconfset.gemininetcast.epgAutoUpdate.getValue() and not self.forceUpdate:
			return
		
		for ndir,nfile in crawlDirectory(resolveFilename(SCOPE_CONFIG, ""),"netcastepg_"):
			jdata=readjson(filename=os.path.join(ndir,nfile))
			if jdata:
				for ser in jdata.get('entrys'):
					UpdateTime=ser.get('EPGrefreshHour',12)*3600
					epgID=CleanString(ser.get('id'))
					if epgID and UpdateTime:
						nextUpdate = self.RefreshEPGupdateTime(epgID, UpdateTime, self.forceUpdate)
						if nextUpdate:
							#Altes Channelfile löschen
							channelfile=NETCASTPLAYLISTFOLDER+"/server/epgChannelList_%s.json" %epgID
							pathRemove(channelfile)
							#Info erstellen
							self.__InfoDict[epgID]={}
							self.__InfoDict[epgID]["UpdateTime"]=UpdateTime
							self.__InfoDict[epgID]["NextTime"]=nextUpdate
							self.__InfoDict[epgID]["Name"]=str(ser.get('name',""))
							#Auslesen starten
							self.add(ThreadItem({'func': "EPGupdateFile", 'data':ser, "channelfile":channelfile, 'epgID':epgID},None))
		
		#alte dateien löschen
		for ndir,nfile in crawlDirectory(NETCASTPLAYLISTFOLDER+"/server/",""):
			filename=os.path.join(ndir,nfile)
			if int(time.time()-getFileTime(filename))>172800:#2 Tage
				pathRemove(filename)
		
		#EPG erledigt sichern
		self.__LastSave-=1
		if self.__LastSave<0:
			self.__LastSave=2280
			CreateBytesToFile("/etc/enigma2/netcastlastepgupdate.json",json.dumps(self.__EPGUpdateDict))
			Log.i("save netcastlastepgupdate.json")
		
		self.forceUpdate=False

	def _onCacheStateChanged(self, state):#  0 = started, 1 = stopped, 2 = aborted, 3 = deferred, 4 = load_finished, 5 = save_finished
		if state.state==cachestate.stopped or state.state==cachestate.deferred:
			self.locked=False
		else:
			self.locked=True
		if GEMININETCASTEPG:
			Log.e("state=%d locked=%r" %(state.state,self.locked))

	def stopThread(self):
		Log.i("stopped")
		CreateBytesToFile("/etc/enigma2/netcastlastepgupdate.json",json.dumps(self.__EPGUpdateDict))
		self.RunTimer.stop()
		self.__killThread=True
		
	def getEpgInfos(self):
		return self.__InfoDict
		
	def ForceAllUpdate(self):
		self.forceUpdate=True
		
	def RemoveEPGdata(self):
		self.add(ThreadItem({'func': "removeEPG"},None))

	def isRunning(self):
		return self.__running

	def add(self,item):
		self.__queue.push(item)
		if not self.isRunning():
			if gpconfset.gemininetcast.showepgsymbol.getValue():
				gcommevent.startEvents("EPGload",True)#Symbol anschalten
			self.__running = True
			self.start()
		
#---------------callbacks-------------------------------------

	def startCallbackEvent(self,msg):
		data = self.__messages.pop()
		#Log.i(data)
		if not self.isRunning():
			gcommevent.startEvents("EPGload",False)#Symbol ausschalten
		
		for callback in self.__gepgNotifier:
			try:
				if callable(callback):
					callback(data)
			except Exception as e:
				Log.e("<%s> in %s"%(e,callback))
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__gepgNotifier.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__gepgNotifier.remove(callback)
		except:
			pass

#---------------Threads-------------------------------------

	def run(self):
		while not self.__queue.empty():
			if not self.__running:
				break
			if self.__killThread:
				break
			item = self.__queue.pop()
			self.__messages.push((item.callback, self.__threadStarter(item.kwargs)))
			
			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)

		if self.__killThread==False:
			Thread.__init__(self)
			
	def __threadStarter(self,kwargs):
		self.language = GetLanguage()[1]
		if kwargs["func"]=="EPGupdateFile":
			return self.__FileEpgStart(self.__pump, self.__messages, kwargs)
		if kwargs["func"]=="ListEpgStart":
			return self.__ListEpgStart(self.__pump, self.__messages, kwargs)
		elif kwargs["func"]=="removeEPG":
			return self.__removeEPG(self.__pump, self.__messages, kwargs)
			
			
	def __removeEPG(self, pump, messages, kwargs):
		while(1):
			time.sleep(0.1)
			if not self.locked or self.__killThread:
				break
				
		if GEMININETCASTEPG:
			Log.e("-----------------------------Start-Remove-EPG")
			
		Log.i("create new epgDB")
		resetEPG()
		time.sleep(3)
		
		if GEMININETCASTEPG:
			Log.e("-----------------------------End-Remove-EPG")
		return kwargs
		
	def __ListEpgStart(self, pump, messages, kwargs):
		epgItems=kwargs.get('epgItems',[])
		serverID=kwargs.get('ServerID')

		while(1):
			time.sleep(0.1)
			if not self.locked or self.__killThread:
				break

		Eventcounter=0
		self.__DBconnect()
		time.sleep(0.01)
		if self.connection and self.cursor and self.source_id:
			for eitem in epgItems:
				Eventcounter+=self.__Event2Service(eitem)
			
			self.__DBclose()
		myEpgCacheInstance=eEPGCache.getInstance()
		eEPGCache.load(myEpgCacheInstance)
		Log.i("END ServerID=%s, Events=%d in epg-db" %(serverID,Eventcounter))
		return kwargs
		
	def __FileEpgStart(self, pump, messages, kwargs):
		Eventcounter=0
		ChannelIDList=set()
		errorstr=""
		channelfile=kwargs.get('channelfile')
		epgID=kwargs.get('epgID')
		epgurl=kwargs.get('data',{}).get('url')
		epgIDname=kwargs.get('data',{}).get('name')
		useragent=kwargs.get('data',{}).get('UserAgent')
		epgoffsetfromfile=kwargs.get('data',{}).get('Offset',0)
		
		if GEMININETCASTEPG:
			Log.e("----------------------------Start-%s url=%s" %(epgID,epgurl))

		try:#Download
			headers={}
			if useragent:
				headers={"User-Agent":useragent}

			result=simpleDownloadnoThread(epgurl,headers=headers)
			if result:
				#Log.e("result=%d" %len(result))
				if getUrlExtension(epgurl) == ".gz":#Entpacken
					content = gzip.GzipFile(fileobj=StringIO(result)).read()
				elif getUrlExtension(epgurl) == ".xz":
					import lzma
					content = lzma.decompress(result)
				else:
					content=result
				if content:
					if GEMININETCASTEPG:
						CreateBytesToFile("/tmp/test_%s.xml" %epgID,content)
					while(1):#Warten bis epg nicht mehr gesperrt
						time.sleep(0.1)
						if not self.locked or self.__killThread:
							break
					
					summertime=getSummerTime()
					offsetLocalTime=getLocalTimeOffset()
					Log.i("parse='%s' offsetFile=%r offsetTime=%d summertime=%d" %(epgIDname,epgoffsetfromfile,offsetLocalTime,summertime))
					
					root = xml.etree.cElementTree.fromstring(content)
					if root.tag=="tv":
						if self.__killThread:
							return
						self.__DBconnect()
						time.sleep(0.01)
						if self.connection and self.cursor and self.source_id:
							for channel in root.iter("channel"):
								cID = channel.get("id")
								cName = channel.find('display-name')
								if cID is not None and cName is not None:
									#for icon in channel.iter("icon"):
									#	refname=getTVGID2Service(cID,asPicon=True)
									#	filename="%s/%s.png" %(cachDir,refname)
									#	iconsrc = icon.get("src")
									#	break
									name=str(cName.text).encode('utf-8', 'ignore').replace('\xc2\x86', '').replace('\xc2\x87', '')
									ChannelIDList.add(ChannelItem(str(cID),str(name)))#in DB
							
							for channel in root.iter("programme"):
								try:
									title = channel.find('title')
									desc = channel.find('desc')
									subtitle=channel.find('sub-title')
									channelID = str(channel.get("channel"))
									starttime=str(channel.get("start",""))
									stoptime=str(channel.get("stop",""))
									if starttime and stoptime and title is not None:
										
										epgstarttime=myTimeParser(starttime,offsetLocalTime,summertime)
										epgstoptime=myTimeParser(stoptime,offsetLocalTime,summertime)

										if epgstoptime>epgstarttime:
											if epgoffsetfromfile:#Offset von der JSON
												epgstoptime+=int(epgoffsetfromfile)*3600
												epgstarttime+=int(epgoffsetfromfile)*3600
											eitem=EPGEventItem()
											if title is not None:
												eitem.title = str(title.text).encode('utf-8', 'ignore').replace('\xc2\x86', '').replace('\xc2\x87', '')
											if desc is not None:
												eitem.desc = str(desc.text).encode('utf-8', 'ignore')
											if subtitle is not None:
												eitem.subtitle = str(subtitle.text).encode('utf-8', 'ignore')
											eitem.channelID=channelID
											eitem.starttime=epgstarttime
											eitem.stoptime=epgstoptime
											eitem.duration=epgstoptime-epgstarttime
											Eventcounter+=self.__Event2Service(eitem)
										else:
											if GEMININETCASTEPG:
												Log.e("ERROR start=%d stop=%d" %(epgstoptime,epgstarttime))
									else:
										if GEMININETCASTEPG:
											Log.e("ERROR no time or title")
								except Exception as e:
									Log.e(str(e))
							
							self.__DBclose()
						myEpgCacheInstance=eEPGCache.getInstance()
						eEPGCache.load(myEpgCacheInstance)

		except Exception as e:
			Log.e(str(e))

		try:
			lengthChannelid=len(ChannelIDList)
			self.__InfoDict[epgID]["LenChannelIDList"]=lengthChannelid
			self.__InfoDict[epgID]["Eventcounter"]=Eventcounter
			if lengthChannelid:
				Log.i("Name=%s, Events=%d in epg-db, %d=ChannelIds in %s" %(epgIDname,Eventcounter,lengthChannelid,channelfile))
				with open(channelfile, 'w') as cfile:
					cfile.write("{\n\t\"name\": \"%s\"," %epgIDname)
					cfile.write("\n\t\"entrys\": [\n")
					llen=len(ChannelIDList)
					lcount=0
					for x in ChannelIDList:
						lcount+=1
						#cfile.write("\t{\"id\":\"%s\",\"name\":\"%s\",\"desc\":\"%s\",\"active\":%d" %(x.id,x.name,x.desc,1))
						cfile.write("\t{\"id\":\"%s\",\"name\":\"%s\",\"active\":%d" %(x.id,x.name,1))
						if lcount!=llen:
							cfile.write("},\n")
						else:
							cfile.write("}\n")
					cfile.write("\t]\n}")
				del ChannelIDList
		except Exception as e:
			Log.e(e)

		return kwargs

	def __DBconnect(self):
		try:
			source_name="GeminiEPG"
			epgdb = config.misc.epgcache_filename.getValue()
			self.connection = sqlite.connect(epgdb, timeout=10)
			self.connection.text_factory = str
		
			self.cursor = self.connection.cursor()
			self.cursor.execute("PRAGMA synchronous = OFF")
			self.cursor.execute("PRAGMA journal_mode = OFF")
			self.cursor.execute("SELECT id from T_Source WHERE source_name=? and priority=?", ("GeminiEPG",10))#priority
			row = self.cursor.fetchone()
			if row is not None:
				self.source_id=int(row[0])
				#Log.e("FOUND %s EPG with source_id %d" % (source_name, source_id))
			else:
				self.cursor.execute("insert into T_Source (source_name, priority) values (?, ?)", ("GeminiEPG",10))
				self.source_id=self.cursor.lastrowid
				self.connection.commit()
				#Log.e("ADDED %s EPG with source_id %d" % (source_name, source_id))
			self.cursor.execute('BEGIN')
			Log.i("connected")
		except Exception as e:
			Log.e(e)
			if not self.newEPGcreated:
				self.newEPGcreated=True
				Log.w("create new epgDB")
				resetEPG()
				self.__DBconnect()
			
	def __DBclose(self):
		try:
			self.cursor.execute('END')
		except Exception as e:
			pass
			#Log.e(e)
		try:
			self.cursor.close()
			self.connection.close()
		except Exception as e:
			Log.e(e)
		Log.i("disconnected")
		
	def __Event2Service(self,eitem):
		if eitem.channelID and eitem.starttime and eitem.stoptime:
			channel_ID = str(int(hashlib.sha1(eitem.channelID.encode("utf-8")).hexdigest(), 16) % (10 ** 12))
			#if eitem.channelID.find("SpongeBob")==0:
			#Log.e("--------------------------%s %s" %(eitem.channelID,channel_ID))
			sid=int(channel_ID[0:2],16)
			tsid=int(channel_ID[2:4],16)
			onid=int(channel_ID[4:6],16)
			dvbnamespace=int(channel_ID[6:],16)
			
			self.__writeInDB(eitem.stoptime,eitem.starttime,sid,tsid,onid,dvbnamespace,eitem.title,eitem.subtitle,eitem.desc)

			dvbref=GetDVB2TVGid(eitem.channelID)#Nochmal für DVB sender speichern
			if dvbref and len(dvbref)==4:
				#Log.e("--------------------------------channelID=%s ref=%s" %(channelID,dvbref))
				sid=int(dvbref[0], 16)
				tsid=int(dvbref[1], 16)
				onid=int(dvbref[2], 16)
				dvbnamespace=int(dvbref[3], 16)
				self.__writeInDB(eitem.stoptime,eitem.starttime,sid,tsid,onid,dvbnamespace,eitem.title,eitem.subtitle,eitem.desc)
			return 1
		return 0
	
	def __writeInDB(self,stoptimeunix,starttimeunix,sid,tsid,onid,dvbnamespace,title,subtitle,description):
		duration = stoptimeunix-starttimeunix
		dvb_event_id=(starttimeunix-int(starttimeunix//3932160)*3932160)//60
		#Service
		cursor_service = self.connection.cursor()
		cursor_service.execute("SELECT id from T_Service WHERE sid=? and tsid=? and onid=? and dvbnamespace=?", (sid,tsid,onid,dvbnamespace))
		row = cursor_service.fetchone()
		if row is not None:
			service_id=int(row[0])
			#Log.e("FOUND Service")
		else:
			cursor_service.execute("INSERT INTO T_Service (sid,tsid,onid,dvbnamespace) VALUES(?,?,?,?)", (sid,tsid,onid,dvbnamespace))
			service_id=cursor_service.lastrowid
			#Log.e("ADD Service")
		
		#Event
		cursor_event = self.connection.cursor()
		#cursor_event.execute("DELETE FROM T_Event where service_id=%d" % service_id)#Alle Einträge für diesen Service löschen
		cmd = "INSERT INTO T_Event (service_id, begin_time, duration, source_id, dvb_event_id) VALUES(?,?,?,?,?)"
		cursor_event.execute(cmd, (service_id, starttimeunix, duration, self.source_id, dvb_event_id))
		event_id=cursor_event.lastrowid
		
		#Titel
		cursor_title = self.connection.cursor()
		hashval=(eEPGCache.getStringHash if hasattr(eEPGCache, 'getStringHash') else (lambda s: zlib.crc32((s or '').encode('utf-8')) & 0xffffffff))(title)
		cursor_title.execute("SELECT id from T_Title WHERE hash=%d" % hashval)
		row = cursor_title.fetchone()
		if row is None:
			cursor_title.execute("INSERT INTO T_Title (hash, title) VALUES(?,?)", (hashval,title))
			title_id=cursor_title.lastrowid
			#Log.e("ADD title")
		else:
			title_id=int(row[0])
			#Log.e("FOUND title")
		#Subtitel
		cursor_subtitle = self.connection.cursor()
		hashval=(eEPGCache.getStringHash if hasattr(eEPGCache, 'getStringHash') else (lambda s: zlib.crc32((s or '').encode('utf-8')) & 0xffffffff))(subtitle)
		cursor_subtitle.execute("SELECT id from T_Short_Description WHERE hash=%d" % hashval)
		row = cursor_subtitle.fetchone()
		if row is None:
			cmd = "INSERT INTO T_Short_Description (hash, short_description) VALUES(?,?)"
			cursor_subtitle.execute(cmd, (hashval,subtitle))
			subtitle_id=cursor_subtitle.lastrowid
			#Log.e("ADD Subtitle")
		else:
			subtitle_id=int(row[0])
			#Log.e("FOUND Subtitle")
		#Beschreibung
		cursor_description = self.connection.cursor()
		hashval=(eEPGCache.getStringHash if hasattr(eEPGCache, 'getStringHash') else (lambda s: zlib.crc32((s or '').encode('utf-8')) & 0xffffffff))(description)
		cursor_description.execute("SELECT id from T_Extended_Description WHERE hash=%d" % hashval)
		row = cursor_description.fetchone()
		if row is None:
			cmd = "INSERT INTO T_Extended_Description (hash, extended_description) VALUES(?,?)"
			cursor_description.execute(cmd, (hashval,description))
			description_id=cursor_description.lastrowid
			#Log.e("ADD Description")
		else:
			description_id=int(row[0])
			#Log.e("FOUND Description")
		#Data
		cursor_data = self.connection.cursor()
		cmd = "INSERT INTO T_Data (event_id, title_id, short_description_id, extended_description_id, iso_639_language_code) VALUES(?,?,?,?,?)"
		cursor_data.execute(cmd, (event_id, title_id, subtitle_id, description_id, self.language))
		
		#Close
		cursor_service.close()
		cursor_event.close()
		cursor_title.close()
		cursor_subtitle.close()
		cursor_description.close()
		cursor_data.close()

gpepgloader=gpEPGloader()
