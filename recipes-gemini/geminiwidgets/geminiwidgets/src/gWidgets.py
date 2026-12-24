# -*- coding: utf-8 -*-
from .gwidgetstools import *
from plugin import gwidgets, gScreenstarter

from Components.config import config
from Components.Element import cached
from Components.Sources.Source import Source
from enigma import eTimer, iServiceInformation, eServiceCenter, iDVBFrontend, eServiceReference, eDVBResourceManager
import Screens.InfoBar
from Components.NimManager import nimmanager
from Tools.Transponder import ConvertToHumanReadable

class gServiceInfos(Source):
	def __init__(self):
		Source.__init__(self)
		self.__resstr=""
		self.__orbiposOn=gpconfset.gwidgets.orbiposOnOff.getValue()
		gwidgets.addCallback(self.__ChannelChanged)
	
	def __ChannelChanged(self, what=None, info=None):
		self.__resstr=""
		if what=="NewSettings":
			self.__orbiposOn=gpconfset.gwidgets.orbiposOnOff.getValue()
			return
		elif what=="UpdatedChannel" and info:
			#Name
			self.__resstr += info.getName().replace('\xc2\x86', '').replace('\xc2\x87', '')
			#Positon
			if self.__orbiposOn:
				transInfo = info.getInfoObject(iServiceInformation.sTransponderData)
				if isinstance(transInfo, dict):
					if "tuner_type" in transInfo:
						if (transInfo["tuner_type"] == iDVBFrontend.feSatellite):
							orbital = int(transInfo["orbital_position"])
							if orbital > 1800:
								self.__resstr += " (" + str(float(3600-orbital)/10) + "\xc2\xb0W)"
							else:
								self.__resstr += " (" + str(float(orbital)/10) + "\xc2\xb0E)"

			#print "gServiceInfos_________________________________________",self.__resstr
			if self.__resstr=="":
				self.changed((self.CHANGED_CLEAR,))
			else:
				self.changed((self.CHANGED_DEFAULT,))

	@cached
	def getServiceInfos(self):
		return self.__resstr

	text = property(getServiceInfos)

	def destroy(self):
		gwidgets.removeCallback(self.__ChannelChanged)
		Source.destroy(self)

#---------------------------------------------------------------------------------

class gChannelNr(Source):
	def __init__(self):
		Source.__init__(self)
		self.__resstr=""
		gwidgets.addCallback(self.__ChannelChanged)
		self.__showChannelNr=gpconfset.gwidgets.showchannelnr.getValue()
	
	def __ChannelChanged(self, what=None, info=None):
		self.__resstr=""
		if what=="NewSettings":
			self.__showChannelNr=gpconfset.gwidgets.showchannelnr.getValue()
			if self.__showChannelNr:
				what="UpdatedChannel"
			else:
				self.__resstr=""
				self.changed((self.CHANGED_CLEAR,))
		elif what=="UpdatedChannel" and self.__showChannelNr:
			InfobarInstance = Screens.InfoBar.InfoBar.instance
			if InfobarInstance:
				Offset = 0
				root = InfobarInstance.servicelist.getRoot()
				sl = InfobarInstance.servicelist.servicelist.getCurrent()
				channel = InfobarInstance.servicelist.servicelist.l.lookupService(sl)
				if not InfobarInstance.servicelist.inBouquet():
					pass
				else:
					serviceHandler = eServiceCenter.getInstance()
					rootlist = serviceHandler.list(root)
					rootlistSN = rootlist and rootlist.getContent("SN", True)
					for x in range(len(rootlistSN)):
						if channel == x:#gefunden
							break
						if rootlistSN[x][0].startswith("1:64:"):#Markers
							Offset = Offset + 1
				channel = (channel - Offset) + 1
				channelnr = channel + InfobarInstance.servicelist.getBouquetNumOffset(root)
				#print "UpdatedChannel_________________________________________",channelnr
				self.__resstr = str(channelnr)
			
			if self.__resstr=="":
				self.changed((self.CHANGED_CLEAR,))
			else:
				self.changed((self.CHANGED_DEFAULT,))

	@cached
	def getChannelNr(self):
		return self.__resstr

	text = property(getChannelNr)

	def destroy(self):
		gwidgets.removeCallback(self.__ChannelChanged)
		Source.destroy(self)
		
#---------------------------------------------------------------------------------

class UpdateIcon(Source):
	def __init__(self):
		Source.__init__(self)
		self.__isUpdate=False
		
	def __check(self):
		self.__isUpdate=gwidgets.getUpdateStatus()
		self.changed((self.CHANGED_DEFAULT,))
		
	@cached
	def getBoolean(self):
		return self.__isUpdate

	boolean = property(getBoolean)
	
	def doSuspend(self, suspended):
		if suspended:
			pass
		else:
			self.__check()
	
	def destroy(self):
		Source.destroy(self)

#---------------------------------------------------------------------------------

class OnlineIcon(Source):
	def __init__(self):
		Source.__init__(self)
		self.__isOnline=False
		self.__OnlineStatus=False
		self.__TestRunning=False
		self.__clock_timer = eTimer()
		self.__clock_timer.callback.append(self.__poll) if hasattr(self.__clock_timer, 'callback') else setattr(self, '_tconn', self.__clock_timer.timeout.connect(self.__poll))
		self.__OnlineConfig=gpconfset.gwidgets.onlinetest.getValue()
		gwidgets.addCallback(self.__newSettings)
		backgroundWidget.addCallback(self.__callback)
		
	def __newSettings(self, what=None, val=None):
		if what=="NewSettings":
			self.__OnlineConfig=gpconfset.gwidgets.onlinetest.getValue()
			if self.__OnlineConfig=="off":
				self.__OnlineStatus=False
			
	def __callback(self, data=None):#callback vom Thread
		if data and len(data)==2:
			if data[0]=="Onlinetest":
				self.__OnlineStatus = data[1]
				self.__TestRunning=False

	def __poll(self):
		if self.__OnlineConfig!="off":
			self.__clock_timer.start(2000)
			if self.__TestRunning==False:
				self.__TestRunning=True
				kwargs={'func': "Onlinetest", "Server": self.__OnlineConfig}
				backgroundWidget.add(ThreadItem(kwargs, None))
				
		if self.__isOnline!=self.__OnlineStatus:
			self.__isOnline=self.__OnlineStatus
			self.changed((self.CHANGED_DEFAULT,))

	@cached
	def getBoolean(self):
		return self.__isOnline

	boolean = property(getBoolean)
	
	def doSuspend(self, suspended):
		if suspended:
			self.__clock_timer.stop()
		else:
			self.__poll()

	def destroy(self):
		del self.__clock_timer
		backgroundWidget.removeCallback(self.__callback)
		gwidgets.removeCallback(self.__newSettings)
		Source.destroy(self)
		
#---------------------------------------------------------------------------------

class ResolutionIcon(Source):
	def __init__(self):
		Source.__init__(self)
		self.__value=3
		gwidgets.addCallback(self.__SizeChanged)

	def __SizeChanged(self, what=None, info=None):
		if what=="evUpdateVideoSize" and info:
			xresol = info.getInfo(iServiceInformation.sVideoWidth)
			yresol = info.getInfo(iServiceInformation.sVideoHeight)
			aspect = info.getInfo(iServiceInformation.sAspect)
			#print "____________________________%dx%d %d" %(xresol,yresol,aspect)
			self.__value=3
			if xresol>2160:#nur UHD
				self.__value=0
			elif xresol>720:#nur HD
				self.__value=1
			elif aspect in (3, 4, 7, 8, 0xB, 0xC, 0xF, 0x10):#16:9
				self.__value=2

			self.changed((self.CHANGED_DEFAULT,))

	@cached
	def getPicture(self):
		return self.__value

	get_value = property(getPicture)

	def destroy(self):
		gwidgets.removeCallback(self.__SizeChanged)
		Source.destroy(self)

#---------------------------------------------------------------------------------

class gSensorData(Source,TunerInfo,CaidLists):
	def __init__(self, SensorCount, session):
		Source.__init__(self)
		TunerInfo.__init__(self,session)
		CaidLists.__init__(self,session)

		self.__clock_timer = eTimer()
		self.__clock_timer.callback.append(self.__poll) if hasattr(self.__clock_timer, 'callback') else setattr(self, '_tconn', self.__clock_timer.timeout.connect(self.__poll))
		
		self.__SensorCount = SensorCount
		self.session=session
		self.__resstr=""
		self.__Resolution=""
		self.__Provider=""
		self.__polValue = (" H", " V", " CL", " CR")
		self.__HDDTemp=None
		self.__HDDDevice=None

		self.__getConfig()
		gwidgets.addCallback(self.__callbackWidgets)
		backgroundWidget.addCallback(self.__callbackThread)

	def __getConfig(self):
		self.__configStr="off"
		if self.__SensorCount==0:
			self.__configStr=gpconfset.gwidgets.sensor0.getValue()
		elif self.__SensorCount==1:
			self.__configStr=gpconfset.gwidgets.sensor1.getValue()
		elif self.__SensorCount==2:
			self.__configStr=gpconfset.gwidgets.sensor2.getValue()
		elif self.__SensorCount==3:
			self.__configStr=gpconfset.gwidgets.sensor3.getValue()
		elif self.__SensorCount==4:
			self.__configStr=gpconfset.gwidgets.sensor4.getValue()
		elif self.__SensorCount==5:
			self.__configStr=gpconfset.gwidgets.sensor5.getValue()
		elif self.__SensorCount==6:
			self.__configStr=gpconfset.gwidgets.sensor6.getValue()
		elif self.__SensorCount==7:
			self.__configStr=gpconfset.gwidgets.sensor7.getValue()
		elif self.__SensorCount==8:
			self.__configStr=gpconfset.gwidgets.sensor8.getValue()
		elif self.__SensorCount==9:
			self.__configStr=gpconfset.gwidgets.sensor9.getValue()

		if self.__configStr=="tuner_count":
			self.onTunerCount()
		else:
			self.offTunerCount()

		self.__HDDDevice=None
		if self.__configStr=="getHDDTemp" or self.__configStr=="getHDDaTemp":
			self.__HDDDevice=getSCSIDevice()

	def __callbackWidgets(self, what=None, info=None):
		if what=="NewSettings":
			self.__getConfig()
		
		elif what=="evUpdateVideoSize" and info:
			xresol = info.getInfo(iServiceInformation.sVideoWidth)
			yresol = info.getInfo(iServiceInformation.sVideoHeight)
			framerate = info.getInfo(iServiceInformation.sFrameRate)
			progressive = info.getInfo(iServiceInformation.sProgressive)
			if not progressive:
				framerate *= 2
			framerate = (framerate+500)/1000
			if xresol>0 and yresol>0:
				self.__Resolution = "%d x %d%s%d" % (xresol, yresol, 'p' if progressive else 'i', framerate)
			#print "evUpdateVideoSize___________________________________________________",self.__Resolution
		elif what=="UpdatedChannel" and info:
			self.__Provider = info.getInfoString(iServiceInformation.sProvider)
			#print "UpdatedChannel___________________________________________________",self.__Provider
			
	def __callbackThread(self, data=None):#callback vom Thread
		if data and len(data)==2:
			if data[0]=="HDDTemp":
				self.__HDDTemp=data[1]
				self.__poll()
		
	def __poll(self):
		#print "gSensorData_____________________________",self.__SensorCount
		tstr=""
		try:
			if self.__configStr=="cpu":
				self.__clock_timer.start(2000)
				tstr = getCPULoad()
			elif self.__configStr=="provider":
				self.__clock_timer.start(2000)
				tstr=self.__Provider
			elif self.__configStr=="tuner_snr":
				self.__clock_timer.start(1000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("tuner_signal_quality")
					if value:
						tstr="SNR: %d %%" % (value * 100 / 65536)
			elif self.__configStr=="tuner_snrdb":
				self.__clock_timer.start(1000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("tuner_signal_quality_db")
					if value:
						tstr="SNR: %3.02f dB" % (value / 100.0)
			elif self.__configStr=="tuner_ber":
				self.__clock_timer.start(1000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("tuner_bit_error_rate")
					if value is not None:
						tstr="BER: %d" %value
			elif self.__configStr=="tuner_agc":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("tuner_signal_power")
					if value:
						tstr="AGC: %d %%" % (value * 100 / 65536)
			elif self.__configStr=="tuner_type":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("tuner_type")
					if value == iDVBFrontend.feSatellite:
						tstr="DVB-S"
					elif value == iDVBFrontend.feCable:
						tstr="DVB-C"
					elif value == iDVBFrontend.feTerrestrial:
						tstr="DVB-T"
					elif value == iDVBFrontend.feSatellite2:
						tstr="DVB-S2"
					elif value == iDVBFrontend.feTerrestrial2:
						tstr="DVB-T2"
			elif self.__configStr=="tuner_count":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("slot_number")
					if value is not None:
						tstr=nimmanager.getNimSlotInputName(value)
					if self.Tuner_use_mask and self.TunerCount:
						tstr += " ("
						count=1
						for x in range(self.TunerCount):
							if self.Tuner_use_mask & count:
								tstr += nimmanager.getNimSlotInputName(x)
							else:
								tstr += "*"
							count = count*2
							if x < self.TunerCount-1:
								tstr += ", "
						tstr += ")"
			elif self.__configStr=="tuner_input":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("input_number")
					if value is not None:
						tstr=nimmanager.getNimSlotInputName(value)
					if self.Tuner_use_mask and self.TunerCount:
						tstr += " ("
						count=1
						for x in range(self.TunerCount):
							if self.Tuner_use_mask & count:
								tstr += nimmanager.getNimSlotInputName(x)
							else:
								tstr += "*"
							count = count*2
							if x < self.TunerCount-1:
								tstr += ", "
						tstr += ")"
			elif self.__configStr=="tuner_mod":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status and isinstance(status, dict) and "tuner_type" in status:
					tp_info = ConvertToHumanReadable(status)
					if tp_info:
						tstr = "Mod: " + str(tp_info["modulation"])
			elif self.__configStr=="tuner_fre":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status is not None:
					value = status.get("frequency")
					if value is not None:
						tstr = str((value / 1000)) + _(" MHz  ")
			elif self.__configStr=="video_size":
				self.__clock_timer.start(1000)
				tstr = self.__Resolution
			elif self.__configStr=="date":
				tstr=getDate()
			elif self.__configStr=="time":
				self.__clock_timer.start(2000)
				tstr=getTime()
			elif self.__configStr=="backgroundactions":
				self.__clock_timer.start(1000)
				if gwidgets.getBackgroundAction():
					tstr=_("working")
			elif self.__configStr=="tuner_full" or self.__configStr=="tuner_full_satname":
				self.__clock_timer.start(2000)
				status = self.getTunerInfo()
				if status and isinstance(status, dict) and "tuner_type" in status:
					tstr=str((status.get("frequency") / 1000)) + _(" MHz  ")
					if status.get("tuner_type") == iDVBFrontend.feSatellite or status.get("tuner_type") == iDVBFrontend.feCable:
						tp_info = ConvertToHumanReadable(status)
						satname=" "
						if status.get("tuner_type") == iDVBFrontend.feSatellite:
							pol = status.get("polarization")
							if isinstance(pol, int) and pol<len(self.__polValue):
								tstr += self.__polValue[pol] + " "
							if self.__configStr=="tuner_full_satname":
								pos = int(status.get("orbital_position"))
								if pos and pos>0:
									satname += nimmanager.getSatName(pos)
						elif status.get("tuner_type") == iDVBFrontend.feCable:
							tstr += str(tp_info["modulation"])+" "
						tstr += str(tp_info["fec_inner"])+" "
						tstr += str((status.get("symbol_rate") / 1000))
						tstr += satname
			elif self.__configStr=="camd_name":
				if gwidgets.getCamdValue():
					tstr=gwidgets.getCamdValue()[0]
			elif self.__configStr=="camd_binary":
				if gwidgets.getCamdValue():
					tstr=gwidgets.getCamdValue()[1]
			elif self.__configStr=="getHDDTemp" or self.__configStr=="getHDDaTemp":
				if self.__HDDTemp==None:
					if self.__HDDDevice:#HDD gefunden
						force=False
						if self.__configStr=="getHDDaTemp":
							force=True
						kwargs={'func': "HDDTemp", "force": force, "device": self.__HDDDevice}
						backgroundWidget.add(ThreadItem(kwargs, None))
					else:
						tstr=_("no dev.")
				else:
					tstr=self.__HDDTemp
					self.__HDDTemp=None
					self.__clock_timer.start(8000)
			elif self.__configStr=="crypt_info":
				self.__clock_timer.start(1000)
				usedCaidList = self.getUsedCaid()
				if len(usedCaidList):
					ecmdata=gScreenstarter.getECMdata()
					found=""
					printlist=[]
					for x in usedCaidList:
						caid = "%04X" %x[0]
						pid = "%04X" %x[1]
						name = self.getCaidName(caid)
						if ecmdata and ecmdata.get('caid') and ecmdata.get('pid'):
							if hex(int(ecmdata.get('caid'),16))==hex(int(caid,16)) and hex(int(ecmdata.get('pid'),16))==hex(int(pid,16)):
								found=name
						printlist.append(name)
					if found!="":
						tstr += found+"*"
					for x in set(printlist):
						if x != found:
							tstr += " " + x
			elif self.__configStr.find("ecminfo_")==0:
				self.__clock_timer.start(1000)
				ecm=gScreenstarter.getECMdata()
				if ecm:
					if self.__configStr=="ecminfo_cpp":
						tstr += "ca:%s pid:%s id:%s" %(ecm.get('caid',""),ecm.get('pid',""),ecm.get('prov',""))
					elif self.__configStr=="ecminfo_cpt":
						tstr += "ca:%s pid:%s time:%s" %(ecm.get('caid',""),ecm.get('pid',""),ecm.get('time',""))
					elif self.__configStr=="ecminfo_cha":
						tstr += "ca:%s hops:%s adr:%s" %(ecm.get('caid',""),ecm.get('hops',""),ecm.get('address',""))
					elif self.__configStr=="ecminfo_ctp":
						tstr += "ca:%s time:%s prot:%s" %(ecm.get('caid',""),ecm.get('time',""),ecm.get('proto',""))
					elif self.__configStr=="ecminfo_cht":
						tstr += "ca:%s hops:%s time:%s" %(ecm.get('caid',""),ecm.get('hops',""),ecm.get('time',""))
					elif self.__configStr=="ecminfo_ctr":
						tstr += "ca:%s time:%s rd:%s" %(ecm.get('caid',""),ecm.get('time',""),ecm.get('reader',""))

		except Exception as e:
			print("[%s] <%s>"%(__name__,e))

		if tstr!=self.__resstr:
			self.__resstr=tstr
			if self.__resstr=="":
				self.changed((self.CHANGED_CLEAR,))
			else:
				self.changed((self.CHANGED_DEFAULT,))
	
	@cached
	def getSensorText(self):
		return self.__resstr

	text = property(getSensorText)
	
	def doSuspend(self, suspended):
		if suspended:
			self.__clock_timer.stop()
		else:
			self.__poll()
			
	def destroy(self):
		backgroundWidget.removeCallback(self.__callbackThread)
		gwidgets.removeCallback(self.__callbackWidgets)
		del self.__clock_timer
		Source.destroy(self)
