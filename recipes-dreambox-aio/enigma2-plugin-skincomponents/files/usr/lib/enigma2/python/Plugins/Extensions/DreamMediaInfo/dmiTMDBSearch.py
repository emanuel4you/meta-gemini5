# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

from __future__ import print_function
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.config import config
from Components.Sources.List import List
from Components.Pixmap import Pixmap
from Tools.Directories import fileExists
from Tools.BoundFunction import boundFunction
from Tools.LoadPixmap import LoadPixmap
from Plugins.SystemPlugins.Toolkit.NTIVirtualKeyBoard import NTIVirtualKeyBoard
from twisted.web.client import getPage, downloadPage
import sys, os, re, shutil, json, sqlite3, urllib.request as urllib2, time
from os import path as os_path
from enigma import getDesktop, ePicLoad
from .dmiContentManager import _, getRandomUserAgent, WebClientContextFactory, urllib, sz_w, dmiDataManagerTMDBinfo, dmiDataManagerTMDBelector, dmiDataManagerTMDB, dmiDataManagerTMDBepisodeInfo
from .dmiWebImageSearch import DMIfallbackMessageBox, DreamMediaInfoWebsearch
from .dmi_api import _db_get, _db_get_select, _db_set, _clean_media_json, log
from Components.Renderer.DreamMediaInfoImage import DMI_IMAGE_PATH
from Components.Converter.DreamMediaInfo import isTmdbTitleInJson, _event_data
from Components.AVSwitch import AVSwitch

try:
	from PIL import Image
	PLIinstalled = True
except:
	PLIinstalled = False

starttime = 0
HARDCODED_API_KEY = "0110d378d44cde97e9f03654d3635022"

class dmiTMDBsearch(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiTMDBsearch" position="center,center" size="2560,1440" title="DMI - TMDB Suche">
			<ePixmap gradient="transparent,#13191c,vertical" position="0,740" size="2560,700" zPosition="-3"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,1040" size="2560,400" zPosition="-4"/>
			<ePixmap cornerDia="40,top" gradient="#13191c,#1b282f,vertical" position="100,770" size="2360,490" zPosition="-1"/>
			<widget name="backdrop" position="0,0" scale="fill" size="2560,1440" zPosition="-3"/>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="115,785" size="310,460" zPosition="-1"/>
			<widget cornerDia="30" name="poster" position="120,790" scale="fill" size="300,450"/>
			<widget enableWrapAround="1" position="470,795" render="Listbox" scrollbarMode="showOnDemand" size="1960,448" source="list" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryPixmapAlphaTest(pos=(10,5),size=(46,46),png=9),
				MultiContentEntryText(pos=(70,0),size=(1700,56),flags=RT_VALIGN_CENTER,text=7),
				MultiContentEntryText(pos=(1840,0),size=(120,56),flags=RT_VALIGN_CENTER,text=0)],
				"fonts":[gFont("Regular",36)],"itemHeight":56}
				</convert>
			</widget>
			<eLabel backgroundColor="#41535c" cornerDia="40,bottom" position="100,1260" size="2360,70"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" position="120,1275" size="180,45" text="Suchtext:" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" name="searchtext" position="300,1275" size="2000,45" zPosition="1"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="2310,1270" size="130,50" text="menu" valign="center"/>
			<eLabel backgroundColor="red" position="0,1425" size="640,15"/>
			<eLabel backgroundColor="green" position="640,1425" size="640,15"/>
			<eLabel backgroundColor="yellow" position="1280,1425" size="640,15"/>
			<eLabel backgroundColor="blue" position="1920,1425" size="640,15"/>
			<widget font="Regular;36" halign="center" name="key_red" position="0,1365" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_green" position="640,1365" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_yellow" position="1280,1365" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_blue" position="1920,1365" size="640,44" transparent="1"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,110" size="1800,930" title="DMI - TMDB Suche">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel backgroundColor="grey" position="1285,80" size="1,840"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,90" size="700,40" text="Title"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="920,90" size="150,40" text="Type"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1090,90" size="150,40" text="Tmdb-id"/>
			<widget enableWrapAround="1" position="10,150" size="1260,720" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryPixmapAlphaTest(pos=(10,4), size=(37,37), scale_flags=SCALE_STRETCH, png=9),
				MultiContentEntryText(pos=(55,0),size=(845,45),flags=RT_VALIGN_CENTER,text=7),
				MultiContentEntryText(pos=(920,0),size=(150,45),flags=RT_VALIGN_CENTER,text=0),
				MultiContentEntryText(pos=(1090,0),size=(150,45),flags=RT_VALIGN_CENTER,text=2)],
				"fonts":[gFont("Regular",28)],"itemHeight":45}
				</convert>
			</widget>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,90" size="300,40" text="Backdrop:"/>
			<widget name="backdrop" position="1300,140" size="480,270"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,440" size="300,40" text="Poster:"/>
			<widget name="poster" position="1300,490" size="280,420"/>
			<eLabel backgroundColor="grey" position="10,880" size="1275,1"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,885" size="160,40" text="Suchtext:"/>
			<widget name="searchtext" font="Regular;32" position="180,885" size="1100,40"/>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" size="1200,610" title="DMI - TMDB Suche">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel position="860,50" size="1,555" backgroundColor="grey"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,60" size="520,30" text="Title"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="610,60" size="100,30" text="Type"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="730,60" size="100,30" text="Tmdb-id"/>
			<widget enableWrapAround="1" position="10,100" size="840,476" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryPixmapAlphaTest(pos=(10,2), size=(24,24), scale_flags=SCALE_STRETCH, png=9),
				MultiContentEntryText(pos=(40,0),size=(570,28),flags=RT_VALIGN_CENTER,text=7),
				MultiContentEntryText(pos=(610,0),size=(110,28),flags=RT_VALIGN_CENTER,text=0),
				MultiContentEntryText(pos=(730,0),size=(110,28),flags=RT_VALIGN_CENTER,text=2)],
				"fonts":[gFont("Regular",18)],"itemHeight":28}
				</convert>
			</widget>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,60" size="200,30" text="Backdrop:"/>
			<widget name="backdrop" position="870,100" size="320,180"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,300" size="200,30" text="Poster:"/>
			<widget name="poster" position="870,340" size="173,260"/>
			<eLabel backgroundColor="grey" position="10,580" size="850,1"/>
			<eLabel font="Regular;22" foregroundColor="yellow" position="10,582" size="105,28" text="Suchtext:"/>
			<widget name="searchtext" font="Regular;22" position="120,582" size="720,28"/>
		</screen>"""


	def __init__(self, session, title_search, callFromManager=False, event=None, cYear=None, cType=None, serviceName=None):
		Screen.__init__(self, session)
		self.session = session
		self.title_search = title_search
		self.org_title_search = title_search
		self.callFromManager = callFromManager
		self.event = event
		self.content_year = None
		if cYear:
			self.content_year = cYear
		self.content_type = None
		if cType:
			self.content_type = cType
		self.serviceName = serviceName

		self["actions"]  = ActionMap(["DMI_Search_Actions", "OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "MenuActions", "EPGSelectActions"], {
			"cancel"		:	self.keyCancel,
			"red"			:	self.keyInfo,
			"green"			:	self.keyGreen,
			"yellow"		:	self.keyYellow,
			"blue_short"	:	self.keyBlue,
			"blue_long"		:	self.keyBlueLong,
			"ok"			:	self.keyOk,
			"menu"			:	self.keyMenu,
			"info"			:	self.keyInfo,
		}, -1)

		self['key_red'] = Label(_("TMDB-Info"))
		self['key_green'] = Label("")
		if callFromManager:
			self['key_yellow'] 	= Label("")
			self['actions'].actions['yellow'] = None
		else:
			self['key_yellow'] = Label("DataManager")
		self['key_blue'] = Label(_("change search"))
		self['searchtext'] = Label(self.getWidgetSearchText())

		self['backdrop'] = Pixmap()
		self['poster'] = Pixmap()
		self['logo'] = Pixmap()
		self.picload = dict()
		self.downloading = dict()
		self.last_entry = None
		for picType in ("backdrop", "poster", "logo"):
			self.picload[picType] = ePicLoad()
			self.picload[picType + '_conn'] = self.picload[picType].PictureData.connect(boundFunction(self.getPicData, picType))
			self.downloading[picType] = False
		self.av_scale = AVSwitch().getFramebufferScale()
		self.itemlist = []
		self["list"] = List(self.itemlist)
		self["list"].onSelectionChanged.append(self.onSelectionChanged)
		self.listindex = 0
		self.changingDB = False
		self.onLayoutFinish.append(self.onLayoutFinished)

		plugin_path = "/usr/lib/enigma2/python/Plugins/Extensions/DreamMediaInfo/"
		self.db_logo = LoadPixmap(path = plugin_path + "db_logo.svg")
		self.db_update_logo = LoadPixmap(path = plugin_path + "db_update_logo.svg")
		self.tmdb_logo = LoadPixmap(path = plugin_path + "tmdb_logo.svg")

	def onLayoutFinished(self):
		for picType in ("backdrop", "poster", "logo"):
			self.picload[picType].setPara((self[picType].getSize().width(), self[picType].getSize().height(), self.av_scale[0], self.av_scale[1], False, 1, "#FF000000"))
		self.loadPage()

	def getWidgetSearchText(self):
		search_text = self.title_search
		if self.content_year:
			search_text += " (%s - %s)" % (self.content_type.capitalize(), self.content_year)
		else:
			search_text += " (%s)" % self.content_type.capitalize()
		return search_text

	def onSelectionChanged(self, showInfo=True):
		self.setKeyGreenText()
		self.showInfo()

	def setKeyGreenText(self):
		entry = self['list'].getCurrent()
		if entry and entry[8] and self['key_green'].getText() != _("remove"):
			self['key_green'].setText(_("remove"))
		elif entry and entry[8] is None and self['key_green'].getText() != _("add"):
			self['key_green'].setText(_("add"))

	def keyInfo(self):
		entry = self['list'].getCurrent()
		if entry and entry[0] != None:
			self.session.open(dmiDataManagerTMDBinfo, entry[0], entry[2])

	def keyMenu(self):
		entry = self['list'].getCurrent()
		list = []
		addedLinkEntry = False
		if entry and entry[0] != None:
			addedLinkEntry = True
			list.append((_("set link for search text to current entry"), "link_title"))

			if self.org_title_search != self.title_search:
				list.append((_("set link for full search text to current entry"), "link_org_title"))

			db_path = config.plugins.dreammediainfo.db_path.value
			data = _db_get_select(db_path, "SELECT id FROM epg_to_tmdb WHERE tmdb_id = ? LIMIT 1", (entry[2],))
			if data or isTmdbTitleInJson(entry[1]):
				list.append((_("show links for current entry"), "show_links"))

		if list:
			list.append(("--", ""))

		list.append((_("Web-Image-Search"), "websearch"))

		if entry and entry[0] == "tv" and entry[2]:
			list.append(("--", ""))
			list.append((_("Show seasons list"), "seasonslist"))

		if list:
			choice_keys = iter("12345")
			keys = ["" if item[0] == "--" else next(choice_keys, "") for item in list]

			self.session.openWithCallback(
				self.menuCallback,
				ChoiceBox,
				windowTitle = _("Menu DMI TMDB Search"),
				title = _("Please select an option below."),
				list = list,
				keys = keys,
			)

	def menuCallback(self, ret):
		ret = ret and ret[1]
		if ret:
			if ret == "link_title":
				entry = self['list'].getCurrent()
				if self.title_search != entry[1]:
					db_path = config.plugins.dreammediainfo.db_path.value
					data = _db_get_select(db_path, "SELECT id FROM epg_to_tmdb WHERE tmdb_id = ? and epg_title = ? LIMIT 1", (entry[2],self.title_search))
					if data:
						self.session.open(MessageBox,_("The search text '%s' is already linked to current entry.\nAnother link is not needed.") % self.title_search,MessageBox.TYPE_INFO, timeout=7)
					else:
						self.session.openWithCallback(boundFunction(self.setTitleLinkCallback,self.title_search), MessageBox, _("Should the current search text '%s' linked to the entry '%s' ?") % (self.title_search, entry[1]))
				else:
					self.session.open(MessageBox,_("The search text is identical to the current entry.\nA link is not needed."),MessageBox.TYPE_INFO, timeout=5)

			if ret == "link_org_title":
				entry = self['list'].getCurrent()
				if self.title_search != self.org_title_search:
					db_path = config.plugins.dreammediainfo.db_path.value
					data = _db_get_select(db_path, "SELECT id FROM epg_to_tmdb WHERE tmdb_id = ? and epg_title = ? LIMIT 1", (entry[2],self.org_title_search))
					if data:
						self.session.open(MessageBox,_("The full search text '%s' is already linked to the current entry.\nAnother link is not needed.") % self.org_title_search,MessageBox.TYPE_INFO, timeout=7)
					else:
						self.session.openWithCallback(boundFunction(self.setTitleLinkCallback,self.org_title_search), MessageBox, _("Should the full search text '%s' linked to the entry '%s' ?") % (self.org_title_search, entry[1]))

			if ret == "show_links":
				entry = self['list'].getCurrent()
				import dmiTMDBLinks
				self.session.open(dmiTMDBLinks.dmiDataManagerTMDBlinks, tmdb_id=entry[2], tmdb_title=entry[1])

			if ret == "websearch":
				entry = self['list'].getCurrent()
				cTitle = self.org_title_search
				cType = self.content_type
				cYear = self.content_year
				event = self.event
				serviceName = None
				self.session.openWithCallback(self.DreamMediaInfoWebsearchCallback, DreamMediaInfoWebsearch, cTitle, event, cType, cYear, serviceName, None)

			if ret == "seasonslist":
				self.showSeasonsList()

	def DreamMediaInfoWebsearchCallback(self, retValue):
		if retValue:
			self.changingDB = True

	def showSeasonsList(self):
		entry = self['list'].getCurrent()
		if entry:
			id = entry[2]
			lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
			url = "https://api.themoviedb.org/3/tv/%s?api_key=%s&language=%s" % (id, HARDCODED_API_KEY, lang)

			try:
				resp = urllib2.urlopen(url, timeout=4).read()
				j = json.loads(resp)
			except Exception:
				try: j = json.loads(resp.decode("utf-8"))
				except Exception: j = {}

			seasonsData = j.get("seasons",{})

			list = []
			for season in seasonsData:
				seasonNumber = season.get("season_number", None)
				if seasonNumber is not None:
					episodeCount = season.get("episode_count", None)
					seasonName = season.get("name",_("Season %s") % str(seasonNumber))
					airDate = season.get("air_date", None)
					if episodeCount and episodeCount == 1:
						seasonName += _(" - %s episode") % str(episodeCount)
					elif episodeCount:
						seasonName += _(" - %s episodes") % str(episodeCount)
					if airDate:
						seasonName += " (%s)" % str(airDate)
					list.append((str(seasonName), str(seasonNumber), str(id)))

			self.session.openWithCallback(
				self.seasonCallback,
				ChoiceBox,
				windowTitle = _("Menu DMI DataManager"),
				title = _("Please select an option below."),
				list = list,
			)

	def seasonCallback(self, retValue=None):
		s = retValue and retValue[1]
		tv_id = retValue and retValue[2]
		if s and tv_id:
			try:
				lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
				url = "https://api.themoviedb.org/3/tv/%s/season/%s?api_key=%s&language=%s" % (tv_id, s, HARDCODED_API_KEY, lang)
				resp = urllib2.urlopen(url, timeout=4).read()
				try: j = json.loads(resp)
				except Exception:
					try: j = json.loads(resp.decode("utf-8"))
					except Exception: j = {}

				seasonData = j.get("episodes",{})

				list = []
				for ep in seasonData:
					date = ep.get("air_date","")
					name = str(ep.get("name", ""))
					ep_number = int(ep.get("episode_number", 0))
					se = "S%02dE%02d" % (int(s),ep_number)
					episodeName = "%s - %s" % (se, name)
					if date:
						episodeName += " (%s)" % str(date)
					list.append((episodeName, s, tv_id, ep_number))

				self.episode_numbers = 0
				if list:
					self.episode_numbers = len(list)
					self.session.openWithCallback(
						self.episodeCallback,
						ChoiceBox,
						windowTitle = _("Menu DMI DataManager"),
						title = _("Please select an option below."),
						list = list,
					)
				else:
					self.session.open(MessageBox, _("no episodes found for this season"), MessageBox.TYPE_INFO)
			except:
				import traceback
				traceback.print_exc()

	def episodeCallback(self, retValue=None):
		s = retValue and retValue[1]
		tv_id = retValue and retValue[2]
		ep_number = retValue and retValue[3]
		entry = self['list'].getCurrent()

		if s and tv_id and ep_number and entry:
			backdrop_path = entry[3]
			series_name = entry[1]
			try:
				self.session.open(dmiDataManagerTMDBepisodeInfo, tv_id, s, ep_number, series_name, self.episode_numbers, backdrop_path)
			except:
				import traceback
				traceback.print_exc()

	def getImageInfo(self, filename):
		msgTxt = ""
		imageSize = ""
		fileSize = ""
		if PLIinstalled and os_path.exists(filename):
			try:
				img = Image.open(filename)
				imageSize = "%sx%s" % (img.size[0], img.size[1])
			except:
				import traceback, sys
				traceback.print_exc()

		if os_path.exists(filename):
			file_stats = os.stat(filename)
			fileSize = "%s KB" % int(file_stats.st_size/1024)

		msgTxt += "\n\nBildinfo:"
		msgTxt += "\nDatei:" + str("\xe2\x80\x87") + os_path.basename(filename)
		if fileSize:
			msgTxt += "\nGröße: " + fileSize
		if imageSize:
			msgTxt += "\nAuflösung: " + imageSize
		return msgTxt

	def setTitleLinkCallback(self, search_title=None, retValue=False):
		if retValue:
			entry = self['list'].getCurrent()
			if not search_title:
				search_title = self.title_search

			db_path = config.plugins.dreammediainfo.db_path.value
			conn = sqlite3.connect(db_path)
			conn.text_factory = str
			cur = conn.cursor()
			cur.execute('INSERT OR IGNORE INTO epg_to_tmdb(epg_title,tmdb_title,tmdb_id) VALUES (?,?,?)', (search_title, entry[1], entry[2]))
			conn.commit()
			conn.close()

			self.changingDB = True

	def loadPage(self, callBack=None):
		global starttime
		starttime = time.time()

		if not callBack:
			callBack = self.downloadData
		query_title = urllib.quote_plus(self.title_search)
		query_title = query_title.replace("+-+","-")
		lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
		url = "https://api.themoviedb.org/3/search/multi?api_key=" + HARDCODED_API_KEY + "&language=" + lang + "&query=" + query_title

		agent = getRandomUserAgent()
		sniFactory = WebClientContextFactory(url) if "https" in url else None
		getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadData).addErrback(self.downloadErrorInfo, url)

	def downloadData(self, data):
		data_json = json.loads(data)
		if 'results' in data_json and not data_json['results']:
			if "_" in self.title_search:
				title_search = self.title_search.split("_")
			else:
				title_search = self.title_search.split(" - ")
			if len(title_search)>1:
				self.title_search = title_search[0]
				self['searchtext'].setText(self.getWidgetSearchText())
				self.loadPage(self.downloadData2)
				return
		self.downloadData2(data)

	def downloadData2(self, data, updateList=False):
		self.downloadedData = data
		data_json = json.loads(data)
		self.itemlist = []
		if 'results' in data_json:
			listindex = ""
			for each in data_json['results']:
				tmdb_id = str(each['id'])
				media_type = str(each['media_type'])
				if media_type in ['tv', 'movie']:
					year = ""
					if media_type == "movie" and 'release_date' in each and each['release_date']:
						year = each['release_date'].split("-")[0]
					elif media_type == "tv" and 'first_air_date' in each and each['first_air_date']:
						year = each['first_air_date'].split("-")[0]
					if 'name' in each:
						title = str(each['name'])
					if 'title' in each:
						title = str(each['title'])
					if 'backdrop_path' in each and each['backdrop_path']:
						backdrop = url = "http://image.tmdb.org/t/p/w1280"+str(each['backdrop_path'])
					else:
						backdrop = ''
					if 'poster_path' in each and each['poster_path']:
						poster = url = "http://image.tmdb.org/t/p/w500"+str(each['poster_path'])
					else:
						poster = ''
					if 'vote_average' in each:
						rating = str(each['vote_average'])
					else:
						rating = 0
					show_title = title
					if year:
						show_title = title + " (%s)" % year
					logo = self.tmdb_logo

					idDB = None
					db_path = config.plugins.dreammediainfo.db_path.value
					data = _db_get_select(db_path, 'SELECT id FROM media_cache where type = ? and tmdb_id = ?', (media_type,tmdb_id))

					if data and data[0]:
						logo = self.db_logo
						idDB = data[0]

					self.itemlist.append((media_type, title, tmdb_id, backdrop, poster, rating, year, str(show_title), idDB, logo))
					if listindex == "" and media_type == "movie" and media_type == self.content_type and title == self.org_title_search and year == self.content_year:
						listindex = len(self.itemlist)-1
					if listindex == "" and media_type == "tv" and media_type == self.content_type and title == self.org_title_search and year <= self.content_year:
						listindex = len(self.itemlist)-1
		if not self.itemlist:
			self.itemlist.append((None, _("no search results found"), "", "","","","",_("no search results found"), None, self.tmdb_logo))
		if updateList:
			self["list"].updateList(self.itemlist)
		else:
			if listindex:
				self["list"].updateList(self.itemlist)
				self["list"].index = listindex
			else:
				self["list"].setList(self.itemlist)

	def showInfo(self):
		entry = self['list'].getCurrent()
		if not entry or entry[0] == None or entry == self.last_entry:
			return
		self.last_entry = entry
		self['backdrop'].hide()
		self['poster'].hide()
		self['logo'].hide()
		backdrop = entry[3]
		poster = entry[4]
		urls = [(poster, "poster"), (backdrop, "backdrop")]
		for each in urls:
			(url, type) = each
			if url is not None:
				if url != "":
					filename, file_extension = os.path.splitext(url)
					save_name = "/tmp/dmi_"+type+file_extension
					agent = getRandomUserAgent()
					sniFactory = WebClientContextFactory(url) if "https" in url else None
					self.downloading[type] = save_name
					if hasattr(self.picload[type], "startDecodeBuffer"):
						getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.getPageCallback, type, save_name).addErrback(self.downloadErrorInfo, url)
					else:
						downloadPage(url, save_name, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadCallback, type, save_name).addErrback(self.downloadErrorInfo, url)

	def getPageCallback(self, data, type, save_name):
		try:
			if self.downloading[type] == save_name:
				self.picload[type].startDecodeBuffer(bytearray(data), len(data), False)
				del data
		except:
			import traceback, sys
			traceback.print_exc()
	
	def getPicData(self, type=None, picInfo=None):
		ptr = self.picload[type].getData()
		if ptr != None:
			self[type].setPixmap(ptr)
			self[type].show()
		del ptr

	def downloadCallback(self, retValue, type, save_name):
		pic = LoadPixmap(path=save_name)
		self[type].setPixmap(pic)
		del pic
		self[type].show()

	def downloadErrorInfo(self, error, url):
		pass

	def keyOk(self):
		entry = self['list'].getCurrent()
		if entry and entry[0] != None:
			if entry[8]:
				#load saved picture data from db
				data = _db_get_select(config.plugins.dreammediainfo.db_path.value, 'SELECT * FROM media_cache where id = ?', (entry[8],))
				poster_path = data[7]
				backdrop_path = data[8]
				logo_path = data[9]
				data = (entry[8], entry[1], entry[0], poster_path, backdrop_path, entry[5], entry[2], logo_path, entry[6], entry[1])
				self.session.openWithCallback(self.TMDBelectorCallback, dmiDataManagerTMDBelector, "backdrops", data)
			else:
				self.session.openWithCallback(boundFunction(self.addCallback, entry), MessageBox,_("The entry does not yet exist in the database.\nTo edit the standard images, the entry must first be saved in the database.\n\nShould the entry be saved to the database?"))

	def TMDBelectorCallback(self, retValue):
		if retValue:
			self.changingDB = True

	def keyCancel(self):
		if self.event and self.changingDB:
			title, short, desc, dur = _event_data(self.event)
			ident = (title or "") + (short or "")[:60] + (desc or "")[:60]
			from Components.Converter.DreamMediaInfo import DreamMediaInfo
			if ident in DreamMediaInfo._event_data_map:
				del DreamMediaInfo._event_data_map[ident]
				for inst in DreamMediaInfo.instances:
					if ident == inst._last_ident:
						inst._last_ident = ""
						inst._text = ""
						inst.changed((inst.CHANGED_ALL,))
		self.close(self.changingDB)

	def keyPoster(self):
		pass

	def keyGreen(self):
		entry = self['list'].getCurrent()
		if entry and entry[0] != None:
			if entry[8]:
				self.session.openWithCallback(boundFunction(self.deleteEntryCallback, entry), MessageBox,_("Should the entry '%s' be deleted from the database?") % entry[7])
			else:
				self.session.openWithCallback(boundFunction(self.addCallback, entry),MessageBox,_("Should '%s' be stored in the database?") % entry[7])

	def deleteEntryCallback(self, entryData, retValue):
		if retValue and entryData and entryData[8]:
			try:
				id = entryData[8]
				db_key = None
				data = _db_get_select(config.plugins.dreammediainfo.db_path.value, 'SELECT key, poster_path, backdrop_path, logo_path FROM media_cache WHERE id = ?', (id,))

				conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
				conn.text_factory = str
				cur = conn.cursor()
				cur.execute('DELETE FROM media_cache WHERE id = ?', (id,))

				key = str(entryData[2]) + "|%"
				cur.execute('DELETE FROM episode_cache WHERE key LIKE ?', (key,))
				cur.execute('DELETE FROM match_cache WHERE key LIKE ?', (key,))

				conn.commit()
				conn.close()

				self.changingDB = True
				self.changeEntry(logo = "tmdb_logo", idDB = None)

				if data:
					db_key = data[0]
					deleteEventData = []
					from Components.Converter.DreamMediaInfo import DreamMediaInfo
					for eventData in DreamMediaInfo._event_data_map:
						if db_key == DreamMediaInfo._event_data_map[eventData][1].get("db_key"):
							deleteEventData.append(eventData)
					for deleteDataEntry in deleteEventData:
						del DreamMediaInfo._event_data_map[deleteDataEntry]

					for imageType in ("backdrop", "poster", "logo"):
						if imageType == "backdrop":
							filename = data[2]
						elif imageType == "poster":
							filename = data[1]
						elif imageType == "logo":
							filename = data[3]

						if filename:
							filename_base = os.path.splitext(filename)[0].lstrip('/')
							ext = os.path.splitext(filename)[1] or ".jpg"
							filename = "%s_%s%s" % (filename_base, imageType, ext)
							pic_name = os.path.join(DMI_IMAGE_PATH, filename)

							if os_path.exists(pic_name):
								os.remove(pic_name)

			except:
				import traceback
				traceback.print_exc()

	def addCallback(self, entryData, retValue):
		if entryData and retValue:
			backdrop = entryData[3].replace("/w500","/w1280")
			media_type = entryData[0]
			tmdb_id = entryData[2]
			original_title = entryData[1]
			original_title = original_title.replace("\xe2\x80\x93","-") # replace special '-'
			original_title = original_title.replace("\xe2\x80\x94","-") # replace special '-'
			original_title = original_title.replace("—", "-")
			year = entryData[6]

			lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
			img_langs = "en,null,%s" % lang

			url = "https://api.themoviedb.org/3/%s/%s?api_key=%s&append_to_response=credits,release_dates,content_ratings,images&language=%s&include_image_language=%s" % (
				media_type, tmdb_id, HARDCODED_API_KEY, lang, img_langs)

			detresp = urllib2.urlopen(url, timeout=6).read()

			try: det = json.loads(detresp)
			except Exception:
				try: det = json.loads(detresp.decode("utf-8"))
				except Exception: det = {}

			best_result = det or {}
			best_result["_type"] = media_type
			cleaned_data = _clean_media_json(best_result, is_series = (media_type == "tv"))

			try:
				storage_title = original_title.lower()
				if media_type == "movie" and year:
					storage_key = "%s_%s_movie" % (storage_title, year)
				elif media_type == "movie":
					storage_key = "%s_movie" % storage_title
				else:
					storage_key = "%s_tv" % storage_title
				cleaned_data["db_key"] = storage_key

				idDB = _db_set(config.plugins.dreammediainfo.db_path.value, storage_key, original_title, media_type, cleaned_data)
				self.changingDB = True
				self.changeEntry(logo = "db_logo", idDB = idDB)
			except Exception as e:
				pass

			return

			idDB = self.eiDB.addContent(entryData[1], entryData[0], entryData[4], backdrop, entryData[5], entryData[2],entryData[6], addbyUser=True)
			self.changingDB = True

			self.changeEntry(logo = "db_logo", idDB = idDB)

	def changeEntry(self, logo = "db_logo", idDB = None):
		try:
			index = self["list"].index
			data = list(self["list"].list[index])
			if logo == "tmdb_logo":
				data[9] = self.tmdb_logo
			elif logo == "db_update_logo":
				data[9] = self.db_update_logo
			else:
				data[9] = self.db_logo
			data[8] = idDB
			self["list"].list[index] = tuple(data)
			self["list"].updateList(self["list"].list)
			self.setKeyGreenText()
		except:
			import traceback, sys
			traceback.print_exc()

	def keyBlue(self):
		entry = self['list'].getCurrent()
		search_txt = self.title_search
		if entry and entry[0] != None:
			search_txt = entry[1]
		self.session.openWithCallback(
			self.newSearchCallback,
			NTIVirtualKeyBoard,
			title = _("Enter text to search for"),
			text = search_txt)

	def keyBlueLong(self):
		search_txt = self.org_title_search
		self.session.openWithCallback(
			self.newSearchCallback,
			NTIVirtualKeyBoard,
			title = _("Enter text to search for"),
			text = search_txt)

	def newSearchCallback(self, retValue=None):
		if retValue:
			self.title_search = retValue
			self['searchtext'].setText(self.getWidgetSearchText())
			self.loadPage()

	def keyYellow(self):
		if not self.callFromManager:
			entry = self['list'].getCurrent()

			media_type = entry[0]
			tmdb_id = entry[2]
			db_key = None

			if media_type is None:
				db_key = "%s_%s" % (self.org_title_search.lower(), self.content_type)

			self.session.openWithCallback(self.keyYellowCallback, dmiDataManagerTMDB, type = media_type, tmdb_id = tmdb_id, db_key = db_key)

	def keyYellowCallback(self, retValue=None):
		if retValue:
			self.downloadData2(self.downloadedData, updateList=True)
			self.setKeyGreenText()
			self.changingDB = True
