# -*- coding: utf-8 -*-
from gHWtools import *
from gHWtools import _
from gVersion import gVersion
from Plugins.GP4.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP4.geminicomm.geminitools import getNetworkdevices, getDefaultInfos, getInputDevices, AudioDevices, getUSBDevices

from Components.NimManager import nimmanager
from Components.FanControl import fancontrol
from Components.About import about

from enigma import eDVBCI_UI, eDVBCIInterfaces

class gHWInfo(GPTileListScreen):
	def __init__(self, session):
		GPTileListScreen.__init__(self, session, "gcommanderlist_list_8_1")
		hotplugevents.addCallback(self.__callback)
		
	def InternExit(self,restart=False, force=False):
		hotplugevents.removeCallback(self.__callback)
		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul("Plugins.GP4.geminicomm.TileListScreen",GHWMDEBUG)
		cleanModul(__name__,GHWMDEBUG)
		
	def firstStart(self):
		self["LogoSpinner"].setPixmap(myLoadPixmap("gpicon_devicesinfo.svg", GHWM_IMAGES))
		self["HighlightTitle"].setText("%s %s v%s" %(_("Hardware"),_("Info"),gVersion))
		self.afterMakeScreen()
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["Icon2"].hide()
		self["Icon3"].hide()
		self.__filllist()
		
	def KeyYellow(self):
		pass
	
	def __callback(self, data=None):#callback vom Thread
		if data and len(data)==2:
			self.__filllist()
			
	def __filllist(self):
		self.itemlist=[]
		#System
		infos = getDefaultInfos()
		if 'Hostname' in infos and 'Uptime' in infos and 'Uname' in infos:
			entry={"pic":myLoadPixmap("dev_system.svg",GHWM_IMAGES)}
			entry['text0']="%s: %s     %s: %s" %(_("Hostname"),infos['Hostname'],_("Uptime"),infos['Uptime'])
			entry['text1']="OS: %s" %infos['Uname']
			entry['text1']+="     DreamOS: %s     Image: %s" %(about.getEnigmaVersionString(), about.getImageVersionString())
			self.itemlist.append(entry)
		#CPU
		if 'CPU-Count' in infos and 'CPU-Name' in infos and 'BogoMIPS' in infos and 'Load' in infos:
			entry={"pic":myLoadPixmap("dev_cpu.svg",GHWM_IMAGES)}
			entry['text0']="%s: %s     %s: %s" %(_("CPU"),infos['CPU-Name'],_("Processors"), infos['CPU-Count'])
			entry['text1']="BogoMIPS: %s     load average (1,5,15min):%s" %(infos['BogoMIPS'],infos['Load'])
			self.itemlist.append(entry)
		#Speicher
		if 'MemTotal' in infos and 'MemFree' in infos and 'Buffers' in infos:
			entry={"pic":myLoadPixmap("dev_memory.svg",GHWM_IMAGES)}
			entry['text0']="%s: RAM" %_("Memory")
			entry['text1']="Ram   total: %s     free: %s     buffer: %s" %(infos['MemTotal'],infos['MemFree'],infos['Buffers'])
			if 'SwapTotal' in infos and 'SwapFree' in infos:
				entry['text1']+="     Swap  total: %s     free: %s" %(infos['SwapTotal'],infos['SwapFree'])
			self.itemlist.append(entry)
		#netzwerk
		for x in getNetworkdevices():
			entry={}
			entry['text0']="%s: %s (%s)" %(_("Network"),x['dev'], x['mac'])
			if x['ip']:
				entry['text0']+="     IP: %s" %x['ip']
			entry['text1']="Flags: %s" %x['flags']
			if x["dev"].startswith("wlan") or x["dev"].startswith("wifi"):
				entry["pic"]=myLoadPixmap("dev_wlan.svg",GHWM_IMAGES)
			else:
				entry["pic"]=myLoadPixmap("dev_network.svg",GHWM_IMAGES)
			self.itemlist.append(entry)
		#Block
		for x in getBlockDevices():
			if x.get('Typ')=="disk":
				if 'Subsystems' in x:
					sub=x['Subsystems']
					if sub.startswith("block:mtd:"):
						continue
					#print x
					entry={"pic":myLoadPixmap("dev_harddisk.svg",GHWM_IMAGES)}
					entry['text1']=""
					entry['text0']="%s: %s" %(_("SCSI-Device"), x.get('Name',""))
					#if 'Label' in x:
					#	entry['text1']+="%s: %s" %(_('Name'),x['Label'])
					if 'Size' in x:
						entry['text1']+="%s: %s" %(_('Size'),x['Size'])
						parts=len(x.get('children',[]))
						if parts:
							entry['text1']+="     %s: %d" %(_('Partition'), parts)
					
					if sub.startswith("block:scsi:platform"):
						entry['text0']+="     %s: SCSI-%s" %(_("Type"),_("Harddisk"))
					elif sub.startswith("block:scsi:usb"):
						entry['text0']+="     %s: SCSI-USB" %_("Type")
						entry["pic"]=myLoadPixmap("dev_usb.svg",GHWM_IMAGES)
					elif sub.startswith("block:mmc:"):
						if x.get('Name',"").startswith("mmcblk0"):
							entry['text0']+="     %s: Flash" %_("Type")
							entry["pic"]=myLoadPixmap("dev_memory.svg",GHWM_IMAGES)
						else:
							entry['text0']+="     %s: SD-Card" %_("Type")
							entry["pic"]=myLoadPixmap("dev_sdmmc.svg",GHWM_IMAGES)
					
					self.itemlist.append(entry)
		#USB
		for x in getUSBDevices():
			entry={}
			entry['text1']=""
			entry['pic']=myLoadPixmap("dev_usb.svg",GHWM_IMAGES)
			entry['text0']=_("USB-Device")
			if 'Driver' in x:
				driver=x['Driver']
				if driver=="hub":
					entry['text0']+=":     %s: HUB" %(_("Type"))
					entry['pic']=myLoadPixmap("dev_usb_hub.svg",GHWM_IMAGES)
				elif driver=="usb-storage":
					entry['text0']+=":     %s: Storage" %(_("Type"))
					entry['pic']=myLoadPixmap("dev_usb_stick.svg",GHWM_IMAGES)
				elif driver=="snd-usb-audio":
					entry['text0']+=":     %s: Sound" %(_("Type"))
					entry['pic']=myLoadPixmap("dev_usb_sound.svg",GHWM_IMAGES)
				elif driver=="usbhid":
					entry['text0']+=":     %s: HID" %(_("Type"))
					entry['pic']=myLoadPixmap("dev_usb_hid.svg",GHWM_IMAGES)
				elif driver=="btusb":
					entry['text0']+=":     %s: Bluetooth" %(_("Type"))
					entry['pic']=myLoadPixmap("dev_usb_bt.svg",GHWM_IMAGES)
			if 'Speed' in x:
				speed=x['Speed']
				if speed=="5000":
					entry['text1']="%s: 5Gbps     " %_("Speed")
				elif speed=="480":
					entry['text1']="%s: 480Mbps     " %_("Speed")
				else:
					entry['text1']="%s: 12Mbps     " %_("Speed")
			if 'Product' in x:
				entry['text1']+="%s: %s     " %(_("Product"), x['Product'])
			if 'Manufacturer' in x:
				entry['text1']+="%s: %s" %(_("Manufacturer"), x['Manufacturer'])
					
			self.itemlist.append(entry)
		#Bluetooth
		if GEMINIBTFOUND:
			from Plugins.GP4.geminibluetooth.gbluetoothtools import gBluetooth
			__bt=gBluetooth()
			for adapter, path in __bt.get_Adapters():
				entry={"pic":myLoadPixmap("dev_bluetooth.svg",GHWM_IMAGES)}
				entry['text0']="Bluetooth: "
				entry['text1']=""
				tpath = str(path).rsplit("/",1)
				if len(tpath)==2:
					entry['text0']+=str(tpath[1])
				text = __bt.get_adapter_property(adapter,"Alias")
				if text is None or text=="":
					text = __bt.get_adapter_property(adapter,"Name")
				entry['text0']+="     %s: %s" %(_("Name"),str(text))
				adr = __bt.get_adapter_property(adapter,"Address")
				if adr and adr!="":
					entry['text1'] += "%s: %s" %(_("Address"),str(adr))
				if __bt.get_adapter_property(adapter,"Powered")==1:
					entry['text1'] += "\t%s: %s" %(_("Status"),_("activated"))
				else:
					entry['text1'] += "\t%s: %s" %(_("Status"),_("deactivated"))
				if __bt.get_adapter_property(adapter,"Discoverable")==1:
					entry['text1'] += " %s %s" %(_("and"), _("visible"))
				else:
					entry['text1'] += " %s %s" %(_("and"), _("invisible"))
				self.itemlist.append(entry)
			del __bt
		#sound
		for x in AudioDevices():
			entry={"pic":myLoadPixmap("dev_sound.svg",GHWM_IMAGES)}
			entry['text0']= "%s (%s)" %(_("Audio-Device"),x.get("devname"))
			entry['text1']="%s: %s" %(_("Name"),x.get("name"))
			entry['text1']+="     %s: %s     %s: %s" %(_("Address"),x.get("addr"), _("Type"), x.get("type"))
			self.itemlist.append(entry)
			
		#Tuner
		for tuner in nimmanager.nimList():
			t = tuner.split(': ', 1)
			if len(t)>=2:
				entry={"pic":myLoadPixmap("dev_tuner.svg",GHWM_IMAGES)}
				entry['text0']=t[0]
				entry['text1']=t[1]
				self.itemlist.append(entry)
		#Lüfter
		if fancontrol.getFanCount():
			for count in range(fancontrol.getFanCount()):
				entry={"pic":myLoadPixmap("dev_fan.svg",GHWM_IMAGES)}
				entry['text0'] = _("Fun")
				entry['text1'] =  "%s: %d RPM" % (_("Speed"),fancontrol.getFanSpeed(count))
				entry['text1'] += "     %s: %dV" % (_("Voltage"),fancontrol.getVoltage(count))
				entry['text1'] += "     PWM: %d" % (fancontrol.getPWM(count))
				self.itemlist.append(entry)
				
		#ci-Modul
		NUM_CI=eDVBCIInterfaces.getInstance().getNumOfSlots()
		if NUM_CI > 0:
			for slot in range(NUM_CI):
				entry={"pic":myLoadPixmap("dev_cimodul.svg",GHWM_IMAGES)}
				entry['text1'] = ""
				entry['text0'] = _("CI-Slot %d") %(slot+1)
				state = eDVBCI_UI.getInstance().getState(slot)
				if state == 0:
					entry['text1'] =  _("no module found")
				elif state == 1:	
					entry['text1'] = _("init modules")
				elif state == 2:
					entry['text1'] = eDVBCI_UI.getInstance().getAppName(slot)
				self.itemlist.append(entry)
				
		EV_KEY=1
		EV_REP=2
		EV_REL=4
		EV_LED=8
		EV_ABS=16
		EV_MSC=32
		EV_PWR=64
		for x in getInputDevices():
			entry={"pic":myLoadPixmap("dev_unknown.svg",GHWM_IMAGES)}
			entry['text0']="%s" %(_("Input-Device"))
			entry['text1']="%s: %s     %s: %s" %(_("Name"),x['name'],_("Address"),x['dev'])
			caps=x['caps']
			if caps:
				entry['text0']+= "     ("
				if (caps & EV_KEY):
					entry['text0']+= " %s" %_("Keyboard")
					entry['pic']=myLoadPixmap("dev_keyboard.svg",GHWM_IMAGES)
				if (caps & EV_REL):
					entry['text0']+= " %s" %_("Mouse")
					entry['pic']=myLoadPixmap("dev_mouse.svg",GHWM_IMAGES)
				
				if x['name'].lower().find("remote control")>=0 and x['name'].lower().find("bluetooth")==-1:
					entry['pic']=myLoadPixmap("dev_ir.svg",GHWM_IMAGES)
					entry['text0']+=" %s" %_("Infrared")
					
				if x['name'].lower().find("bluetooth")>=0:
					entry['text0']+= " %s" %_("Bluetooth")
				entry['text0']+= " )"
			self.itemlist.append(entry)

		self.WidgetList.clear()
		self.fillWidgetList()

	def setScreenIcons(self,item):
		self.setLCDWidgets("PictureLCD",item.get('pic'))
		self.setLCDWidgets("LabelLCDTitle",item.get('text0',""))
		
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=None):
		if widget_title:
			return
		#Log.e("%s %s %s %s %s %s %r" %(widget_title, widget_info, widget_text_list, widget_desc_list, widget_pic, widget_symbol, widget_rating))
		if widget_pic:
			self[widget_pic].setPixmap(item['pic'])
			self[widget_pic].show()
		if widget_text_list:
			self[widget_text_list].setText(item['text0'])
			self[widget_text_list].show()
		if widget_desc_list:
			self[widget_desc_list].setText(item['text1'])
			self[widget_desc_list].show()
