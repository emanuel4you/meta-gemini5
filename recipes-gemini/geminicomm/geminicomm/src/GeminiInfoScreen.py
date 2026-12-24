# -*- coding: utf-8 -*-
from .gcommtools import *
from .gcommtools import _

from .GeminiHelpScreens import GPSummary2LabelPic, startPackageInstall, GPMessagebox

from Screens.Screen import Screen
from Components.Sources.StaticText import StaticText
from Components.AVSwitch import AVSwitch
from Components.Label import Label
from Components.Pixmap import Pixmap
from Components.Sources.List import List
from Components.ActionMap import ActionMap
from Components.ScrollLabel import ScrollLabel
from Components.ProgressBar import ProgressBar
from Tools.BoundFunction import boundFunction
from Tools.ISO639 import LanguageCodes

from enigma import eTimer, ePicLoad

if GEMINIFILEBROWSERFOUND:
	from Plugins.GP5.geminifilebrowser.gcommandertools import gcommanderthread, GBROWSER_IMAGES, FolderSize

#-----------------------------------------------------------------------------------

class GeminiInfoScreen(Screen):
	IS_DIALOG=True
	FlashDesc = (_("not used"), _("used"))
	MeteringModeDesc = (_("unknown"), "Average", "Center-Weighted-Average", "Spot", "MultiSpot", "Pattern", "Partial")
	OrientDesc = (" ", "Top-Left", "Top-Right","Bottom-Right","Bottom-Left","Left-Top","Right-Top","Right-Bottom","Left-Bottom")
	ExposureProgram = (_("not defined"), "Manual", "Normal", "Aperture priority", "Shutter priority", "Creative", "Action", "Portrait", "Landscape", )
	
	def __init__(self, session, item, itemlist=None, canPlay=False):
		Screen.__init__(self, session)
		self.skinName = [self.__class__.__name__]
		self["list"] = List()
		self["ArrowR"] = Pixmap()
		self["ArrowL"] = Pixmap()
		self["IconPic"] = Pixmap()
		self["CoverPic"] = Pixmap()
		self["LabelText"] = ScrollLabel()
		self["LabelOk"] = Label()
		self["ArrowR"].hide()
		self["ArrowL"].hide()
		self["Rating_on"] = ProgressBar()
		self["Rating_bg"] = Pixmap()

		self.__gpsfound=None
		self.__canPlay=canPlay
		self.__index = 0
		self.__item=item
		self.__itemlist=[]
		if itemlist and len(itemlist) > 1:
			count=0
			typ = type(item)
			for x in itemlist:
				if isinstance(x, list):#Wenn die Liste vom gcommander ist
					titem=x[0]
				else:
					titem=x#Liste kommt gcommanderlist

				if isinstance(titem, typ):
					added=False
					if isinstance(titem, CFileItem):
						if titem.mediatype==self.__item.mediatype:
							self.__itemlist.append(titem)
							added=True
					else:
						self.__itemlist.append(titem)
						added=True
					
					if added:
						if titem==self.__item:
							self.__index=count
						count += 1
			if len(self.__itemlist):
				self["ArrowR"].show()
				self["ArrowL"].show()
		else:
			self.__itemlist.append(self.__item)

		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.KeyExit,
			"ok": self.KeyOk,
			"green": self.KeyGreen,
			"up": self["list"].pageUp,
			"down": self["list"].pageDown,
			"nextBouquet": self["LabelText"].pageUp,
			"prevBouquet": self["LabelText"].pageDown,
			"left": self.KeyLeft,
			"right": self.KeyRight
		}, -1)

		self.picload = ePicLoad()
		self.picload_conn = self.picload.PictureData.connect(self.__decodePicture)
		self.onFirstExecBegin.append(self.__firstStart)
		if GEMINIFILEBROWSERFOUND:
			gcommanderthread.addCallback(self.__callbackBGAction)
		
	def createSummary(self):
		return GPSummary2LabelPic
		
	def setLCDWidgets(self,what,value):
		try:
			if isinstance(self.session.summary.get(what),StaticText):
				self.session.summary[what].setText(value)
			if isinstance(self.session.summary.get(what),Pixmap):
				self.session.summary[what].setPixmap(value)
		except:
			pass
		
	def __firstStart(self):
		sc = AVSwitch().getFramebufferScale()
		self.picload.setParameters(self["CoverPic"].instance.size(),eSize(sc[0],sc[1]),False,0,0xff000000)
		self.__item=self.__itemlist[self.__index]
		self.__fillList()

	def KeyExit(self, val=None):
		if GEMINIFILEBROWSERFOUND:
			gcommanderthread.removeCallback(self.__callbackBGAction)
		del self.picload
		del self.picload_conn
		self.close(self.__item)
		cleanModul(__name__,GCOMM_DEBUG)
		
	def KeyGreen(self):
		if self.__canPlay and len(self.__itemlist)>1:
			self.__item.playnow=True
			self.KeyExit()
		
	def KeyOk(self):
		if self.__gpsfound:
			if GEMINIMAPSFOUND:
				from Plugins.GP5.geminigmaps.gmaps import geminiGmaps
				self.session.open(geminiGmaps, posext=self.__gpsfound)
			else:
				self.session.openWithCallback(boundFunction(startPackageInstall, self.session, GEMINIMAPSPACKAGE), GPMessagebox, _("Install package") + "\n%s?" %GEMINIMAPSNAME, default=True)
		else:
			self.KeyGreen()
		
	def KeyRight(self):
		if len(self.__itemlist)>1:
			if len(self.__itemlist)-1 > self.__index:
				self.__index += 1
			else:
				self.__index = 0
			self.__item=self.__itemlist[self.__index]
			self.__fillList()
		
	def KeyLeft(self):
		if len(self.__itemlist)>1:
			if self.__index > 0:
				self.__index -= 1
			else:
				self.__index = len(self.__itemlist)-1
			self.__item=self.__itemlist[self.__index]
			self.__fillList()
			
	def __PictureDownloaded(self,data):
		if data[0]=="error":
			item=data[2]
			item.PicLoaded=True
			Log.e("%s %s" %(item.dynPicUrl, data[1]))
		else:
			item=data[0]
			filename=data[1]
			item.PicLoaded=True
			if pathExists(filename):
				#Log.e(item.dynPicPath)
				self.picload.startDecode(item.dynPicPath)
				self.setLCDWidgets("PictureLCD",myLoadPixmap(self.__item.dynPicPath, "/"))
		
	def __decodePicture(self, picInfo=""):
		ptr = self.picload.getData()
		if ptr != None:
			self["CoverPic"].setPixmap(ptr)
			
	def __callbackBGAction(self, msg):
		#Log.e(msg)
		if msg and len(msg)>1 and msg[1]==True:
			if msg[0].get('func')=="BGmusicpic":
				item=msg[0].get('item')
				if item.dynPicPath and item.dynPicPath==self.__item.dynPicPath:
					self.picload.startDecode(item.dynPicPath)

	def __fillList(self):
		self.__gpsfound=False
		self["LabelOk"].hide()
		self["LabelText"].hide()
		self["Rating_on"].hide()
		self["Rating_bg"].hide()
		list = []
		#Log.e(type(self.__item))
		
		#Dir
		if isinstance(self.__item, CDirItem):
			
			pic=myLoadPixmap(self.__item.staticPic, GCOMM_IMAGES)
			Log.e(pic)
			self.setLCDWidgets("PictureLCD",pic)
			self["IconPic"].setPixmap(pic)
			if self.__item.fullname:
				list.append((_("Folder"),self.__item.name,None))
				if GEMINIFILEBROWSERFOUND:
					total_size, filecount, dircount = FolderSize(self.__item.fullname)
					list.append((_("Size"),getHumanSize(total_size)+"B",None))
					list.append((_("Date"),getHumanDate(self.__item.date),None))
					list.append((_("File(s)"),str(filecount),None))

				if pathExists(self.__item.fullname+"/folder.info")==True:
					list.append((_("Directory(s)"),str(dircount),myLoadPixmap("div-h.svg",GCOMM_IMAGES)))
					if len(self.__item.metadata)==0:
						GetMovieInfoFile(self.__item.fullname+"/folder.info",self.__item)

					if 'Description' in self.__item.metadata:
						self["LabelText"].setText(_("Description") + ":\n" + self.__item.metadata['Description'])
						self["LabelText"].show()
			else:
				list.append((_("Name"),self.__item.name,None))

			if self.__item.dynPicPath and pathExists(self.__item.dynPicPath):
				self.picload.startDecode(self.__item.dynPicPath)
			else:
				if pic:
					self["CoverPic"].instance.setPixmap(pic)
				else:
					self["CoverPic"].instance.setPixmap(myLoadPixmap("no_cover.svg", GCOMM_IMAGES))
		#File
		elif isinstance(self.__item, CFileItem):
			if self.__item.dynPicPath and pathExists(self.__item.dynPicPath):
				self.picload.startDecode(self.__item.dynPicPath)
			if GEMINIFILEBROWSERFOUND and self.__item.staticPic:
				pic=myLoadPixmap(self.__item.staticPic, GBROWSER_IMAGES)
				self["IconPic"].instance.setPixmap(pic)
				self.setLCDWidgets("PictureLCD",pic)
			
			self.setLCDWidgets("LabelLCDTitle",self.__item.name)
			list.append((_("Filename"),self.__item.name,None))
			list.append((_("Size"),getHumanSize(self.__item.size),None))
			list.append((_("Date"),getHumanDate(self.__item.date),myLoadPixmap("div-h.svg",GCOMM_IMAGES)))
			if self.__item.mediatype=="pdf":#Bilder
				if len(self.__item.metadata)==0 and GEMINIPDFFOUND:
					from Plugins.GP5.geminipdf.gpdf import getPDFMetaData
					getPDFMetaData(self.__item)
				if len(self.__item.metadata):
					list.append((_("Producer"),str(self.__item.metadata.get('Producer',"")),None))
					list.append((_("Creator"),str(self.__item.metadata.get('Creator',"")),None))
					list.append((_("Encrypted"),_(str(self.__item.metadata.get('Encrypted',""))),None))
					list.append((_("Date"),str(self.__item.metadata.get('CreationDate',"")),None))
					list.append((_("Pages"),str(self.__item.metadata.get('Pages',0)),None))
				if self.__item.dynPicPath:
					self.picload.startDecode(self.__item.dynPicPath)
			
			if self.__item.mediatype=="picture":#Bilder
				if len(self.__item.metadata)==0:
					getPicInfoData(self.__item)
				self.picload.startDecode(self.__item.fullname)
			if self.__item.mediatype=="movie" or self.__item.mediatype=="iso" or self.__item.mediatype=="music" or self.__item.mediatype=="search":#Movie
				#erweiterte MetaDaten holen
				if isinstance(self.__item, CFileItem) and self.__item.StreamsReaded==False:
					getMovieSoundInfoData(self.__item, read_help_files=True, use_ffmpeg=True)

				#Bild
				if self.__item.dynPicPath and pathExists(self.__item.dynPicPath):
					self.picload.startDecode(self.__item.dynPicPath)
				elif self.__item.staticCover:
					self["CoverPic"].instance.setPixmap(myLoadPixmap(self.__item.staticCover, GCOMM_IMAGES))

			#Suche Online nach Sound-Bildern bei Dateien
			if GEMINIFILEBROWSERFOUND:
				if self.__item.mediatype=="music" and self.__item.dynPicPath==None:
					gcommanderthread.add(ThreadItem({'func': "BGmusicpic", 'item': self.__item}, None))
				#elif self.__item.mediatype=="movie" and self.__item.dynPicture==None:
				#	if 'Seconds' in self.__item.metadata:
				#		sec=int(self.__item.metadata.get('Seconds')/2)#Mitte des Filmes
				#		cmd = "ffmpeg -v quiet -i '%s' -ss %d -vf scale=320:-1 -vframes 1 '%s' -y" % (self.__item.fullname, sec, "/tmp/video.jpg")
				#		gcommanderthread.add(ThreadItem({'func': "BGcommand", 'command': "sleep 5"}, None))
		#Stream
		elif isinstance(self.__item, CStreamItem):
			self.setLCDWidgets("LabelLCDTitle",self.__item.name)
			if self.__item.size:
				list.append((_("Size"),getHumanSize(self.__item.size),myLoadPixmap("div-h.svg",GCOMM_IMAGES)))
			if self.__item.StreamsReaded==False:
				getMovieSoundInfoData(self.__item, read_help_files=False, use_ffmpeg=True)
			
			list.append((_("Name"),self.__item.name,None))
			
			if 'Language' in self.__item.metadata:
				list.append((_("Language"),self.__item.metadata['Language'],None))
				
		if isinstance(self.__item, CStreamItem) or isinstance(self.__item, CDirItem):
			if self.__item.dynPicPath and pathExists(self.__item.dynPicPath):
				self.picload.startDecode(self.__item.dynPicPath)
			elif self.__item.staticCover:
				self["CoverPic"].instance.setPixmap(myLoadPixmap(self.__item.staticCover, self.__item.staticPicFolder or GCOMM_IMAGES))
				if not self.__item.dynPicPath and self.__item.dynPicUrl:
					ext=getUrlExtension(self.__item.dynPicUrl)
					self.__item.dynPicPath=GEMINICACHEDIR + "/tmppic/" + self.__item.getMD5Cache(self.__item.dynPicUrl) + (ext if(ext!="") else "")
				if self.__item.dynPicPath and self.__item.dynPicUrl:
					if not self.__item.PicLoaded:
						Log.e("download %s %s" %(self.__item.dynPicUrl,self.__item.dynPicPath))
						gpDownloader().start(self.__item.dynPicUrl,self.__PictureDownloaded,self.__item,self.__item.dynPicPath)
			

		if 'Version' in self.__item.metadata:
			list.append((_("Version"),self.__item.metadata['Version'],None))
		if 'oldVersion' in self.__item.metadata:
			list.append((_("old Version"),self.__item.metadata['oldVersion'],None))
		if 'Maintainer' in self.__item.metadata:
			list.append((_("Maintainer"),self.__item.metadata['Maintainer'],None))
		if 'Priority' in self.__item.metadata:
			list.append((_("Priority"),self.__item.metadata['Priority'],None))
		if 'Depends' in self.__item.metadata:
			text="\n\n%s:\n%s" %(_("Depends"),self.__item.metadata['Depends'])
			if 'Description' in self.__item.metadata:
				self.__item.metadata['Description']+=text
			else:
				self.__item.metadata['Description']=text
		if 'hold' in self.__item.metadata:
			list.append((_("Hold"),_("Yes"),None))
		if 'Event' in self.__item.metadata:
			list.append((_("Event"),self.__item.metadata['Event'],None))
		if 'Title' in self.__item.metadata and self.__item.metadata['Title']!=self.__item.name:
			list.append((_("Title"),self.__item.metadata['Title'],None))
		if 'Genre' in self.__item.metadata and len(self.__item.metadata['Genre']):
			list.append((_("Genre"),self.__item.metadata['Genre'],None))
		if 'Date' in self.__item.metadata:
			list.append((_("Date"),self.__item.metadata['Date'],None))
		if 'Added' in self.__item.metadata:
			list.append((_("Added"),self.__item.metadata['Added'],None))
		if 'Album' in self.__item.metadata:
			list.append((_("Album"),self.__item.metadata['Album'],None))
		if 'Artist' in self.__item.metadata:
			list.append((_("Artist"),self.__item.metadata['Artist'],None))
		if 'Author' in self.__item.metadata:
			list.append((_("Author"),self.__item.metadata['Author'],None))
		if 'Provider' in self.__item.metadata:
			list.append(("%s/%s" %(_("Server"),_("Provider")),self.__item.metadata['Provider'],None))
		if 'Follower' in self.__item.metadata:
			list.append((_("Follower"),self.__item.metadata['Follower'],None))
		if 'Video-Codec' in self.__item.metadata:
			list.append((_("Video-Codec"),self.__item.metadata['Video-Codec'],None))
		if 'Audio-Codec' in self.__item.metadata:
			list.append((_("Audio-Codec"),self.__item.metadata['Audio-Codec'],None))
		if 'Duration' in self.__item.metadata:
			list.append((_("Duration"),self.__item.metadata['Duration'],None))
		if 'Bitrate' in self.__item.metadata:
			list.append((_("Bitrate"),self.__item.metadata['Bitrate'],None))
		if 'Format' in self.__item.metadata:
			list.append((_("Format"),self.__item.metadata['Format'],None))
		if 'streamdata' in self.__item.metadata:
			anz=len(self.__item.metadata.get('streamdata') or "")
			if anz>1:
				list.append((_("Number of streams"),str(anz),None))
		if 'Chapters' in self.__item.metadata:
			anz=len(self.__item.metadata.get('Chapters') or "")
			if anz>1:
				list.append((_("Number of chapters"),str(anz),None))
		if 'LastSeen' in self.__item.metadata and self.__item.metadata['LastSeen']>0:
			list.append((_("last seen"),getHumanDate(self.__item.metadata['LastSeen'],5),None))
		if 'Country' in self.__item.metadata:
			list.append((_("Country"),self.__item.metadata['Country'],None))
		if 'SeeCounter' in self.__item.metadata:
			list.append((_("Seen"),self.__item.metadata['SeeCounter'],None))
		if 'Resolution' in self.__item.metadata:
			list.append((_("Resolution"),self.__item.metadata['Resolution'],None))
		if 'Rating' in self.__item.metadata:
			try:
				prozvalue = int(10*round(float(self.__item.metadata['Rating']),1))
			except:
				prozvalue = 0
			if prozvalue >= 0 and prozvalue <= 100:
				self["Rating_on"].setValue(prozvalue)
				self["Rating_on"].show()
				self["Rating_bg"].show()
		if 'width' in self.__item.metadata and 'height' in self.__item.metadata:
			list.append((_("Width") + "/" + _("Height"), "%dx%d" %(self.__item.metadata['width'], self.__item.metadata['height']),None))
		if 'Model' in self.__item.metadata:
			list.append((_("Camera"),self.__item.metadata['Model'],None))
		if 'Producer' in self.__item.metadata:
			list.append((_("Producer"),self.__item.metadata['Producer'],None))	
		if 'Flash' in self.__item.metadata and self.__item.metadata['Flash']<2:
			list.append((_("Flash"),self.FlashDesc[self.__item.metadata['Flash']],None))
		if 'Meteringmode' in self.__item.metadata and self.MeteringModeDesc[self.__item.metadata['Meteringmode']]<7:
			list.append((_("Metering-mode"),self.MeteringModeDesc[self.__item.metadata['Meteringmode']],None))
		if 'ISO Speed Rating' in self.__item.metadata:
			list.append((_("ISO Speed Rating"),self.__item.metadata['ISO Speed Rating'],None))
		if 'Orientation' in self.__item.metadata and self.OrientDesc[self.__item.metadata['Orientation']]<9:
			list.append((_("Orientation"),self.OrientDesc[self.__item.metadata['Orientation']],None))
		if 'Exposure-Program' in self.__item.metadata and self.ExposureProgram[self.__item.metadata['Exposure-Program']]<9:
			list.append((_("Exposure-Program"),self.ExposureProgram[self.__item.metadata['Exposure-Program']],None))
		if 'Software' in self.__item.metadata:
			list.append((_("Software"),self.__item.metadata['Software'],None))
		if 'GPS-Altitude' in self.__item.metadata:
			list.append((_("Altitude"),self.__item.metadata['GPS-Altitude'],None))
		if 'GPS-Latitude' in self.__item.metadata and 'GPS-Longitude' in self.__item.metadata:
			lat=self.__item.metadata['GPS-Latitude']
			lng=self.__item.metadata['GPS-Longitude']
			list.append((_("Latitude"),lat,None))
			list.append((_("Longitude"),lng,None))
			self.__gpsfound=(lat,lng)
			self["LabelOk"].setText(_("OK"))
			self["LabelOk"].show()
		if 'streamdata' in self.__item.metadata:
			count=0
			for x in self.__item.metadata.get('streamdata',[]):
				#Log.e(json.dumps(x))
				val=x.get('codec_type')
				if val:
					count+=1
					list.append(("","",None))
					list.append(("Stream %d" %count, str(val),myLoadPixmap("div-h.svg",GCOMM_IMAGES)))
					val=x.get('codec_long_name')
					if val:
						list.append((_("Name"),str(val),None))
					val=x.get('channels')
					if val:
						list.append((_("Channels"),str(val),None))
					height=x.get('coded_height')
					width=x.get('coded_width')
					if height and width:
						list.append((_("Width") + "/" + _("Height"), "%dx%d" %(int(width), int(height)),None))
					lang=x.get('tags',{}).get('language')
					if lang:
						lang=LanguageCodes.get(lang)
						if lang:
							list.append((_("Language"),lang[0],None))

		self["list"].setList(list)
		self["list"].master.downstream_elements.setSelectionEnabled(0)
		
		if 'Description' in self.__item.metadata:
			self["LabelText"].setText(_("Description") + ":\n" + str(self.__item.metadata['Description']))
			self["LabelText"].show()
			
			if self["LabelText"].pages>1:
				self["LabelOk"].setText(_("Bouq"))
				self["LabelOk"].show()

		if self.__canPlay and len(self.__itemlist)>1:
				self["IconPic"].instance.setPixmap(myLoadPixmap("play_green.svg", GCOMM_IMAGES))
