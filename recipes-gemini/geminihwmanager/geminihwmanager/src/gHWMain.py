# -*- coding: utf-8 -*-
from gHWtools import *
from gHWtools import _
from gVersion import gVersion
from Plugins.GP4.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP4.geminicomm.GeminiHelpScreens import GeminiSpinner, GeminiSetupSmall, GeminiCBox, GeminiTBox, startPackageInstall

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.Ipkg import Ipkg

from Screens.InputBox import InputBox

from Components.Ipkg import IpkgComponent
from Components.Input import Input
from Components.config import getConfigListEntry, NoSave, ConfigSelection, ConfigOnOff

from Tools.BoundFunction import boundFunction
from Tools import Notifications
from Tools.Log import Log

from enigma import eTimer
import os, commands
from shutil import copyfile

try:
	from Plugins.GP4.geminifilebrowser.gcommanderlist_files import GcommanderListFile
	GEMINFILEBROWSER=True
except:
	GEMINFILEBROWSER=False

class gHardwareManager(GPTileListScreen,GeminiSpinner):
	def __init__(self, session):
		self.skinname="gcommanderlist_list_8_1"
		GPTileListScreen.__init__(self, session, self.skinname)
		self.__mainPicture=myLoadPixmap("gpicon_devicemanager.svg", GHWM_IMAGES)
		GeminiSpinner.__init__(self,backgroundhwthread,self.__mainPicture)
		hotplugevents.addCallback(self.CheckBGAction)
		backgroundhwthread.addCallback(self.CheckBGAction)
		hotplugevents.PluginRunning=True
		
	def InternExit(self,restart=False, force=False):
		hotplugevents.PluginRunning=False
		backgroundhwthread.removeCallback(self.CheckBGAction)
		hotplugevents.removeCallback(self.CheckBGAction)
		#Immer
		del self.picLoads
		del self.picLoads_conn
		self.close(restart,self.session)
		cleanModul("Plugins.GP4.geminicomm.TileListScreen",GHWMDEBUG)
		cleanModul(__name__,GHWMDEBUG)
		
	def firstStart(self):
		self.setSpinnerLogo()

		self.__pic_harddisk=myLoadPixmap("dev_harddisk.svg",GHWM_IMAGES)
		self.__pic_stick=myLoadPixmap("dev_usb_stick.svg",GHWM_IMAGES)
		self.__pic_memory=myLoadPixmap("dev_memory.svg",GHWM_IMAGES)
		self.__pic_sdmmc=myLoadPixmap("dev_sdmmc.svg",GHWM_IMAGES)
		self.__pic_dvd=myLoadPixmap("dev_dvd_br.svg",GHWM_IMAGES)
		self.__pic_mount=myLoadPixmap("mounted.svg",GHWM_IMAGES)
		self.__pic_umount=myLoadPixmap("unmounted.svg",GHWM_IMAGES)
		self.__pic_mtp=myLoadPixmap("dev_phone.svg",GHWM_IMAGES)

		self.afterMakeScreen()

		self["Icon0"].setPixmap(myLoadPixmap("remove_red.svg", GCOMM_IMAGES))
		self["Icon1"].setPixmap(myLoadPixmap("add_green.svg", GCOMM_IMAGES))
		self["Icon2"].setPixmap(myLoadPixmap("media_eject_yellow.svg",GCOMM_IMAGES))
		self["Icon3"].setPixmap(myLoadPixmap("menu_blue.svg", GCOMM_IMAGES))
		self["IconInfo"].setPixmap(myLoadPixmap("ok_neutral.svg", GCOMM_IMAGES))
		self["Icon0"].hide()
		self["Icon1"].hide()
		self["Icon2"].hide()
		self["HighlightTitle"].setText("%s %s v%s" %(_("Hardware"),_("Manager"),gVersion))
		
		self.__readSettings(True)

#-------------------------------Blue------------------------------

	def ExternMenu(self,menu):
		item = self.getCurrentEntry()
		if item and not isinstance(item,CBackItem):
			if backgroundhwthread.getRunning()==False:
				if GEMINFILEBROWSER and "MountPoint" in item and item["MountPoint"]!="[SWAP]" and isMount(item["MountPoint"]):
					menu.append((_("open in File-Browser"),"openbrowser", item))
				if item['Typ']=="partition":
					menu.append((_("Formatting"),"format", item))
					if "FStype" in item and item["FStype"]!="swap":
						menu.append((_("Check filesystem"),"checkfilesystem", item))
						menu.append((_("Set new Label"),"newlabel", item))
					if "FStype" in item and item["FStype"]=="ntfs" and "Readonly" in item and item["Readonly"]==1:
						menu.append((_("Install NTFS-3G"), "ntfs3g", item))
				if item['Typ']=="disk":
					#menu.append((_("Write image") + " (img, img.gz, iso)","write_image",item))
					if item.get("Standby")==False and 'Subsystems' in item and item['Subsystems'].find("block:scsi:platform")==0:
						menu.append((_("Set standby"),"set_standby", item))
		if self.menuLevel=="main":
			menu.append((_("Delete empty mountpoints"), "clean"))
			menu.append((" ", "----"))
			menu.append((_("Settings"), "setup"))
		
	def ExtMenuCallback(self, what=None):
		if what[1]=="setup":
			list = []
			list.append(getConfigListEntry(_("Long exit button up one level"), gpconfset.ghwmanger.long_exit))
			list.append(getConfigListEntry(" "))
			list.append(getConfigListEntry(_("Swap mount automatically?"), gpconfset.ghwmanger.autoswap))
			list.append(getConfigListEntry(_("Partition mount automatically?"), gpconfset.ghwmanger.automount))
			list.append(getConfigListEntry(_("Show Flash-Memory?"), gpconfset.ghwmanger.showflash))
			list.append(getConfigListEntry(_("Show SD-Card?"), gpconfset.ghwmanger.showsdcard))
			list.append(getConfigListEntry(_("Mount SD-Card?"), gpconfset.ghwmanger.mountsdcard))
			list.append(getConfigListEntry(" "))
			if config.usage.setup_level.getValue()=="expert":
				list.append(getConfigListEntry("%s (%s)" %(_("blocking Enigma-Device-Manager"), _("Restart")), gpconfset.ghwmanger.blocking))
			list.append(getConfigListEntry(_("show new devices"), gpconfset.ghwmanger.new_devices))
			list.append(getConfigListEntry(_("show new storage devices"), gpconfset.ghwmanger.media_new))
			list.append(getConfigListEntry(_("show change storage devices"), gpconfset.ghwmanger.media_change))
			self.session.openWithCallback(self.__readSettings, GeminiSetupSmall, list, custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="format":
			dev=what[2]
			default="ext4"
			menu=[]
			for x in getFilesystemOptions(dev):
				if x.get('mkfs'):
					if x.get('name')==dev.get('FStype'):
						default=x.get('name')
					menu.append((x.get('name'), "%s (%s-%s)" %(x.get('name'),x.get('typ'),_("Filesystem"))))
			
			gpconfset.ghwmanger.temp0 = NoSave(ConfigSelection(default=default, choices=menu))
			gpconfset.ghwmanger.temp1 = NoSave(ConfigOnOff(default=False))
			gpconfset.ghwmanger.temp2 = NoSave(ConfigOnOff(default=False))
			list = []
			list.append(getConfigListEntry(_("select filesystem"), gpconfset.ghwmanger.temp0))
			list.append(getConfigListEntry(_("optimize for large files (only ext4)?"), gpconfset.ghwmanger.temp1))
			list.append(getConfigListEntry(_("create movie directory?"), gpconfset.ghwmanger.temp2))
			self.session.openWithCallback(boundFunction(self.__formatCallback,dev), GeminiSetupSmall, list, exText=_("Start"), custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="clean":
			try:
				for name in os.listdir("/media"):
					if name=="net" or name=="hdd" or name=="network":
						continue
					if isMount("/media/"+name):
						continue
					removeOldMountpoint("/media/"+name)
			except Exception, e:
				self.session.open(MessageBox, str(e), MessageBox.TYPE_ERROR)
		elif what[1]=="set_standby":
			setSCSIStandby(what[2])
		elif what[1]=="newlabel":
			dev=what[2]
			data=getFilesystemOptions(dev, dev["FStype"])
			if data and len(data)==1:
				options=data[0]
				if 'tools' in options:
					text=dev.get('Label') or "name"
					self.session.openWithCallback(boundFunction(self.__CallbackNewLabel, dev), InputBox, title=_("set new Label"), text=text, maxSize=False, visible_width = 56, type=Input.TEXT)
				elif 'tools-package' in options:
					self.session.openWithCallback(boundFunction(startPackageInstall, self.session, options['tools-package']), MessageBox, _("Install package") + "\n%s?" %(options['tools-package']))
				else:
					self.session.open(MessageBox, _("Filesystem tools not found!"), MessageBox.TYPE_ERROR)
		elif what[1]=="checkfilesystem":
			dev=what[2]
			data=getFilesystemOptions(dev, dev["FStype"])
			if data and len(data)==1:
				options=data[0]
				if 'fsck' in options:
					if dev.get('MountPoint')==None or self.gUnMount(dev):#unmount
						kwargs={'func':"fsck", 'dev':dev, 'cmd':options['fsck']}
						backgroundhwthread.add(ThreadItem(kwargs, self.nextSpinner()))
				elif 'tools-package' in options:
					self.session.openWithCallback(boundFunction(startPackageInstall, self.session, options['tools-package']), MessageBox, _("Install package") + "\n%s?" %(options['tools-package']))
				else:
					self.session.open(MessageBox, _("Filesystem tools not found!"), MessageBox.TYPE_ERROR)
		elif what[1]=="ntfs3g":
			dev=what[2]
			self.session.openWithCallback(boundFunction(startPackageInstall, self.session, "ntfs-3g"), MessageBox, _("Install package") + "\nntfs-3g?")
		elif what[1]=="openbrowser":#Raus in den Mountpunkt im Browser öffnen
			mp = what[2].get('MountPoint')
			if pathExists(mp):
				self.InternExit(mp)
	
	def __CallbackNewLabel(self,dev=None,nstr=None):
		if nstr and dev:
			if dev.get('MountPoint')==None or self.gUnMount(dev):#unmount
				oldname=dev.get('Label') or dev.get('Name')
				dev['Label']=nstr
				data=getFilesystemOptions(dev, dev["FStype"])
				if data and len(data)==1:
					cmd=data[0]['tools']
					ret = NewFsLabel(cmd)
					if ret[0]==0:
						self.gMount(dev)
					else:
						dev['Label']=oldname#wieder zurück da labeln nicht ging
						if ret[1]!="":
							self.session.open(MessageBox, ret[1], MessageBox.TYPE_ERROR, timeout=8)
			
			
	def __readSettings(self, what=None):
		if what:
			self.UseLongExit=gpconfset.ghwmanger.long_exit.getValue()
			self.__filllist()
			
	def __formatCallback(self, dev=None, what=None):
		if what==None:
			return
			
		if dev.get('MountPoint')==None or self.gUnMount(dev):#unmount
			fs=gpconfset.ghwmanger.temp0.getValue()
			large=gpconfset.ghwmanger.temp1.getValue()
			moviedir=gpconfset.ghwmanger.temp2.getValue()
			
			data=getFilesystemOptions(dev, fs)
			if data and len(data)==1:
				options=data[0]
				if 'mkfs' in options:
					dev['Label']=None
					dev['FStype']=fs
					cmd=options['mkfs']
					if large and 'mkfs-large' in options:
						cmd=options['mkfs-large']
					kwargs={'func':"format", 'dev':dev, 'cmd':cmd, "moviedir":moviedir}
					backgroundhwthread.add(ThreadItem(kwargs, self.nextSpinner()))
				else:
					self.session.open(MessageBox, _("Tool to create filesystem not found!"), MessageBox.TYPE_ERROR)

#----------------------------------------------------------------------

	def InternBGAction(self, data=None):#callback vom Thread
		Log.e(data)
		if data and len(data)==2:
			if data[0]=="UpdateDisk":
				self.__filllist()
			elif data[0]=="UpdateUsb" and hotplugevents.mtpFound:
				self.__filllist()
			elif data[0]=="fsck" or data[0]=="format":
				if len(data[1][1]):
					self.session.open(GeminiTBox, data[1][1], iconPic=self.__mainPicture, titletext=data[0], skinname="GeminiTBoxBig", custom_animation=searchAnimation("gcomm_text_box"))
				self.__filllist()
			elif data[0]=="dd":
				self["HighlightInfo"].setText(data[1])
		
	def __filllist(self,backval=None):
		if self.menuLevel=="main":
			self.itemlist=[]
			for item in getBlockDevices():
				if 'Subsystems' in item:
					if item['Subsystems'].find("block:mmc:")==0:
						if gpconfset.ghwmanger.showflash.value==False and item.get('Name',"").find("mmcblk0")==0:
							continue
						if gpconfset.ghwmanger.showsdcard.value==False and item.get('Name',"").find("mmcblk1")==0:
							continue
					elif item['Subsystems'].find("block:mtd:")==0:
						continue
				self.itemlist.append(item)
				
			self.itemlist.extend(hotplugevents.getMTPdevices())
			
			self.WidgetList.clear()
			
			if backval:
				Log.e(backval)
				self.fillWidgetList(False)
				self.NaviIndex=[0,0,0,-1]
				for key, data in self.WidgetList.items():#Backpositon suchen
					item=data["item"]
					if backval==item['Name']:
						self.NaviIndex=[key,data["p"],self.NaviIndex[2],self.NaviIndex[3]]
						break
				self.fillScreen()
			else:
				self.fillWidgetList()
		else:
			founditem=None
			for item in self.itemlist:
				if item.get('Name')==self.menuLevel and item.get('Typ')=="disk":
					founditem=item
					break

			if founditem:
				self.itemlist=[]
				self.itemlist.append(CBackItem(parent=self.menuLevel))
				for part in founditem.get('children',[]):
					self.itemlist.append(part)
				self.NaviIndex=[0,0,0,-1]
				self.WidgetList.clear()
				self.fillWidgetList()
				
	def setScreenIcons(self,item):
		if isinstance(item,CBackItem):
			self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic,GCOMM_IMAGES))
			self.setLCDWidgets("LabelLCDTitle",item.name)
		else:
			devPic=None
			if item.get('Typ')=="mtp":
				devPic=self.__pic_mtp
			if devPic==None and 'Subsystems' in item:
				sub=item['Subsystems']
				if sub.find("block:scsi:usb:")==0:
					devPic=self.__pic_stick
					if item.get('Typ')=="cd":
						devPic=self.__pic_dvd
				elif sub.find("block:mmc:")==0:
					devPic=self.__pic_memory
					if item.get('Name',"").find("mmcblk1")==0:
						devPic=self.__pic_sdmmc
			if not devPic:
				self.setLCDWidgets("PictureLCD",self.__pic_harddisk)
			else:
				self.setLCDWidgets("PictureLCD",devPic)
				
			devName=""
			if 'Subsystems' in item:
				sub=item['Subsystems']
				if sub.find("block:scsi:usb:")==0:
					devName=_("USB-Device")
				elif sub.find("block:scsi:platform")==0:
					devName=_("Harddisk")
				elif sub.find("block:mmc:")==0:
					devName=_("Internal memory")
					if item.get('Name',"").find("mmcblk1")==0:
						devName=_("SD-Card")
						
			if 'Label' in item:
				devName=item.get('Label')
			if not devName:
				devName = item.get('Name')
			else:
				devName += " (%s)" %item.get('Name',_("unknown"))
			self.setLCDWidgets("LabelLCDTitle",devName)
		
	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=None):
		#Log.e("%s %s %s %s %s %s %r" %(widget_title, widget_info, widget_text_list, widget_desc_list, widget_pic, widget_symbol, widget_rating))
		if isinstance(item,CBackItem):
			if widget_pic:
				self[widget_pic].setPixmap(myLoadPixmap(item.staticPic,GCOMM_IMAGES))
				self[widget_pic].show()
			if widget_text_list:
				self[widget_text_list].setText(item.name)
				self[widget_text_list].show()
			if self.menuLevel!="main":
				self["Icon3"].hide()
			return
		else:
			self["Icon3"].show()
			self["Icon2"].hide()
		
		if widget_pic:
			devPic=None
			if item.get('Typ')=="mtp":
				devPic=self.__pic_mtp
			if devPic==None and 'Subsystems' in item:
				sub=item['Subsystems']
				if sub.find("block:scsi:usb:")==0:
					devPic=self.__pic_stick
					if item.get('Typ')=="cd":
						devPic=self.__pic_dvd
				elif sub.find("block:mmc:")==0:
					devPic=self.__pic_memory
					if item.get('Name',"").find("mmcblk1")==0:
						devPic=self.__pic_sdmmc
			if not devPic:
				self[widget_pic].setPixmap(self.__pic_harddisk)
			else:
				self[widget_pic].setPixmap(devPic)
			self[widget_pic].show()
		if widget_text_list:
			devName=""
			if 'Subsystems' in item:
				sub=item['Subsystems']
				if sub.find("block:scsi:usb:")==0:
					devName=_("USB-Device")
				elif sub.find("block:scsi:platform")==0:
					devName=_("Harddisk")
				elif sub.find("block:mmc:")==0:
					devName=_("Internal memory")
					if item.get('Name',"").find("mmcblk1")==0:
						devName=_("SD-Card")
						
			if 'Label' in item:
				devName=item['Label']
			if devName=="":
				devName = item['Name']
			else:
				devName += " (%s)" %item['Name']
			self[widget_text_list].setText(devName)
			self[widget_text_list].show()
		if widget_desc_list:
			devExtra1=""
			if 'Size' in item:
				devExtra1 = "%s: %s     " %(_('Size'),item['Size'])
			if 'FStype' in item:
				devExtra1 += "%s: %s"%(_("Filesystem"),item['FStype'])
				if 'Readonly' in item:
					devExtra1 += " (ro)     "
				else:
					devExtra1 += " (rw)     "
			if 'MountPoint' in item:
				mp = item['MountPoint']
				devExtra1 += "%s: %s" %("Mountpoint",mp)
				
			self[widget_desc_list].setText(devExtra1)
			self[widget_desc_list].show()
		if widget_symbol:
			if 'MountPoint' in item:
				self[widget_symbol].setPixmap(self.__pic_mount)
				self[widget_symbol].show()
			else:
				self[widget_symbol].hide()
			
			if item.get('Typ')=="disk":
				for part in item.get('children',[]):
					if 'MountPoint' in part:
						self[widget_symbol].setPixmap(self.__pic_mount)
						self[widget_symbol].show()
						break
					
		if widget_title:
			if item.get('Typ')=="cd" or item.get('Typ')=="disk":
				if ('Subsystems' in item and item.get('Subsystems').find("block:scsi:usb:")==0) or item.get('Removable')==1:
					self["Icon2"].show()
				if len(item.get('children',[])):
					self["IconInfo"].show()
				
			if 'MountPoint' in item:
				self["Icon0"].show()
			else:
				self["Icon0"].hide()
			if 'FStype' in item and item.get('MountPoint')==None:
				self["Icon1"].show()
			else:
				self["Icon1"].hide()
				
	def KeyOk(self):
		item = self.getCurrentEntry()
		if item:
			if isinstance(item,CBackItem):
				self.menuLevel="main"
				self.__filllist(item.parentID)
			else:
				if "children" in item and self.menuLevel=="main":
					self.menuLevel=item.get('Name')
					self.__filllist()

#-------------------------------Green------------------------------

	def KeyGreen(self):
		item = self.getCurrentEntry()
		if item and not isinstance(item,CBackItem):
			if item.get('FStype'):
				self.session.openWithCallback(boundFunction(self.__mountCallback,item), MessageBox, "%s?" %_("mount"))

	def __mountCallback(self, item, ret=None):
		if ret:
			self.gMount(item)
			
	def gMount(self,item):
		if 'FStype' in item and item.get('MountPoint')==None:
			if item['FStype'] in getFilesystems():
				ret = hotplugevents.gMount(item,True)
				if ret[0]==0:
					pos=self.getCurrentPosition()
					if pos:
						self.setTitleListProgressSym(item,"HighlightTitle",None,"List%dText%d" %(pos[1],pos[0]),"List%dDesc%d" %(pos[1],pos[0]),None,"List%dSym%d" %(pos[1],pos[0]),None)
			else:#MTP
				if 'FStype' in item and item['FStype']=="mtpfs":
					ret=mountMTPdevice(item)
					if ret:
						self.session.open(MessageBox, ret, MessageBox.TYPE_ERROR, timeout=8)
					else:
						pos=self.getCurrentPosition()
						if pos:
							self.setTitleListProgressSym(item,"HighlightTitle",None,"List%dText%d" %(pos[1],pos[0]),"List%dDesc%d" %(pos[1],pos[0]),None,"List%dSym%d" %(pos[1],pos[0]),None)

#-------------------------------Red------------------------------

	def KeyRed(self):
		item = self.getCurrentEntry()
		if item and not isinstance(item,CBackItem):
			if item.get('FStype'):
				self.session.openWithCallback(boundFunction(self.__unmountCallback,item), MessageBox, "%s?" %_("unmount"))
			
	def __unmountCallback(self, item, ret=None):
		if ret:
			self.gUnMount(item)
	
	def gUnMount(self,item):
		if 'FStype' in item and item.get('MountPoint'):
			if item['FStype']=="mtpfs":
				ret = unmountMTPdevice(item)
			elif item['FStype']=="swap":
				ret = SwapOFF(item['Name'])
			else:
				ret = UnMountCommand(item['MountPoint'])
			
			if ret[0]==0:
				removeOldMountpoint(item['MountPoint'])
				del item['MountPoint']
			
				pos=self.getCurrentPosition()
				if pos:
					self.setTitleListProgressSym(item,"HighlightTitle",None,"List%dText%d" %(pos[1],pos[0]),"List%dDesc%d" %(pos[1],pos[0]),None,"List%dSym%d" %(pos[1],pos[0]),None)
					return True
			else:
				if ret[1]!="":
					self.session.open(MessageBox, ret[1], MessageBox.TYPE_ERROR, timeout=8)
		return False

#-------------------------------Yellow------------------------------

	def KeyYellow(self):
		item = self.getCurrentEntry()
		if item and self.menuLevel=="main":
			if ('Subsystems' in item and item.get('Subsystems').find("block:scsi:usb:")==0) or item.get('Removable')==1:
				if item.get('Typ')=="cd":
					self.session.openWithCallback(boundFunction(self.__ejectCallback,item), MessageBox, _("Change medium"))
				elif item.get('Typ')=="disk":
					self.session.openWithCallback(boundFunction(self.__ejectCallback,item), MessageBox, _("Remove medium?"))
			
	def __ejectCallback(self, item, ret=None):
		if ret:
			ret=hotplugevents.gEject(item)
			if ret[0]!=0:
				if ret[1]!="":
					self.session.open(MessageBox, ret[1], MessageBox.TYPE_ERROR, timeout=8)
			else:
				if item.get('Typ')=="cd":
					commands.getstatusoutput("eject /dev/%s -T" %item['Name'])
				else:
					self.__filllist()
					self.session.open(MessageBox, _("Device can now be safely removed!"), MessageBox.TYPE_ERROR, timeout=5)
