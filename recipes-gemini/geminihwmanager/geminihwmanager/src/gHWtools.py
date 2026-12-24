# -*- coding: utf-8 -*-
from Plugins.GP4.geminicomm.gcommtools import *
from Plugins.GP4.geminilocale.gLocale import _

from Components.config import config
from Tools.Log import Log
from Tools import Notifications
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from Tools.LoadPixmap import LoadPixmap
from Tools.HardwareInfo import HardwareInfo
from Tools import Notifications
from Screens.MessageBox import MessageBox
from enigma import eDeviceEventManager, ePythonMessagePump, eTimer, eSize

GHWMDEBUG=0
GHWM_PATH = resolveFilename(SCOPE_PLUGINS, "GP4/geminihwmanager/")
GHWM_IMAGES = GHWM_PATH + "images/"
GHWM_NOTIFICATIONID = 'gHotplugID'

#----------------------------Routinen-------------------------------------

def getFilesystemOptions(dev,select=None):
	olist=[]
	try:
		fslist = getFilesystems()
		if "ext4" in fslist and (select==None or "ext4"==select):
			entry={}
			entry['name']="ext4"
			entry['typ']="Linux"
			entry['tools-package']="e2fsprogs-tune2fs"
			if pathExists("/sbin/mkfs.ext4"):
				entry['mkfs']="/sbin/mkfs.ext4 -F -m0 -O dir_index /dev/%s" %dev['Name']
				entry['mkfs-large']="/sbin/mkfs.ext4 -F -m0 -O dir_index -T largefile /dev/%s" %dev['Name']
			if pathExists("/sbin/fsck.ext4"):
				entry['fsck']="/sbin/fsck.ext4 -f -p -v /dev/%s" %dev['Name']
			if pathExists("/sbin/tune2fs"):
				entry['tools']="/sbin/tune2fs -L '%s' /dev/%s" %(dev.get('Label') or "",dev['Name'])
			olist.append(entry)
		if "ext3" in fslist and (select==None or "ext3"==select):
			entry={}
			entry['name']="ext3"
			entry['typ']="Linux"
			entry['tools-package']="e2fsprogs-tune2fs"
			if pathExists("/sbin/mkfs.ext3"):
				entry['mkfs']="/sbin/mkfs.ext3 -F -m0 -O dir_index /dev/%s" %dev['Name']
				entry['mkfs-large']="/sbin/mkfs.ext4 -F -m0 -O dir_index -T largefile /dev/%s" %dev['Name']
			if pathExists("/sbin/fsck.ext3"):
				entry['fsck']="/sbin/fsck.ext3 -f -p -v /dev/%s" %dev['Name']
			if pathExists("/sbin/tune2fs"):
				entry['tools']="/sbin/tune2fs -L '%s' /dev/%s" %(dev.get('Label') or "",dev['Name'])
			if select==None or entry['name']==select:
				olist.append(entry)
		if "xfs" in fslist and (select==None or "xfs"==select):
			entry={}
			entry['name']="xfs"
			entry['typ']="Linux"
			entry['tools-package']="xfsprogs"
			if pathExists("/sbin/mkfs.xfs"):
				entry['mkfs']="/sbin/mkfs.xfs -f -m crc=0 /dev/%s" %dev['Name']
			if pathExists("/sbin/xfs_repair"):
				entry['fsck']="/sbin/xfs_repair /dev/%s" %dev['Name']
			if pathExists("/usr/sbin/xfs_admin"):
				entry['tools']="/usr/sbin/xfs_admin -L '%s' /dev/%s" %(dev.get('Label') or "",dev['Name'])
			if select==None or entry['name']==select:
				olist.append(entry)
		if "vfat" in fslist and (select==None or "vfat"==select):
			entry={}
			entry['name']="vfat"
			entry['typ']="DOS"
			entry['tools-package']="dosfstools"
			if pathExists("/sbin/mkfs.vfat"):
				entry['mkfs']="/sbin/mkfs.vfat /dev/%s" %dev['Name']
			if pathExists("/sbin/fsck.fat") or pathExists("/usr/sbin/fsck.fat"):
				entry['fsck']="fsck.fat -a /dev/%s" %dev['Name']
			if pathExists("/sbin/fatlabel") or pathExists("/usr/sbin/fatlabel"):
				entry['tools']="fatlabel /dev/%s '%s'" %(dev['Name'], dev.get('Label') or "")
			if select==None or entry['name']==select:
				olist.append(entry)
		if "ntfs" in fslist and (select==None or "ntfs"==select):
			entry={}
			entry['name']="ntfs"
			entry['typ']="Windows"
			entry['tools-package']="ntfsprogs"
			if pathExists("/sbin/mkfs.ntfs"):
				entry['mkfs']="/sbin/mkfs.ntfs -Q /dev/%s" %dev['Name']
			if pathExists("/usr/bin/ntfsfix"):
				entry['fsck']="/usr/bin/ntfsfix /dev/%s" %dev['Name']
			if pathExists("/usr/sbin/ntfslabel"):
				entry['tools']="/usr/sbin/ntfslabel -f /dev/%s '%s'" %(dev['Name'], dev.get('Label') or "")
			if select==None or entry['name']==select:
				olist.append(entry)
		if "swap" in fslist and (select==None or "swap"==select):
			entry={}
			entry['name']="swap"
			entry['typ']="Swap"
			if pathExists("/sbin/mkswap"):
				entry['mkfs']="/sbin/mkswap /dev/%s" %dev['Name']
			if select==None or entry['name']==select:
				olist.append(entry)
			
	except Exception, e:
		Log.e(e)
	return olist
	
def ReadSys(devpath, what):
	filename="/sys" + devpath + "/" + what
	if pathExists(filename):
		try:
			return open(filename,'r').read().strip()
		except Exception, e:
			Log.e(e)
	return ""

def SwapOFF(dev):
	return commands.getstatusoutput("swapoff /dev/" + dev)
	
def NewFsLabel(cmd):
	val = commands.getstatusoutput(cmd)
	if val and len(val)==2 and val[0]!=0:
		Log.e(val[1])
	return val
	
def removeOldMountpoint(mp):
	if mp=="[SWAP]":
		return
	try:
		if isMount(mp):
			Log.i("is mounted %s" %mp)
			return
		found=0
		for x in os.listdir(mp):
			found+=1
		if found==0:
			pathRemove(mp)
			Log.i("delete %s" %mp)
		else:
			Log.i("not clean %s" %mp)
	except Exception, e:
		Log.e(e)
	
def getSmartclt(dev):
	path="/dev/"+dev['Name']
	Log.i("status %s" %path)

	temperature = 0
	reallocatedSectors = 0
	health = False
	try:
		val = commands.getstatusoutput("smartctl -A -H %s" %path)
		if val and len(val)==2:
			for x in val[1].strip().split("\n"):
				parts = x.split()
				if len(parts)>=9 and parts[0] == "194":#194 is the temperature value id
					temperature = int(parts[9])
				if len(parts)>=9 and parts[0] == "5": #5 is reallocated sectors
					reallocatedSectors = int(parts[9])
				if len(parts)>=6 and parts[5] == "PASSED":#overall-health
					health=True
	
	except Exception, e:
		Log.e(e)

	if health==False:
		return 1,"CRITICAL: device does not pass health status"
	if reallocatedSectors > 0:
		return 2,"CRITICAL: number of bad sectors (%d) exceeds warning threshold" % reallocatedSectors
	return 0, _("Device is functional and stable (temperature: %d, bad sectors: %d)") %(temperature, reallocatedSectors)
	
def SwapUsed():
	try:
		file = open("/proc/swaps", 'r')
		lines = file.readlines()
		file.close()
		if len(lines)>1:
			return True
	except Exception, e:
		Log.e(e)
	return False
	
def GetUncompressedSize(gzfile):
	try:
		import gzip
		fileobj = open(gzfile, 'r')
		fileobj.seek(-8, 2)
		crc32 = gzip.read32(fileobj)
		isize = gzip.read32(fileobj)  # may exceed 2GB
		fileobj.close()
		return isize
	except Exception, e:
		Log.e(e)
	return 0
	
def GetUbootPara():
	val=commands.getstatusoutput("%stools/fw_printenv bootcmd" %GHWM_PATH)
	if val and len(val) and val[0]==0:
		if val[1].find("bootcmd=run start_mmc_autoscript")==0:
			val=commands.getstatusoutput("%stools/fw_printenv start_mmc_autoscript" %GHWM_PATH)
			if val and len(val) and val[0]==0:
				return True
	return False
	
def SetUbootPara(activ, image=""):
	if activ:
		Log.i("set activ image=%s" %image)
		para=None
		if image.find("CoreELEC")==0 or image.find("Android")==0:
			para="if fatload mmc 0 ${loadaddr} autoexec.img; then autoscr ${loadaddr}; fi"
		elif image.find("Ubuntubionic")==0:
			para="if ext4load mmc 0:1 ${loadaddr} autoexec.img; then autoscr ${loadaddr}; fi"
		if para:
			val=commands.getstatusoutput("%stools/fw_setenv start_mmc_autoscript '%s'" %(GHWM_PATH,para))
			if val and len(val) and val[0]==0:
				para="run start_mmc_autoscript; run boot_from_flash; run recovery_from_flash;"
				val=commands.getstatusoutput("%stools/fw_setenv bootcmd '%s'" %(GHWM_PATH,para))
				if val and len(val) and val[0]==0:
					return True
		else:
			Log.e("Image Name not found (CoreELEC, Android or Ubuntubionic)")
	else:
		Log.i("set deactiv")
		para="run boot_from_flash; run recovery_from_flash;"
		val=commands.getstatusoutput("%stools/fw_setenv bootcmd '%s'" %(GHWM_PATH,para))
		if val and len(val) and val[0]==0:
			return True
	return False

#def getAllAudioDevices():
#	alist=[]
#	try:
#		if os.path.exists("/proc/asound/cards"):
#			file = open("/proc/asound/cards", 'r')
#			lines = file.readlines()
#			file.close()
#			for x in lines:
#				line = x.strip()
#				if len(line) and line[0].isdigit():
#					val=line.split(': ',1)
#					if len(val)>=2:
#						adr="hw:%s,0" %line[0]
#						entry={'addr':adr, 'name': val[1], 'type': "Hardware"}
#						alist.append(entry.copy())
#						entry.clear()
#		if os.path.exists("/etc/asound.conf"):
#			file = open("/etc/asound.conf", 'r')
#			text = file.read()
#			file.close()
#			listtext=text.split("pcm.")
#			for x in listtext:
#				endpos=x.find(" {")
#				if endpos>0:
#					addr=x[0:endpos]
#					name=None
#					startpos=x.find("description \"")
#					if startpos>0:
#						tmptext=x[startpos+13:]
#						endpos=tmptext.find("\"")
#						if endpos>0:
#							name=tmptext[:endpos]
#					
#					entry={'addr':addr, 'name': name or addr, 'type': "Virtual"}
#					alist.append(entry.copy())
#					entry.clear()
#	except Exception, e:
#		Log.e(e)
#	return alist

#--------------------------------MTP---------------------------
	
def mountMTPdevice(dev):
	mp="/media/mobile%s" %dev['Name']
	if CreateDir(mp)==None:
		Log.i(mp)
		ret = commands.getstatusoutput("simple-mtpfs --device %s '%s'" %(dev['Name'], mp))
		if ret[0]==0:
			dev['MountPoint']=mp
			capa, avail, used = getFSsize(mp)
			if capa>0:#kommt bei mtp falsch rum ???
				dev['Size'] = getHumanSize(capa)
		else:
			return ret[1]
	return None
		
def unmountMTPdevice(dev):
	mp=dev.get('MountPoint')
	if mp:
		Log.i(mp)
		ret = commands.getstatusoutput(cmd = "fusermount -u '%s'" %mp)
		if ret[0]==0:
			del dev['Size']
		return ret
	return (0,'')

def getSCSIStandby(dev):
	val = commands.getstatusoutput("smartctl -n never /dev/%s" %dev['Name'])
	if val and len(val) and val[0]==0 and len(val[1]):
		if val[1].find("Device is in STANDBY mode")>0:
			dev['Standby'] = True

def setSCSIStandby(dev):
	val = commands.getstatusoutput("hdparm -y /dev/%s" %dev['Name'])
	if val and len(val)==2 and val[0]==0:
		Log.i("set standby %s" %dev['Name'])
	else:
		Log.e("set standby %s" %dev['Name'])
		
def getBlockDevices(devname=""):
	blocklist=[]
	dreambox=HardwareInfo().get_device_name()
	try:
		def _ParseEntry(x,typ):
			entry={}
			entry['Typ'] = typ
			entry['Standby'] = False

			y=x.get('name')
			if y:
				entry['Name'] = str(y)
				if entry['Name']=="sr0":
					entry['Typ'] = "cd"
			y=x.get('size')
			if y:
				entry['Size'] = str(y)
			y=x.get('rm')
			if y:
				if int(y)==1:
					entry['Removable'] = int(y)
				else:#Sdcard auf entfernbar setzen
					if (dreambox=="dm920" or dreambox=="dm900" or dreambox=="one" or dreambox=="two") and entry['Name']=="mmcblk1":
						entry['Removable'] = 1
			y=x.get('fstype')
			if y:
				entry['FStype'] = str(y)
			y=x.get('mountpoint')
			if y:
				entry['MountPoint'] = str(y)
			y=x.get('label')
			if y:
				entry['Label'] = str(y)
			y=x.get('subsystems')
			if y:
				entry['Subsystems'] = str(y)
			y=x.get('ro')
			if y:
				if int(y)==1:
					entry['Readonly'] = int(y)
				else:#check für NTFS-3G
					if typ=="partition" and entry.get('FStype')=="ntfs":
						if ProcessRunning("mount.ntfs")==False:
							entry['Readonly'] = 1
			return entry
			
		val = commands.getstatusoutput("lsblk -J -o NAME,SIZE,RM,RO,FSTYPE,MOUNTPOINT,LABEL,SUBSYSTEMS " + devname)
		if val and len(val) and val[0]==0:
			jstr = readjson(val[1])
			if jstr:
				val=jstr.get('blockdevices')
				if val:
					for x in val:
						disk=_ParseEntry(x,"disk")#Parsen der Disk-Daten
						y=x.get('children')#Schauen ob Partitionen vorhanden sind
						if y:
							disk['children']=[]
							for z in y:
								part=_ParseEntry(z,"partition")#Partitionen parsen
								disk['children'].append(part.copy())
								part.clear()
						blocklist.append(disk.copy())
						disk.clear()
	except Exception, e:
		Log.e(e)
		
	for dev in blocklist:
		if dev.get('Subsystems'):
			if dev['Subsystems'].find("block:scsi:platform")==0:
				getSCSIStandby(dev)
			
	return blocklist
#----------------------------Events von Enigma----------------------------------

class gHotplug(object):
	SUBSYSTEM=0
	DEVTYPE=1
	DEVNAME=2
	def __init__(self):
		Log.i("starting")
		self.__eventManager = eDeviceEventManager()
		self.__conn = self.__eventManager.event.connect(self.__hotplugEvent)
		self.__eventManager.addSubsystemFilter("block")
		self.__eventManager.addSubsystemFilter("usb")
		self.__eventManager.addSubsystemFilter("net")
		self.__eventManager.addSubsystemFilter("input")
		self.__eventManager.addSubsystemFilter("bluetooth")
		self.__eventManager.addSubsystemFilter("sound")
		self.__eventManager.addSubsystemFilter("fuse")
		self.__eventManager.monitor()
		self.__eventManager.trigger()
		
		self.Timer = eTimer()#Damit die Infos erstmal gesammelt werden
		self.Timer_conn = self.Timer.timeout.connect(self.__showInfos)
		
		self.__dev={}#Das Gerät ansich
		self.__devname={}#Was in dem Gerät enthalten ist
		self.__devdiskevent={}#Um einfache DiskEvents zu setzen
		self.__devusbevent={}#Um einfache UsbEvents zu setzen
		self.__gbrowserHWNotifier=[]#NotifierListe
		self.PluginRunning=False#Damit keine Infobar-Nachrichten ausgelöst werden
		self.__Firststart=True#Damit die ganzen Changed nicht beim Start angezeigt werden
		self.PluginRunning=False
		self.mtpFound=False

	def stop(self):
		Log.i()
		self.__conn = None
		self.__eventManager = None

# ------------------Events------------------------------

	def startCallbackEvent(self,msg):
		for callback in self.__gbrowserHWNotifier:
			try:
				if callable(callback):
					callback(msg)
			except Exception as e:
				Log.e("%s in %s"%(e,callback))
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__gbrowserHWNotifier.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__gbrowserHWNotifier.remove(callback)
		except Exception as e:
			Log.e("%s in %s"%(e,callback))
			
# ------------------Routinen------------------------------
		
	def __showInfos(self):
		#Callback auslösen und Mount
		for dev in self.__devdiskevent.keys():
			action=self.__devdiskevent[dev]
			if action=="add" or action=="change":
				for blockdev in getBlockDevices(dev):
					self.gMount(blockdev)#Disk mounten
					if 'children' in blockdev:
						for part in blockdev['children']:
							self.gMount(part)#Partition mounten
				#print "test+++++++++++++++++++++++++++++++++++++"
			self.startCallbackEvent(("UpdateDisk",(action,dev)))
		for dev in self.__devusbevent.keys():
			action=self.__devusbevent[dev]
			if action=="add" or action=="remove":
				self.startCallbackEvent(("UpdateUsb",(action,dev)))

		
		#Nur für die Anzeige
		text=""
		try:
			if gpconfset.ghwmanger.new_devices.getValue():
				for key in self.__devname.keys():
					text+="\n" + self.__devname[key]+ "\n"
					for devkey in self.__dev.keys():
						if key:
							if devkey.find(key)==0:
								if self.__dev[devkey][self.SUBSYSTEM]=="net":
									text+="%s" %_("Network Adapter")
									if self.__dev[devkey][self.DEVTYPE]!="":
										text+=" (%s)" %self.__dev[devkey][self.DEVTYPE]
									text+="\n"
								if self.__dev[devkey][self.SUBSYSTEM]=="input":
									text+="%s\n" %_("New Input-Device found.")
								if self.__dev[devkey][self.SUBSYSTEM]=="sound":
									text+="%s\n" %_("New Sound-Device found")
								if self.__dev[devkey][self.SUBSYSTEM]=="bluetooth":
									text+="%s" %_("New Bluetooth-Device found")
									if self.__dev[devkey][self.DEVTYPE]!="":
										text+=" (%s)" %self.__dev[devkey][self.DEVTYPE]
									text+="\n"
								if self.__dev[devkey][self.DEVNAME]!="":
									text+="%s\n" %self.__dev[devkey][self.DEVNAME]
		except Exception as e:
			Log.e(e)
						
		self.__dev.clear()
		self.__devname.clear()
		self.__devdiskevent.clear()
		self.__devusbevent.clear()
		#Log.e(text)
		if self.PluginRunning==False and self.__Firststart==False and text!="":
			Notifications.AddNotificationWithID(GHWM_NOTIFICATIONID, MessageBox, text, type = MessageBox.TYPE_INFO, timeout=10)
		self.__Firststart=False

	def __hotplugEvent(self, v):
		subsystem = v.get('SUBSYSTEM')
		action = v.get('ACTION')
		devname = v.get('DEVNAME')
		devpath = v.get('DEVPATH')
		devtype = v.get('DEVTYPE')
		#print "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
		#print "aaa",subsystem
		#print "aaa",action
		#print "aaa",devpath
		#print "aaa",devname
		#print "aaa",devtype
		#if devname and (devname.startswith("/dev/boot") or devname.startswith("/dev/env") or devname.startswith("/dev/reserved") or devname.startswith("/dev/recovery")):
		#	return
				
		#Für Event und Anzeige
		if action=="remove" and devtype=="disk":
			self.__devdiskevent[devname]=action
			self.__devname[devname]=_("remove storage devices")
			self.Timer.start(2000,True)
		elif action=="change" and devtype=="disk" and devname!="/dev/mmcblk0":
			self.__devdiskevent[devname]=action
			if gpconfset.ghwmanger.media_change.getValue():
				self.__devname[devname]=_("change storage devices")
			self.Timer.start(2000,True)
		elif action=="add" and devtype=="disk":
			self.__devdiskevent[devname]=action
			self.Timer.start(2000,True)
		elif action=="remove" and devtype=="usb_device":
			self.mtpFound=False
			self.__devusbevent[devname]=action
		elif action=="add" and devtype=="usb_device":
			if "MAJOR=189" in ReadSys(devpath,"uevent"):#189 = User space serial port control
				self.mtpFound=True
			self.__devusbevent[devname]=action
		elif action=="add" and subsystem=="net" and "/tun" in devpath:
			self.__devname[devname]= "%s (%s)" %(_("new network devices"),_("Tunnel"))
			self.Timer.start(2000,True)
		elif action=="add" and subsystem=="bluetooth" and devtype=="host":
			self.__devname[devname]= "%s (%s)" %(_("new bluetooth devices"),devtype)
			self.Timer.start(2000,True)
		elif action=="change" and devtype=="usb_interface":#für Drucker
			if "usblp" in ReadSys(devpath,"uevent"):
				Log.i("Printer found")
				commands.getstatusoutput("systemctl restart dreamlpd")

		#Für Anzeige
		if action=="add":
			if devtype=="usb_device":#erste Instanz
				self.__devname[devpath]=ReadSys(devpath,"product")
				self.Timer.start(2000,True)
			elif devtype=="disk":#dann testen ob disk
				if len(self.__devname)==0:
					if gpconfset.ghwmanger.media_new.getValue():
						self.__devname[devpath]=ReadSys(devpath,"product")
				tsize=ReadSys(devpath,"size")
				size = 0
				if tsize!="":
					size = int(tsize) * 512 / 1000 / 1000
				tstr = "%s (%dMB)" %(_("Storage devices"), size)
				self.__dev[devpath]=[subsystem,devname,tstr]
				self.Timer.start(2000,True)
			elif devtype=="usb_interface":#oder USB-Interface
				self.__dev[devpath]=["","",""]
				self.Timer.start(2000,True)
				if "usblp" in ReadSys(devpath,"uevent"):
					Log.i("Printer found")
					commands.getstatusoutput("systemctl restart dreamlpd")
			elif devtype=="partition":#Partitionen ignorieren
				pass
			else:
				for key in self.__dev.keys():#für usb
					#print key,devpath
					if devpath.find(key)==0:
						if subsystem!="None":
							self.__dev[key][self.SUBSYSTEM]=subsystem
							if devtype!="None":
								self.__dev[key][self.DEVTYPE]=devtype
							if devname!="None":
								self.__dev[key][self.DEVNAME]=devname

							self.__dev[key][self.DEVNAME]=ReadSys(devpath,"name")
				self.Timer.start(2000,True)

	def gMount(self,dev,extern=False):
		if 'FStype' in dev and dev.get('MountPoint')==None:
			#Log.e(dev)
			if dev['Name'].find("mmcblk1")==0 and gpconfset.ghwmanger.mountsdcard.value==False:
				Log.i("SD-Card %s deactivated" %dev['Name'])
				return (1,'Mount of SD-Card not activated')
			if dev['FStype'] in getFilesystems():
				mp=dev['Name']
				path="/dev/"+dev['Name']
				fsopt="-t " + dev['FStype']
				
				if 'Label' in dev and dev['Label'] and dev['Label']!="/":
					mp=dev['Label']
				mp="/media/"+mp
				if gpconfset.ghwmanger.autoswap.value or extern:
					if dev['FStype']=="swap" and SwapUsed()==False:
						Log.i("mount swap %s" %path)
						val=commands.getstatusoutput("swapon "+path)
						if val[0]==0:
							dev['MountPoint']="[SWAP]"
						return val
				
				if gpconfset.ghwmanger.automount.value or extern:
					if isMount(mp)==False:
						if CreateDir(mp)==None:
							Log.i("mount %s %s %s" %(fsopt,path,mp))
							val = MountCommand(path,mp,fsopt)
							if val[0]==0:
								dev['MountPoint']=mp
							return val
					else:
						Log.w("mountpoint used")
						mp="/media/"+dev['Name']
						if isMount(mp)==False:
							if CreateDir(mp)==None:
								Log.i("mount %s %s %s" %(fsopt,path,mp))
								val = MountCommand(path,mp,fsopt)
								if val[0]==0:
									dev['MountPoint']=mp
								return val
			else:
				Log.e("filesystem not found %s" %dev['Name'])
		return (0,'')
		
	def gEject(self,dev):
		if 'Removable' in dev:
			if dev['Typ']=="disk" or dev['Typ']=="cd":
				#Log.e(dev)
				if 'MountPoint' in dev:
					if dev.get('MountPoint')=="[SWAP]":
						ret=SwapOFF(dev.get('Name'))
					else:
						ret=UnMountCommand(dev['MountPoint'])
					if ret[0]!=0:
						return ret
					else:
						removeOldMountpoint(dev['MountPoint'])
				if 'children' in dev:
					for part in dev['children']:
						if 'MountPoint' in part:
							if part.get('MountPoint')=="[SWAP]":
								ret=SwapOFF(part.get('Name'))
							else:
								ret=UnMountCommand(part['MountPoint'])
							if ret[0]!=0:
								return ret
							else:
								removeOldMountpoint(part['MountPoint'])
		return (0,'')

	def getMTPdevices(self):
		mtplist=[]
		try:
			val = commands.getstatusoutput("simple-mtpfs -l")
			if val and len(val)==2 and val[0]==0:
				for x in val[1].strip().split("\n"):
					dev = x.split(": ")
					if dev and len(dev)==2:
						entry={}
						mp="/media/mobile"+dev[0]
						entry['Typ'] = "mtp"
						entry['Standby'] = False
						entry['Name'] = dev[0]
						entry['Label'] = dev[1]
						entry['FStype'] = "mtpfs"
						mp="/media/mobile%s" %entry['Name']
						if isMount(mp):
							entry['MountPoint']=mp
							capa, avail, used = getFSsize(mp)
							if capa>0:
								entry['Size'] = getHumanSize(capa)
						
						mtplist.append(entry.copy())
						entry.clear()
		except Exception, e:
			Log.e(e)
		return mtplist

hotplugevents = gHotplug()

#-------------------------Thread-Func-----------------------

def _fsCheckFunc(pump, messages, kwargs):
	dev = kwargs["dev"]
	Log.i("check device /dev/%s" %dev['Name'])
	stime=time.time()
	text=""
	ret=False
	try:
		val = commands.getstatusoutput(kwargs["cmd"])#check
		if val and len(val)==2:
			if val[0]==0:
				text=val[1]
				ret=True
				if 'FStype' in dev and dev.get('MountPoint')==None:#wieder mounten nach check
					if dev['FStype'] in getFilesystems():
						hotplugevents.gMount(dev,True)
			else:
				text="ERROR!!!\n" + val[1]
			
	except Exception, e:
		Log.e(e)
	
	if time.time()-stime > 60:#Vorgang hat länger wie 1min gedauert. Meldung auf der Infobar ausgeben
		text = "%s (%s %s)" %(_("Background process finished"), _("Check filesystem"), dev['Name'])
		if hotplugevents.PluginRunning==False:
			Notifications.AddNotificationWithID(GHWM_NOTIFICATIONID, MessageBox, text, type = MessageBox.TYPE_INFO, timeout=20)
	return kwargs["func"],(ret,text)
	
def _fsFormatFunc(pump, messages, kwargs):
	dev = kwargs["dev"]
	Log.i("format device /dev/%s"%dev['Name'])
	stime=time.time()
	text=""
	ret=False
	try:
		val = commands.getstatusoutput(kwargs["cmd"])#Format
		if val and len(val)==2:
			if val[0]==0:
				text=val[1]
				ret=True
				if 'FStype' in dev and dev.get('MountPoint')==None:#wieder mounten nach format
					if dev['FStype'] in getFilesystems():
						ret = hotplugevents.gMount(dev,True)
						if ret[0]==0 and kwargs["moviedir"]:#movie dir erstellen wenn an
							CreateDir("/media/%s/movie" %dev['Name'])
			else:
				text="ERROR!!!\n" + val[1]
			
	except Exception, e:
		Log.e(e)
	
	if time.time()-stime > 60:#Vorgang hat länger wie 1min gedauert. Meldung auf der Infobar ausgeben
		t = "%s (%s %s)" %(_("Background process finished"), _("Formatting"), dev['Name'])
		if hotplugevents.PluginRunning==False:
			Notifications.AddNotificationWithID(GHWM_NOTIFICATIONID, MessageBox, t, type = MessageBox.TYPE_INFO, timeout=20)
	return kwargs["func"],(ret,text)

def _ddFunc(pump, messages, kwargs):
	imgfile = kwargs["imgfile"]
	dev = kwargs["dev"]
	blocksize = 1024*1024*4
	
	ext=getExtension(imgfile)
	if ext==".gz":#Wenn Paket dann entpacken
		try:
			import gzip
			messages.push((None,("dd",_("decompress File"))))
			pump.send(0)
			
			imgsize = GetUncompressedSize(imgfile)
			ifile = gzip.GzipFile(imgfile, 'rb')
			Log.i("decompress %s" %imgfile)
			imgfile=imgfile[0:len(imgfile)-3]
			ofile = open(imgfile,'wb')
			if ifile and ofile:
				wsize=0
				while 1:
					buf = ifile.read(blocksize)
					if not buf:
						break
					ofile.write(buf)
					wsize+=blocksize
					prozvalue = wsize*100/imgsize
					if prozvalue>=0 and prozvalue<=100:
						messages.push((None,("dd","%s %%d" %(_("decompress File"),prozvalue))))
					pump.send(0)
				ifile.close()
				ofile.close()
			
		except Exception, e:
			Log.e(e)
	
	imgsize=getFileSize(imgfile)
	Log.i("write image '%s' to device=/dev/%s size=%d"%(imgfile,dev['Name'],imgsize))

	try:
		wsize=0
		messages.push((None,("dd",_("Write image"))))
		pump.send(0)
		with open(imgfile, 'rb') as fsrc:
			with open('/dev/%s' %dev['Name'], 'wb') as dest:
				while 1:
					buf = fsrc.read(blocksize)
					if not buf:
						break
					dest.write(buf)
					wsize+=blocksize
					prozvalue = wsize*100/imgsize
					if prozvalue>=0 and prozvalue<=100:
						messages.push((None,("dd","%s %%d" %(_("Write image"),prozvalue))))
					pump.send(0)
		os.system("partprobe /dev/%s" %dev['Name'])
	except Exception, e:
		Log.e(e)
	return kwargs["func"],_("done")

#-------------------------Thread------------------------

from threading import Thread, Lock
from collections import deque
from enigma import ePythonMessagePump

killHWthread=False
def stopAllHWThread():
	global killHWthread
	killHWthread=True

class BackGroundHWThread(Thread):
	def __init__(self):
		Thread.__init__(self)
		self.__running = False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump_recv_msg_conn = self.__pump.recv_msg.connect(self.startCallbackEvent)
		self.__gHWNotifier=[]
#---------------callbacks-------------------------------------

	def startCallbackEvent(self,msg):
		data = self.__messages.pop()
		for callback in self.__gHWNotifier:
			try:
				if callable(callback):
					callback(data[1])
			except Exception as e:
				Log.e("%s in %s"%(e,callback))
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__gHWNotifier.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__gHWNotifier.remove(callback)
		except Exception as e:
			Log.e("%s in %s"%(e,callback))

#--------------------------------------------------------------

	def getRunning(self):
		return self.__running

	def add(self, item):
		self.__queue.push(item)
		if not self.__running:
			gcommevent.startEvents("BackGroundActions",True)
			self.__running = True
			self.start()

	def stop(self):
		Log.i()
		self.running = False
		self.__queue = ThreadQueue()
		
	def __ThreadStart(self, pump, messages, kwargs):
		if kwargs["func"]=="fsck":
			return _fsCheckFunc(pump, messages, kwargs)
		elif kwargs["func"]=="format":
			return _fsFormatFunc(pump, messages, kwargs)
		elif kwargs["func"]=="dd":
			return _ddFunc(pump, messages, kwargs)
	
	def run(self):
		global killHWthread
		while not self.__queue.empty():
			if not self.__running:
				break

			if killHWthread==True:
				break

			item = self.__queue.pop()
			self.__messages.push((item.callback, self.__ThreadStart(self.__pump, self.__messages, item.kwargs)))
			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)
		
		gcommevent.startEvents("BackGroundActions",False)
		if killHWthread==False:
			Thread.__init__(self)
		
backgroundhwthread = BackGroundHWThread()
