# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _

from Components.config import config
from Plugins.GP5.geminilocale.gLocale import Log
from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN
from enigma import eTimer, iServiceInformation, eServiceCenter, iDVBFrontend, eServiceReference, eDVBResourceManager, ePixmap, eSize, ePoint, gFont
from Components.NimManager import nimmanager
from Components.GUIComponent import GUIComponent
import Screens.InfoBar
from skin import TemplatedListFonts

import errno, struct

GWIDGETSDEBUG=0
GWIDGETS_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminiwidgets/")
GWIDGETS_IMAGES = GWIDGETS_PATH + "images/"
IMAGES_PATH = resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml","/images/"))
monthStrSmall=(_("Jan"), _("Feb"), _("Mar"), _("Apr"), _("May"), _("Jun"), _("Jul"), _("Aug"), _("Sep"), _("Oct"), _("Nov"), _("Dec"))

SPINNERDATA="/data/spinner/"
ORGSPINNER="/usr/share/enigma2/skin_default/spinner"
MVIDATAPATH="/data/Boot-Radio-MVI/"
ORGBOOT_LOGO="/usr/share/dreambox-bootlogo/backdrop.mvi"
ORGRADIO_LOGO="/usr/share/enigma2/radio.mvi"

#Global aus localer skin.xml lesen
def loadSkinHelpVariables(force=0):
	_defskin = config.skin.primary_skin.getValue()
	if "Default-HD" in _defskin or "Default-FHD" in _defskin or "Default-WQHD" in _defskin or _defskin=="skin.xml" or force>0:
		for (path, skin) in dom_skins:
			if path==GWIDGETS_PATH:
				for g in skin.findall("globals"):
					for value in g.findall("value"):
						#Log.e("Global skin value : %s" %(value.attrib,))
						skinGlobals[value.attrib["name"]] = value.attrib["value"]
	if 'geminiwidgets' not in skinGlobals and force==0:
		loadSkinHelpVariables(force=force+1)

def ShowMVI(mvi):
	if pathExists(mvi):
		cmd = "/usr/bin/showiframe %s" %mvi
		val = subprocess.getstatusoutput(cmd)
		return val[0]
	return 1
	
class FlipPNG(GUIComponent):
	GUI_WIDGET = ePixmap
	def __init__(self, pixmaps=None):
		GUIComponent.__init__(self)
		self.index = 0
		self.setPixmaps(pixmaps)
		
		self.flipTimer = eTimer()
		self.flipTimer.callback.append(self.flip) if hasattr(self.flipTimer, 'callback') else setattr(self, '_tconn', self.flipTimer.timeout.connect(self.flip))
		self.flipTimer.start(100)
		
	def destroy(self):
		del self.flipTimer

	def setPixmaps(self, pixmaps):
		self.pixmaps = pixmaps

	def flip(self):
		if self.instance and self.pixmaps is not None and len(self.pixmaps):
			if self.index >= len(self.pixmaps):
				self.index = 0
			self.instance.setPixmapFromFile(self.pixmaps[self.index])
			self.index += 1
			
def createSpinnerScript(folder):
	try:
		orgsize=0
		for name in os.listdir(ORGSPINNER):
			pngfile=ORGSPINNER+"/"+name
			orgsize+=os.path.getsize(pngfile)
		
		if GWIDGETSDEBUG:
			Log.e(orgsize)
		if orgsize:
			with open("/usr/bin/geminispinner.py", 'w') as cfile:
				cfile.write("#!/usr/bin/env python\n\n")
				cfile.write("import os\nfrom shutil import rmtree, copytree\n\n")
				cfile.write("FOLDER='%s%s'\n" %(SPINNERDATA,folder))
				cfile.write("ORGSIZE=%d\n" %orgsize)
				cfile.write("newsize=0\n")
				cfile.write("for name in os.listdir('%s'):\n" %ORGSPINNER)
				cfile.write("\tpngfile='%s'+'/'+name\n" %ORGSPINNER)
				cfile.write("\tnewsize+=os.path.getsize(pngfile)\n")
				cfile.write("\nif ORGSIZE!=newsize:\n")
				cfile.write("\tprint('is not equal')\n")
				cfile.write("\trmtree('%s')\n" %ORGSPINNER)
				cfile.write("\tcopytree(FOLDER,'%s')\n" %ORGSPINNER)
				cfile.write("else:\n\tprint('is equal')")
			
			os.system("chmod 777 '/usr/bin/geminispinner.py'")
			Log.i("now")
	except Exception as e:
		Log.e(e)
		
def makeBackup():#Original MVIs und Spinner sichern
	try:
		#MVI-Sicher
		if pathExists(MVIDATAPATH+"backdrop.mvi")==False:
			copyfile(ORGBOOT_LOGO, MVIDATAPATH+"backdrop.mvi")
		if pathExists(MVIDATAPATH+"radio.mvi")==False:
			copyfile(ORGRADIO_LOGO, MVIDATAPATH+"radio.mvi")
		#Spinner sichern
		if pathExists(SPINNERDATA+"default")==False:
			copytree(ORGSPINNER,SPINNERDATA+"default")
	except Exception as e:
		Log.e(e)

def getDate():
	tm = time.localtime(time.time())
	return "%d. %s" %(tm.tm_mday, monthStrSmall[tm.tm_mon-1])

def getTime():
	tm = time.localtime(time.time())
	return "%s:%s" %("0" + str(tm.tm_hour) if len(str(tm.tm_hour)) == 1 else str(tm.tm_hour),"0" + str(tm.tm_min) if len(str(tm.tm_min)) == 1 else str(tm.tm_min))
	
def getCPULoad():
	a = os.getloadavg()
	return 'CPU {0}'.format(a[0])
	
def getSCSIDevice():
	try:
		val = subprocess.getstatusoutput("lsblk -J -o NAME,SUBSYSTEMS")
		if val and len(val) and val[0]==0:
			jstr=json.loads(val[1])
			if jstr:
				for x in jstr.get('blockdevices',[]):
					if x.get('subsystems')=="block:scsi:platform":
						return "/dev/" + x.get('name',"")
	except Exception as e:
		Log.e(e)
	return None
	
def SocketConnected():#wird die Socket benutzt
	try:
		val = subprocess.getstatusoutput("netstat -x -n")#tcp und udp
		if val and len(val)==2 and val[0]==0:
			for x in val[1].split("\n"):
				pos = x.find("/tmp/camd.socket")
				if pos>0:
					return True
	except Exception as e:
		Log.e(e)
	return False
	
def readECMTempFile(path="/tmp/ecm.info"):
	try:
		if pathExists(path)==False or SocketConnected()==False:
			return None
		file = open(path, 'r')
		lines = file.readlines()
		file.close()
		en={}
		for x in lines:
			#full += x
			line = x.strip()
			line = line.replace(" ", "")

			if line.find('caid')==0:
				val = line[7:]
				en['caid'] = val.upper()
			elif line.find('pid')==0:
				val = line[6:]
				en['pid'] = val.upper()
			elif line.find('chid')==0:
				val = line[7:]
				en['chid'] = val.upper()
			elif line.find('provid')==0:
				val = line[9:]
				en['prov'] = val.upper()
			elif line.find('prov')==0:
				val = line[7:]
				en['prov'] = val.upper()
			elif line.find('hops')==0:
				val = line[5:]
				en['hops'] = val.upper()
			elif line.find('ecmtime')==0:
				val = line[8:]
				en['time'] = val
			elif line.find('address')==0:
				en['address'] = line[8:]
			elif line.find('from')==0:
				en['address'] = line[5:]
			elif line.find('using')==0:
				en['proto'] = line[6:]
			elif line.find('using')==0:
				en['proto'] = line[6:]
			elif line.find('protocol')==0:
				en['proto'] = line[9:]
			elif line.find('cw0')==0:
				en['cw0'] = line[4:]
			elif line.find('cw1')==0:
				en['cw1'] = line[4:]
			elif line.find('reader')==0:
				en['reader'] = line[7:]
		return en
	except Exception as e:
		Log.e(e)
	return None

#-------------------------MultiPing-----------------------

_ICMP_HDR_PACK_FORMAT = "!BBHHH"

_ICMP_HDR_OFFSET       = 20
_ICMP_ID_OFFSET        = _ICMP_HDR_OFFSET + 4
_ICMP_PAYLOAD_OFFSET   = _ICMP_HDR_OFFSET + 8
_ICMP_ECHO_REQUEST     = 8
_ICMP_ECHO_REPLY       = 0

_ICMPV6_HDR_OFFSET     = 0
_ICMPV6_ID_OFFSET      = _ICMPV6_HDR_OFFSET + 4
_ICMPV6_PAYLOAD_OFFSET = _ICMPV6_HDR_OFFSET + 8
_ICMPV6_ECHO_REQUEST   = 128
_ICMPV6_ECHO_REPLY     = 129

class MultiPing(object):
	def __init__(self, dest_addrs):
		if len(dest_addrs) > 65535:
			print("[MultiPing] only 65535 addresses")

		self._dest_addrs = []
		addr_info = socket.getaddrinfo(dest_addrs, None)
		addr = None
		for res in addr_info:
			if res[0] == socket.AF_INET:
				addr = res[4][0]
				break
			elif not addr:
				addr = res[4][0]

		if addr:
			self._dest_addrs.append(addr)

		self._id_to_addr      = {}
		self._remaining_ids   = None
		self._last_used_id    = None
		self._time_stamp_size = struct.calcsize("d")

		self._receive_has_been_called = False
		self._ipv6_address_present    = False

		self._sock = self._open_icmp_socket(socket.AF_INET)
		self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 131072)
		
	def _open_icmp_socket(self, family):
		try:
			proto = socket.IPPROTO_ICMP if family == socket.AF_INET else socket.IPPROTO_ICMPV6
			return socket.socket(family, socket.SOCK_RAW, proto)

		except socket.error as e:
			if e.errno == 1:
				print("[Gemininetscan] root only")
			raise

	def _checksum(self, msg):
		def carry_around_add(a, b):
			c = a + b
			return (c & 0xffff) + (c >> 16)

		s = 0
		for i in range(0, len(msg), 2):
			w = (msg[i] << 8) + msg[i + 1]
			s = carry_around_add(s, w)
		s = ~s & 0xffff

		return s

	def _send_ping(self, dest_addr, payload):
		pkt_id = self._last_used_id
		
		icmp_echo_request = _ICMP_ECHO_REQUEST

		dummy_header = bytearray(struct.pack(_ICMP_HDR_PACK_FORMAT,icmp_echo_request, 0, 0, pkt_id, 0))
		checksum = self._checksum(dummy_header + payload)
		real_header = bytearray(struct.pack(_ICMP_HDR_PACK_FORMAT,icmp_echo_request, 0, checksum, pkt_id, 0))
		full_pkt = real_header + payload
		full_dest_addr = (dest_addr, 0)


		self._sock.sendto(full_pkt, full_dest_addr)

	def send(self):
		if self._last_used_id is None:
			self._last_used_id = int(time.time()) & 0xffff
      
		for addr in self._dest_addrs:
			self._last_used_id = (self._last_used_id + 1) & 0xffff
			self._id_to_addr[self._last_used_id] = addr
			self._send_ping(addr, payload=struct.pack("d", time.time()))

	def _read_all_from_socket(self, timeout):
		pkts = []
		try:
			self._sock.settimeout(timeout)
			while True:
				p = self._sock.recv(64)
				pkts.append((bytearray(p), time.time()))
				self._sock.settimeout(0)
		except socket.timeout:
			pass
		except socket.error as e:
			if e.errno == errno.EWOULDBLOCK:
				pass
			else:
				raise

		return pkts

	def receive(self, timeout):
		if not self._id_to_addr:
			print("[Gemininetscan] No requests have been sent, yet.")

		self._receive_has_been_called = True

		if self._remaining_ids is None:
			self._remaining_ids = list(self._id_to_addr.keys())

		if len(self._remaining_ids) == 0:
			print("[Gemininetscan]No responses pending")

		remaining_time = timeout
		results = {}
        
		while self._remaining_ids and remaining_time > 0:
			start_time = time.time()
			pkts = self._read_all_from_socket(remaining_time)
			for pkt, resp_receive_time in pkts:
				try:
					pkt_id = None
					if pkt[_ICMPV6_HDR_OFFSET] == _ICMPV6_ECHO_REPLY:
						pkt_id = (pkt[_ICMPV6_ID_OFFSET] << 8) + pkt[_ICMPV6_ID_OFFSET + 1]
						payload = pkt[_ICMPV6_PAYLOAD_OFFSET:]
					elif pkt[_ICMP_HDR_OFFSET] == _ICMP_ECHO_REPLY:
						pkt_id = (pkt[_ICMP_ID_OFFSET] << 8) + pkt[_ICMP_ID_OFFSET + 1]
						payload = pkt[_ICMP_PAYLOAD_OFFSET:]

					if pkt_id in self._remaining_ids:
						req_sent_time = struct.unpack("d", payload[:self._time_stamp_size])[0]
						results[self._id_to_addr[pkt_id]] = resp_receive_time - req_sent_time
						self._remaining_ids.remove(pkt_id)
                  
				except IndexError:
					pass

			end_time = time.time()
			remaining_time = remaining_time - (end_time - start_time)
		return results

#---------------------------------------------------------------------------------

class TunerInfo(object):
	def __init__(self,session):
		self.session=session
		self.TunerCount=None
		self.Tuner_use_mask=None
		self.frontendUseMaskChanged_conn=None
		
	def getTunerInfo(self):
		service = self.session.nav.getCurrentService()
		if service is not None:
			ref = self.session.nav.getCurrentlyPlayingServiceReference()
			if ref.type==eServiceReference.idDVB:
				feinfo = service.frontendInfo()
				if feinfo is not None:
					return feinfo.getAll(True)
		return None
		
	def offTunerCount(self):
		if self.frontendUseMaskChanged_conn:
			self.frontendUseMaskChanged_conn = None
		
	def onTunerCount(self):
		self.TunerCount = nimmanager.getSlotCount()
		res_mgr = eDVBResourceManager.getInstance()
		if res_mgr:
			self.frontendUseMaskChanged_conn = res_mgr.frontendUseMaskChanged.connect(self.__tunerUseMaskChanged)
		else:
			print("[ERROR]no res_mgr!!")
			
	def __tunerUseMaskChanged(self, mask):
		self.Tuner_use_mask = mask

#-----------------------------------------------------------------

class CaidLists(object):
	def __init__(self,session):
		self.session=session
		self.CaidDescList = (
			(0x0100,0xFF00,"S"),
			(0x0300,0xFF00,"MS"),
			(0x0500,0xFF00,"V"),
			(0x0600,0xFF00,"I"),
			(0x0900,0xFF00,"ND"),
			(0x0B00,0xFF00,"CO"),
			(0x0D00,0xFF00,"CW"),
			(0x1700,0xFF00,"B"),
			(0x1800,0xFF00,"N"),
			(0x4A20,0xFFF0,"AC"),
			(0x4A70,0xFFF0,"DC"),
			(0x2600,0xFF00,"BI"))

	def getUsedCaid(self):
		ref = self.session.nav.getCurrentlyPlayingServiceReference()
		if ref and ref.type==eServiceReference.idDVB:
			service = self.session.nav.getCurrentService()
			if service:
				info = service.info()
				if info:
					return info.getInfoObject(iServiceInformation.sCAIDPIDs) or []
		return []
		
	def getCaidName(self,caid):#caid String z.B. 098C
		for x in self.CaidDescList:
			if hex(int(caid, 16)& x[1]) == hex(x[0]):
				return x[2]
		return ""

#-------------------------Thread-Funktionen-----------------------

def _Onlinetest(kwargs):
	isOnline=False
	server=kwargs["Server"]
	try:
		#print "________________________________________onlinetest server =",server
		mp = MultiPing(server)
		mp.send()
		val = mp.receive(2)#{'172.217.22.14': 0.034261941909790039}
		del mp
		if val:
			isOnline=True
				
	except Exception as e:
		Log.e(e)
	return kwargs["func"], isOnline
	
def _CheckUpdates(kwargs):
	#print "[Geminiwidgets] CheckUpdates"
	try:
		val = subprocess.getstatusoutput("opkg update")
		if val and len(val)==2 and val[0]!=0:
			Log.w("apt update")
			
		#Halten Liste lesen
		Holdlist=[]
		val = subprocess.getstatusoutput("awk '/^Package:/{p=$2} /^Status:.*hold/{print p}' /var/lib/opkg/status")
		if val and len(val)==2 and val[0]==0:
			for x in val[1].split("\n"):
				if len(x):
					Holdlist.append(x)
		
		val = subprocess.getstatusoutput("opkg list-upgradable")
		if val and len(val)==2 and val[0]==0:
			for x in val[1].split("\n"):
				a=x.split("/")
				if a and len(a)>=2:#zip/unknown,now 3.0-r2.0 mipsel [installed,automatic]
					if a[0].endswith("-staticdev") or a[0].endswith("-dev") or a[0].endswith("-dbg") or a[0].endswith("-doc"):
						continue
						
					v = a[1].split()
					if v and len(v)>=4 and "upgradable" in v[3]:
						if a[0] not in Holdlist:
							return kwargs["func"],True
	except Exception as e:
		Log.e(e)
	return kwargs["func"],False
	
def _getHDDTemp(kwargs):
	try:
		if kwargs["force"]:
			com="smartctl -d ata -A '%s'" %kwargs["device"]
		else:#nur lesen wenn kein Standby
			com="smartctl -d ata -n standby -A '%s'" %kwargs["device"]
		val = subprocess.getstatusoutput(com)
		if val and len(val)==2:
			#print val
			if val[0]==0:
				for x in val[1].strip().split("\n"):
					parts = x.split()
					if len(parts)>=9 and parts[0] == "194":#194 is the temperature value id
						return kwargs["func"], "HDD: %s\xc2\xb0C" %parts[9]
			else:
				if val[1].find("Device is in STANDBY mode")>0:
					return kwargs["func"], "stby"
	except Exception as e:
		Log.e(e)
	return kwargs["func"], _("off")
	
def _createMVI(kwargs):
	try:
		TMPFILE="/tmp/.spinner.jpg"
		mvisize=(1920, 1088)
		
		im2 = PILImage.open(kwargs["pic"])
		im2.thumbnail(mvisize, PILImage.ANTIALIAS)
		newImage = PILImage.new('RGB', mvisize, (0,0,0))
		
		if im2.size[0]<newImage.size[0]:#wenn das Bild kürzer ist
			offset = (newImage.size[0]-im2.size[0])/2
			newImage.paste(im2, (offset, 0))
		elif im2.size[1]<newImage.size[1]:#wenn das Bild kleiner ist
			offset = (newImage.size[1]-im2.size[1])/2
			newImage.paste(im2, (0, offset))
		else:
			newImage.paste(im2, (0, 0))
			
		newImage.save(TMPFILE, "JPEG")
		if pathExists(TMPFILE):
			cmd = "/usr/bin/jpeg2yuv -R 1 -v 0 -f 25 -n1 -I p -j %s | /usr/bin/mpeg2enc -v 0 -f 12 -x %d -y %d -a 3 -4 1 -2 1 -q 1 -H --level high -o '%s'" %(TMPFILE,mvisize[0],mvisize[1],kwargs["mvi"])
			val = subprocess.getstatusoutput(cmd)
			pathRemove(TMPFILE)
			if val and len(val)>1 and val[0]==0:
				return kwargs["func"],(0,kwargs["mvi"])
	except Exception as e:
		Log.e(e)
		return kwargs["func"],str(e)
	return kwargs["func"],"Error"

#-------------------------Thread------------------------

from threading import Thread, Lock
from collections import deque
from enigma import ePythonMessagePump

killGWthread=False
def stopAllThread():
	global killGWthread
	killGWthread=True
	
def _gGWThreadStart(pump, messages, kwargs):
	#print "gGWThreadStart_________________",kwargs
	if kwargs["func"]=="Onlinetest":
		return _Onlinetest(kwargs)
	elif kwargs["func"]=="CheckUpdates":
		return _CheckUpdates(kwargs)
	elif kwargs["func"]=="HDDTemp":
		return _getHDDTemp(kwargs)
	elif kwargs["func"]=="createMVI":
		return _createMVI(kwargs)
	return None

class BackGroundWidget(Thread):
	def __init__(self):
		Thread.__init__(self)
		#print "[BackGroundWidget] startet"
		self.__running = False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump_recv_msg_conn = self.__pump.recv_msg.connect(self.startCallbackEvent)
		self.__gwidgetNotifier=[]
		
#---------------callbacks-------------------------------------

	def startCallbackEvent(self,msg):
		data = self.__messages.pop()
		for callback in self.__gwidgetNotifier:
			try:
				if callable(callback):
					callback(data[1])
			except Exception as e:
				Log.e(e)
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__gwidgetNotifier.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__gwidgetNotifier.remove(callback)
		except Exception as e:
			Log.e(e)
			
#--------------------------------------------------------------
	def getRunning(self):
		return self.__running

	def add(self, item):
		#print "BackGroundWidget add to list"
		self.__queue.push(item)
		if not self.__running:
			self.__running = True
			self.start()

	def stop(self):
		#print "BackGroundWidget stopping"
		self.running = False
		self.__queue = ThreadQueue()
		#self.__pump_recv_msg_conn = None
	
	def run(self):
		global killGWthread
		while not self.__queue.empty():
			if not self.__running: break
			if killGWthread==True:
				break
			#print "BackGroundWidget is working"
			item = self.__queue.pop()
			self.__messages.push((item.callback, _gGWThreadStart(self.__pump, self.__messages, item.kwargs)))
			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)
		
		#print "BackGroundWidgetList is emty, done"
		if killGWthread==False:
			Thread.__init__(self)
			self.__running = False

backgroundWidget = BackGroundWidget()

#--------------------------------------------------------------

class EInfobar(object):
	INFOBAR_SIZE = eSize(0,0)
	INFOBAR_POSITION = ePoint(0,0)
	def __init__(self):
		self.__timer = eTimer()
		self.__timer.callback.append(self.__testInfobar) if hasattr(self.__timer, 'callback') else setattr(self, '_tconn', self.__timer.timeout.connect(self.__testInfobar))
		self.InfobarInstance = None
		self.orgItemHeight=None
		self.orgItemHeightHigh=None
		
		self.DMMskin=""
		currSkin = config.skin.primary_skin.getValue()
		if "Default-HD" in currSkin or currSkin=="skin.xml":
			self.DMMskin="Default-HD"
		elif "Default-FHD" in currSkin:
			self.DMMskin="Default-FHD"
		
	def __testInfobar(self):
		if Screens.InfoBar.InfoBar.instance is not None:
			self.__timer.stop()
			del self.__timer
			
			self.InfobarInstance = Screens.InfoBar.InfoBar.instance
			#InfobarOffset
			#Orgwerte sichern
			self.INFOBAR_SIZE = self.InfobarInstance.instance.size()
			self.INFOBAR_POSITION = self.InfobarInstance.instance.position()
			self.setInfobarOffset()
			#Offset für Channelliste
			offset=0
			if self.DMMskin=="Default-HD":
				offset=gpconfset.gwidgets.channellist_offset_hd.getValue()
			elif self.DMMskin=="Default-FHD":
				offset=gpconfset.gwidgets.channellist_offset_fhd.getValue()
			if offset>0:
				self.setChannelSelection(offset)
			
	def CheckInfobar(self):
		self.__timer.start(500)
		
	def setInfobarOffset(self):
		if self.InfobarInstance is not None:
			x = self.INFOBAR_POSITION.x() + gpconfset.gwidgets.infobar_offset_x.getValue()
			y = self.INFOBAR_POSITION.y() + gpconfset.gwidgets.infobar_offset_y.getValue()
			Log.i("setInfobarOffset %dx%d" %(x,y))
			self.InfobarInstance.instance.move(ePoint(x, y))
			
	def setChannelSelection(self,offset):
		if self.InfobarInstance is not None and self.DMMskin!="":
			try:
				serList = self.InfobarInstance.servicelist.servicelist
				tlf = TemplatedListFonts()
				if serList and tlf:
					#Orgwerte sichern
					if self.orgItemHeight==None and self.orgItemHeightHigh==None:
						self.orgItemHeight = serList.itemHeight
						self.orgItemHeightHigh = serList.itemHeightHigh

					#0=AdditionalInfo, 1=Nummer, 2=Name, 3=Info
					serList.l.setFont(0, gFont(tlf.face(TemplatedListFonts.SMALL), tlf.size(TemplatedListFonts.SMALL)+offset))
					serList.l.setFont(1, gFont(tlf.face(TemplatedListFonts.MEDIUM), tlf.size(TemplatedListFonts.MEDIUM)+offset))
					serList.l.setFont(2, gFont(tlf.face(TemplatedListFonts.BIG), tlf.size(TemplatedListFonts.BIG)+offset))
					serList.l.setFont(3, gFont(tlf.face(TemplatedListFonts.SMALL), tlf.size(TemplatedListFonts.SMALL)+offset))
					#Einzelnen Variablen setzen
					serList.serviceNameFont = gFont(tlf.face(TemplatedListFonts.BIG), tlf.size(TemplatedListFonts.BIG)+offset)
					serList.serviceInfoFontHeight = tlf.size(TemplatedListFonts.SMALL)+offset
					serList.serviceInfoHeight = serList.serviceInfoFontHeight + serList._componentSizes.get(serList.KEY_SERVICE_INFO_HEIGHT_ADD, 6)
					serList.additionalInfoFont = gFont(tlf.face(TemplatedListFonts.SMALL), tlf.size(TemplatedListFonts.SMALL)+offset)
					#Listhoehe
					serList.itemHeight = self.orgItemHeight+offset
					serList.itemHeightHigh = self.orgItemHeightHigh+offset
					serList.l.setItemHeight(serList.itemHeight)

					#damit die Werte uebernommen werden Mode noch einmal setzen
					serList.setMode(serList.mode)
					Log.i("setChannellistOffset %d for skin %s" %(offset,self.DMMskin))
			except Exception as e:
				Log.e(e)
			
mEInfobar = EInfobar()
