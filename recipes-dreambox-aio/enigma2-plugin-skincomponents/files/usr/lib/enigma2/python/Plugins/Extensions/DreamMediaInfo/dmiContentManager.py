# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

from __future__ import print_function
from Components.ActionMap import *
from Components.Label import Label
from Components.Sources.StaticText import StaticText
from Components.ScrollLabel import ScrollLabel
from Components.config import config, NoSave, ConfigText, ConfigSelection, getConfigListEntry
from Components.ConfigList import ConfigList, ConfigListScreen
from Components.Sources.List import List
from Components.Pixmap import Pixmap
from Components.AVSwitch import AVSwitch
from Tools.Directories import fileExists
from Tools.Notifications import AddPopup
from Tools.BoundFunction import boundFunction
from Tools.LoadPixmap import LoadPixmap
from enigma import getDesktop, eTimer, eServiceReference, ePixmap, gPixmapPtr, eSize, ePoint, eServiceCenter, iServiceInformation, ePicLoad
from ServiceReference import ServiceReference
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from twisted.web import client, error as weberror
from twisted.internet import defer, reactor
from twisted.internet.ssl import ClientContextFactory
from twisted.internet.threads import deferToThread
from twisted.internet.defer import Deferred
from twisted.web.client import getPage, downloadPage
from twisted.internet._sslverify import ClientTLSOptions

try:
	from urllib.parse import urlparse
except ImportError:
	from urlparse import urlparse

import sys, os, re, shutil, time, json, gzip, requests, sqlite3, urllib
from threading import Thread
from os import listdir as os_listdir, path as os_path, mkdir as os_mkdir
from datetime import datetime, timedelta
from time import localtime, mktime
import random
import glob
from Components.Renderer.DreamMediaInfoImage import TMDB_BASE_URL, DMI_IMAGE_PATH
from Components.Converter.DreamMediaInfo import DreamMediaInfo, resetJsonLinksData
from Plugins.Extensions.DreamMediaInfo.dmi_api import log, IGNORED_TITLES, custom_titles, default_titles, CUSTOM_IGNORED_TITLES_PATH
from Plugins.Extensions.DreamMediaInfo.plugin import _
from Plugins.Extensions.DreamMediaInfo.dmiWebImageSearch import DreamMediaInfoWebsearch
from Plugins.Extensions.DreamMediaInfo import dmiTMDBLinks
import urllib.request as urllib2

from enigma import ePicLoad
from Components.AVSwitch import AVSwitch

sz_w = getDesktop(0).size().width()

HARDCODED_API_KEY = "0110d378d44cde97e9f03654d3635022"


def getRandomUserAgent():
	useragents = [
		'Mozilla/5.0 (compatible; Konqueror/4.5; FreeBSD) KHTML/4.5.4 (like Gecko)',
		'Mozilla/5.0 (Windows NT 6.1; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/36.0.1985.67 Safari/537.36',
		'Mozilla/5.0 (Windows NT 6.1; WOW64; rv:33.0) Gecko/20100101 Firefox/33.0',
		'Mozilla/5.0 (Windows NT 6.1; WOW64; rv:35.0) Gecko/20120101 Firefox/35.0',
		'Mozilla/5.0 (Windows NT 6.3; rv:36.0) Gecko/20100101 Firefox/36.0',
		'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:91.0) Gecko/20100101 Firefox/91.0'
	]
	return random.choice(useragents)


class WebClientContextFactory(ClientContextFactory):
	def __init__(self, url=None):
		domain = urlparse(url).netloc
		self.hostname = domain

	def getContext(self, hostname=None, port=None):
		ctx = ClientContextFactory.getContext(self)
		if self.hostname and ClientTLSOptions is not None:
			ClientTLSOptions(self.hostname, ctx)
		return ctx


class dmiDataManagerTMDB(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiDataManagerTMDB" position="center,center" size="1920,1080" title="DreamMediaInfo - DataManager - TMDB">
			<eLabel backgroundColor="#41535c" cornerDia="40,top" position="0,0" size="1920,70" zPosition="-1"/>
			<eLabel backgroundColor="#28343b" cornerDia="40,bottom" position="0,70" size="1920,1010" zPosition="-3"/>
			<widget backgroundColor="#41535c" font="Regular;42" foregroundColor="white" position="60,12" render="Label" size="1280,48" source="Title"/>
			<widget backgroundColor="#41535c" font="Regular;40" foregroundColor="white" halign="right" position="1360,14" render="Label" size="500,40" source="global.CurrentTime">
				<convert type="ClockToText">Format:%a %d.%m.  %H:%M</convert>
			</widget>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="20,100" size="1880,880" zPosition="-2"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="50,115" size="140,45" text="Title" transparent="1"/>
			<widget font="Regular;40" backgroundColor="#28343b" foregroundColor="white" halign="center" valign="center" position="35,107" size="1850,56" name="text" cornerDia="56" zPosition="1"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="740,115" size="120,45" text="Jahr" transparent="1"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="855,115" size="80,45" text="Typ" transparent="1"/>
			<eLabel backgroundColor="#41535c" position="40,170" size="1840,2" zPosition="1"/>
			<widget enableWrapAround="1" position="40,180" size="920,780" render="Listbox" scrollbarMode="showOnDemand" source="list" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryText(pos=(10,0),size=(660,60),flags=RT_VALIGN_CENTER,text=1),
				MultiContentEntryText(pos=(675,0),size=(100,60),flags=RT_HALIGN_RIGHT|RT_VALIGN_CENTER,text=8),
				MultiContentEntryText(pos=(800,0),size=(100,60),flags=RT_HALIGN_CENTER|RT_VALIGN_CENTER,text=2),],
				"fonts":[gFont("Regular",32)],"itemHeight":60}
				</convert>
			</widget>
			<eLabel font="Regular;40" foregroundColor="#768b94" position="980,115" shadowColor="black" shadowOffset="-3,0" halign="right" size="900,50" text="Backdrop / Poster / Logo" transparent="1"/>
			<widget cornerDia="26" name="backdrop" position="980,190" size="900,506"/>
			<widget cornerDia="26" name="poster" position="980,710" size="173,260"/>
			<widget name="logo" position="1300,720" size="500,240"/>
			<eLabel backgroundColor="red" cornerDia="40,bottom" position="0,1062" size="640,18"/>
			<eLabel backgroundColor="yellow" cornerDia="40,bottom" position="1280,1062" size="640,18"/>
			<eLabel backgroundColor="green" position="620,1062" size="680,18"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_red" position="0,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_green" position="640,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_yellow" position="1280,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,110" size="1800,930" title="DMI DataManager - TMDB">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel backgroundColor="grey" position="1285,80" size="1,840"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="20,90" size="600,40" text="Title"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="880,90" size="150,40" text="Type"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1020,90" size="150,40" text="Tmdb-id"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1180,90" size="80,40" text="Year"/>
			<widget name="text" position="10,90" backgroundColor="black" foregroundColor="#eeeeee" font="Regular;42" size="1260,50" halign="center" zPosition="1"/>
			<widget enableWrapAround="1" position="10,150" size="1260,765" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryText(pos=(10,0),size=(850,45),flags=RT_VALIGN_CENTER,text=9),
				MultiContentEntryText(pos=(870,0),size=(150,45),flags=RT_VALIGN_CENTER,text=2),
				MultiContentEntryText(pos=(1020,0),size=(150,45),flags=RT_VALIGN_CENTER,text=6),
				MultiContentEntryText(pos=(1180,0),size=(70,45),flags=RT_VALIGN_CENTER,text=8)],
				"fonts":[gFont("Regular",28)],"itemHeight":45}
				</convert>
			</widget>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,90" size="300,40" text="Backdrop:"/>
			<widget name="backdrop" position="1300,140" size="480,270"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,440" size="300,40" text="Poster:"/>
			<widget name="poster" position="1300,490" size="120,180"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,700" size="300,40" text="Logo:"/>
			<widget name="logo" position="1300,750" size="480,160"/>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" size="1200,610" title="DMI DataManager - TMDB">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel position="860,50" size="1,555" backgroundColor="grey"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="15,60" size="520,30" text="Title"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="570,60" size="100,30" text="Type"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="670,60" size="100,30" text="Tmdb-id"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="780,60" size="60,30" text="Year"/>
			<widget name="text" position="10,57" backgroundColor="black" foregroundColor="#eeeeee" font="Regular;30" size="840,35" halign="center" zPosition="1"/>
			<widget enableWrapAround="1" position="10,100" size="840,504" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryText(pos=(10,0),size=(550,28),flags=RT_VALIGN_CENTER,text=9),
				MultiContentEntryText(pos=(560,0),size=(110,28),flags=RT_VALIGN_CENTER,text=2),
				MultiContentEntryText(pos=(675,0),size=(110,28),flags=RT_VALIGN_CENTER,text=6),
				MultiContentEntryText(pos=(780,0),size=(50,28),flags=RT_VALIGN_CENTER,text=8)],
				"fonts":[gFont("Regular",18)],"itemHeight":28}
				</convert>
			</widget>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,60" size="200,30" text="Backdrop:"/>
			<widget name="backdrop" position="870,100" size="320,180"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,300" size="200,30" text="Poster:"/>
			<widget name="poster" position="870,340" size="67,100"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,460" size="200,30" text="Logo:"/>
			<widget name="logo" position="870,500" size="320,100"/>
		</screen>"""

	def __init__(self, session, showTitle="", db_key=None, type=None, tmdb_id=None):
		Screen.__init__(self, session)
		self.session = session
		self.showTitle = showTitle
		self.db_key = db_key
		self.type = type
		self.tmdb_id = tmdb_id

		self["actions"] = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "MenuActions", "EPGSelectActions"], {
			"cancel":	self.keyCancel,
			"red":		self.keyInfo,
			"green":	self.keyGreen,
			"yellow":	self.keyYellow,
			"ok":		self.keyOk,
			"menu":		self.keyMenu,
			"info":		self.keyInfo
		}, -1)

		self["NumberActions"] = NumberActionMap(["NumberActions"],
		{
			"1": self.keyNumberGlobal,
			"2": self.keyNumberGlobal,
			"3": self.keyNumberGlobal,
			"4": self.keyNumberGlobal,
			"5": self.keyNumberGlobal,
			"6": self.keyNumberGlobal,
			"7": self.keyNumberGlobal,
			"8": self.keyNumberGlobal,
			"9": self.keyNumberGlobal,
			"0": self.keyNumberGlobal
		})

		self['key_red'] = Label(_("TMDB-Info"))
		self['key_green'] = Label(_("select images"))
		self['key_yellow'] = Label(_("delete entry"))
		self['key_blue'] = Label("")

		self['text'] = Label("")
		self['text'].hide()

		self['backdrop'] = Pixmap()
		self['poster'] = Pixmap()
		self['logo'] = Pixmap()
		self.picload = dict()
		for picType in ("backdrop", "poster", "logo"):
			self.picload[picType] = ePicLoad()
			self.picload[picType + '_conn'] = self.picload[picType].PictureData.connect(boundFunction(self.getPicData, picType))
		self.av_scale = AVSwitch().getFramebufferScale()

		self.hide_timer = eTimer()
		self.hide_timer_conn = self.hide_timer.callback.append(self.hideTXT)
		self.txt = ""
		self.cur_idx = -1
		self.cur_key = ""
		self.keys_dict = {'0': ['0'], '1': ['1'], '2': ['2', 'A', 'B', 'C'], '3': ['3', 'D', 'E', 'F'], '4': ['4', 'G', 'H', 'I'], '5': ['5', 'J', 'K', 'L'], '6': ['6', 'M', 'N', 'O'], '7': ['7', 'P', 'Q', 'R', 'S'], '8': ['8', 'T', 'U', 'V'], '9': ['9', 'W', 'X', 'Y', 'Z']}

		self.downloading = dict()
		self.downloading["poster"] = False
		self.downloading["backdrop"] = False
		self.downloading["logo"] = False

		self.itemlist = []
		self["list"] = List(self.itemlist)
		self.showInfo_onSelectionChange = False
		self["list"].onSelectionChanged.append(self.onSelectionChanged)
		self.listindex = 0
		self.changeData = False
		self.onLayoutFinish.append(self.onLayoutFinished)

	def onLayoutFinished(self):
		self.loadPage(firstRun=True)
		for picType in ("backdrop", "poster", "logo"):
			self.picload[picType].setPara((self[picType].getSize().width(), self[picType].getSize().height(), self.av_scale[0], self.av_scale[1], False, 1, "#FF000000"))

	def onSelectionChanged(self):
		if self.showInfo_onSelectionChange:
			self.showTitle = None
			self.downloading["poster"] = False
			self.downloading["backdrop"] = False
			self.downloading["logo"] = False
			self.showInfo()

	def keyInfo(self):
		entry = self['list'].getCurrent()
		if entry and entry[6]:
			self.session.open(dmiDataManagerTMDBinfo, entry[2], entry[6])
		else:
			return False

	def keyNumberGlobal(self, number):
		if self.txt != number:
			self.txt = number
			self.cur_idx = -1
		count = len(self.keys_dict[str(number)]) - 1

		if self.cur_idx < count:
			self.cur_idx += 1
		else:
			self.cur_idx = 0
		self.cur_key = str(self.keys_dict[str(number)][self.cur_idx])
		self['text'].setText(str(self.cur_key))
		self['text'].show()
		self.hide_timer.start(2000, True)

		selitem = filter(lambda item: item[1].upper().startswith(self.cur_key), self.itemlist)
		if selitem:
			l_idx = self.itemlist.index(selitem[0])
			self['list'].setIndex(l_idx)
			self.showInfo()

	def hideTXT(self):
		self['text'].hide()

	def keyMenu(self):
		entry = self['list'].getCurrent()
		if entry:
			list = []
			if entry[2] == "tv" and entry[6]:
				list.append((_("Show seasons list"), "seasonslist"))
			list.append((_("Search (TMDB)"), "tmdbsearch"))
			list.append((_("Web-Image-Search"), "websearch"))
			if entry:
				list.append((_("show saved links for current entry"), "show_linked_title"))
			list.append((_("show all saved links"), "show_all_linked_title"))
			list.append((_("create new link for current entry"), "create_linked_title"))

			entryTitle = entry[1].lower()
			if entry and not entry[6] and entryTitle.endswith("*"):
				entryTitle = entryTitle.rstrip("*")
			if entryTitle.lower() in custom_titles:
				list.append((_("remove entry from own ignored titles"), "remove_ignored_title"))
			elif entryTitle.lower() in default_titles:
				list.append((_("entry is in default ignored titles"), "default_ignored_title"))
			else:
				list.append((_("add entry to own ignored titles"), "add_ignored_title"))
			list.append((_("edit db entry data"), "edit_data"))

			self.session.openWithCallback(
				self.menuCallback,
				ChoiceBox,
				windowTitle = _("Menu DMI DataManager"),
				title = _("Please select an option below."),
				list = list,
			)

	def menuCallback(self, ret):
		ret = ret and ret[1]
		if ret:
			if ret == "websearch":
				entry = self['list'].getCurrent()
				cTitle = entry[1]
				cType = entry[2]
				cYear = entry[8]
				event = None
				serviceName = None
				self.session.openWithCallback(self.WebImageSearchCallback, DreamMediaInfoWebsearch, cTitle, event, cType, cYear, serviceName, entry)
			elif ret == "seasonslist":
				self.showSeasonsList()
			elif ret == "edit_data":
				entry = self['list'].getCurrent()
				media_id = entry[0]
				if media_id:
					self.session.openWithCallback(self.TMDBEditCallback, dmiDataManagerTMDBdataEdit, media_id)
			elif ret == "tmdbsearch":
				entry = self['list'].getCurrent()
				title = entry[1]
				event = None
				year = entry[8]
				type = entry[2]
				from dmiTMDBSearch import dmiTMDBsearch
				self.session.openWithCallback(self.TMDBSearchCallback, dmiTMDBsearch, title, False, event, year, type, None)
			elif ret == "show_linked_title":
				entry = self['list'].getCurrent()
				entryTitle = entry[1].lower()
				if entry and not entry[6] and entryTitle.endswith("*"):
					entryTitle = entryTitle.rstrip("*")
				self.showLinkedTitle(entry[6], entryTitle)
			elif ret == "show_all_linked_title":
				self.showLinkedTitle()
			elif ret in ("add_ignored_title", "remove_ignored_title", "default_ignored_title"):
				entry = self['list'].getCurrent()
				entryTitle = entry[1].lower()
				if entry and not entry[6] and entryTitle.endswith("*"):
					entryTitle = entryTitle.rstrip("*")
				if ret == "add_ignored_title":
					custom_titles.append(entryTitle)
					self.session.open(MessageBox, _("the entry '%s' was added to custom ignored list") % entryTitle, MessageBox.TYPE_INFO)
				elif ret == "remove_ignored_title":
					custom_titles.remove(entryTitle)
					self.session.open(MessageBox, _("the entry '%s' was removed from custom ignored list") % entryTitle, MessageBox.TYPE_INFO)
				elif ret == "default_ignored_title":
					self.session.open(MessageBox, _("the entry '%s' is in default ignored list.\nThe entry can't remove from default ignored list") % entryTitle, MessageBox.TYPE_INFO)
					return

				custom_titles_txt = "# Diese Datei enthält die Standardtitel, die immer ignoriert werden sollen und somit bei TMDB nicht angefragt (eine Zeile pro Titel).\n\n"
				custom_titles_txt += "\n".join(custom_titles) + "\n"
				custom_file = open(CUSTOM_IGNORED_TITLES_PATH, "w+")
				custom_file.write(custom_titles_txt)
				custom_file.close()
				IGNORED_TITLES = default_titles + custom_titles

			elif ret == "create_linked_title":
				try:
					entry = self['list'].getCurrent()
					entryTitle = entry[1]
					if entry and not entry[6] and entryTitle.endswith("*"):
						entryTitle = entryTitle.rstrip("*")
					linkEntry = (entryTitle, entryTitle, "", "", "")
					self.session.openWithCallback(self.createJsonLinkCallback, dmiTMDBLinks.dmiDataManagerTMDBjsonLinkEdit, link=linkEntry, action="new")
				except:
					import traceback, sys
					traceback.print_exc()

		return False

	def createJsonLinkCallback(self, retValue=None):
		if retValue:
			resetJsonLinksData()
			self.changeData = True

	def showLinkedTitle(self, tmdb_id=None, tmdb_title=None):
		try:
			self.session.openWithCallback(self.showLinkedTitleCallback, dmiTMDBLinks.dmiDataManagerTMDBlinks, tmdb_id, tmdb_title)
		except:
			import traceback
			traceback.print_exc()

	def showLinkedTitleCallback(self, retValue):
		if retValue:
			self.changeData = True

	def WebImageSearchCallback(self, retValue):
		if retValue:
			self.listindex = self['list'].getIndex()
			self.loadPage()
			self.changeData = True

	def TMDBSearchCallback(self, retValue):
		if retValue:
			self.listindex = self['list'].getIndex()
			self.loadPage()
			self.changeData = True

	def TMDBEditCallback(self, retValue=None):
		if retValue:
			self.listindex = self['list'].getIndex()
			self.loadPage()
			self.changeData = True

	def showSeasonsList(self):
		entry = self['list'].getCurrent()
		if entry:
			id = entry[0]
			conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
			conn.text_factory = str
			cur = conn.cursor()
			cur.execute('SELECT tmdb_id, data FROM media_cache where id = ?', (id,))
			data = cur.fetchone()
			conn.close()

			try:
				id = data[0]
				data = json.loads(data[1] or "{}")
			except:
				data = {}

			number_of_seasons = data.get("number_of_seasons", 0)

			lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
			url = "https://api.themoviedb.org/3/tv/%s?api_key=%s&language=%s" % (id, HARDCODED_API_KEY, lang)
			resp = urllib2.urlopen(url, timeout=4).read()
			try:
				j = json.loads(resp)
			except Exception:
				try:
					j = json.loads(resp.decode("utf-8"))
				except Exception:
					j = {}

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
				try:
					j = json.loads(resp)
				except Exception:
					try:
						j = json.loads(resp.decode("utf-8"))
					except Exception:
						j = {}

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
			poster_path = entry[4]
			series_name = entry[1]
			try:
				self.session.open(dmiDataManagerTMDBepisodeInfo, tv_id, s, ep_number, series_name, self.episode_numbers)
			except:
				import traceback
				traceback.print_exc()

	def loadPage(self, firstRun=False):
		self.itemlist = []
		self.startEntry = None

		conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
		conn.text_factory = str
		cur = conn.cursor()
		cur.execute('SELECT * FROM media_cache')
		data = cur.fetchall()
		conn.close()

		if data:
			for each in data:
				(id, key, title, type, tmdb_id, data, ts, poster, backdrop, logo) = each
				try:
					data = json.loads(data or "{}")
				except:
					data = {}
				year = str((data.get("release_date") or data.get("first_air_date") or "")[:4])
				rating = "%.1f" % float(data.get("vote_average", 0) or 0)
				if not tmdb_id:
					title += "*"
				show_title = str(title)
				if year:
					show_title = str(title + " (%s)" % year)

				self.itemlist.append((id, str(title), type, poster, backdrop, rating, tmdb_id, logo, year, show_title, key))
				if firstRun and self.db_key and (self.db_key == key):
					self.startEntry = self.itemlist[-1]
				elif firstRun and self.type and self.tmdb_id and (self.type == type and self.tmdb_id == tmdb_id):
					self.startEntry = self.itemlist[-1]
		self.itemlist.sort(key=lambda x:x[1].lower())
		if self.startEntry:
			self.listindex = self.itemlist.index(self.startEntry)
		self.showInfo_onSelectionChange = False
		self["list"].setList(self.itemlist)
		if self.listindex > len(self.itemlist) - 1:
			self.listindex = len(self.itemlist) - 1
		self.showInfo_onSelectionChange = True
		self["list"].setIndex(self.listindex)
		if self.listindex == 0:
			self.showInfo()

	def showInfo(self):
		entry = self['list'].getCurrent()
		if entry == None:
			return
		self['backdrop'].setPixmap(gPixmapPtr())
		self['poster'].setPixmap(gPixmapPtr())
		self['logo'].setPixmap(gPixmapPtr())
		urls = [(entry[3], "poster", "w500"), (entry[4], "backdrop", "w780"), (entry[7], "logo", "w500")]
		for each in urls:
			(url, type, resolution) = each
			if url is not None and url != "":
				full_url = TMDB_BASE_URL + resolution + url
				filename, file_extension = os.path.splitext(url)
				save_name = "/tmp/dmi_" + type + file_extension

				local_filename = filename + "_" + type + file_extension
				local_filename = os.path.join(DMI_IMAGE_PATH, local_filename.lstrip("/"))

				if os.path.exists(local_filename):
					self.downloading[type] = local_filename
					self.downloadCallback(True, type, local_filename)
				else:
					agent = getRandomUserAgent()
					self.downloading[type] = save_name
					sniFactory = WebClientContextFactory(full_url) if "https" in full_url else None
					if hasattr(self.picload[type], "startDecodeBuffer"):
						getPage(full_url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.getPageCallback, type, save_name).addErrback(self.downloadErrorInfo, full_url)
					else:
						downloadPage(full_url, save_name, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadCallback, type, save_name).addErrback(self.downloadErrorInfo, full_url)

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
		del ptr

	def downloadCallback(self, retValue, type, save_name):
		try:
			if self.downloading[type] == save_name:
				pic = LoadPixmap(path=save_name)
				self[type].setPixmap(pic)
				del pic
		except:
			import traceback, sys
			traceback.print_exc()

	def downloadErrorInfo(self, error, url):
		pass

	def keyOk(self):
		entry = self['list'].getCurrent()
		if entry and entry[6]:
			self.keyGreen()
		else:
			return False

	def keyCancel(self):
		self.close(self.changeData)

	def keyPoster(self):
		pass

	def keyGreen(self):
		entry = self['list'].getCurrent()
		if entry and entry[6]:
			self.session.openWithCallback(self.TMDBelectorCallback, dmiDataManagerTMDBelector, "backdrops", entry)
		else:
			return False

	def TMDBelectorCallback(self, retValue):
		if retValue:
			self.listindex = self['list'].getIndex()
			self.loadPage()
			self.changeData = True

	def keyYellow(self):
		entry = self['list'].getCurrent()
		if entry:
			self.session.openWithCallback(boundFunction(self.deleteEntryCallback, entry[0]),MessageBox,_("Do you really want to delete then entry '%s' from the database?") % entry[1])

	def deleteEntryCallback(self, id, retValue):
		if retValue and id:
			self.listindex = self['list'].getIndex()
			entry = self['list'].getCurrent()

			try:
				conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
				conn.text_factory = str
				cur = conn.cursor()
				cur.execute('DELETE FROM media_cache WHERE id = ?', (id,))

				key = str(entry[6]) + "|%"
				cur.execute('DELETE FROM episode_cache WHERE key LIKE ?', (key,))
				cur.execute('DELETE FROM match_cache WHERE key LIKE ?', (key,))

				conn.commit()
				conn.close()

				deleteEventData = []
				for eventData in DreamMediaInfo._event_data_map:
					if str(entry[10]) == DreamMediaInfo._event_data_map[eventData][1].get("db_key"):
						deleteEventData.append(eventData)
				for deleteDataEntry in deleteEventData:
					del DreamMediaInfo._event_data_map[deleteDataEntry]

				self.changeData = True

				for imageType in ("backdrop", "poster", "logo"):
					if imageType == "backdrop":
						filename = entry[4]
					elif imageType == "poster":
						filename = entry[3]
					elif imageType == "logo":
						filename = entry[7]

					if filename:
						filename_base = os.path.splitext(filename)[0].lstrip('/')
						ext = os.path.splitext(filename)[1] or ".jpg"
						filename = "%s_%s%s" % (filename_base, imageType, ext)
						pic_name = os.path.join(DMI_IMAGE_PATH, filename)

						if os_path.exists(pic_name):
							os.remove(pic_name)

				self.loadPage()

			except:
				import traceback
				traceback.print_exc()


class dmiDataManagerTMDBelector(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiDataManagerTMDBelector" position="center,740" size="2560,700" title="DreamMediaInfo - TMDB (Bilder)">
			<ePixmap cornerDia="40" gradient="#13191c,#1b282f,vertical" position="100,30" size="2360,560" zPosition="-2"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,40" size="2560,700" zPosition="-3"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,340" size="2560,400" zPosition="-4"/>
			<widget font="Regular;48" position="130,50" render="Label" size="800,54" source="Title" transparent="1"/>
			<widget font="Regular;40" foregroundColor="#768b94" halign="right" name="info" position="950,65" size="1470,48" transparent="1"/>
			<widget enableWrapAround="1" margin="20,20" mode="horizontal" position="160,130" render="Listbox" scrollbarMode="showOnDemand" selectionZoom="1.1" size="2240,365" source="list_p" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryPixmapAlphaTest(pos=(10,10),size=(200,300),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":350,"itemWidth":220}
				</convert>
			</widget>
			<widget enableWrapAround="1" margin="30,20" mode="horizontal" position="150,130" render="Listbox" scrollbarMode="showOnDemand" selectionZoom="1.1" size="2275,365" source="list_b" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryPixmapAlphaTest(pos=(10,10),size=(533,300),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":350,"itemWidth":553}
				</convert>
			</widget>
			<widget enableWrapAround="1" margin="15,0" mode="horizontal" position="140,140" render="Listbox" scrollbarMode="showOnDemand" size="2280,340" source="list_l" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryPixmapAlphaTest(pos=(25,20),size=(700,300),png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":340,"itemWidth":750}
				</convert>
			</widget>
	 		<eLabel backgroundColor="#41535c" cornerDia="40,bottom" position="100,520" size="2360,70"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="130,530" size="130,50" text="OK" valign="center"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="2310,530" size="130,50" text="Bouq." valign="center"/>
			<eLabel backgroundColor="red" position="0,685" size="640,15"/>
			<eLabel backgroundColor="green" position="640,685" size="640,15"/>
			<eLabel backgroundColor="yellow" position="1280,685" size="640,15"/>
			<eLabel backgroundColor="blue" position="1920,685" size="640,15"/>
			<widget font="Regular;36" halign="center" name="key_red" position="0,625" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_green" position="640,625" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_yellow" position="1280,625" size="640,44" transparent="1"/>
			<widget font="Regular;36" halign="center" name="key_blue" position="1920,625" size="640,44" transparent="1"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,135" size="1200,850" title="DMI DataManager - TMDB (Bilder)">
			<layout name="Button_Small"/>
			<layout name="Button_Small_name"/>
			<widget name="info" position="20,95" size="1160,40" font="Regular;32"/>
			<widget enableWrapAround="1" margin="25,25" mode="grid" selectionZoom="1.14" position="10,135" size="1180,720" render="Listbox" scrollbarMode="showNever" source="list_p">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(10,11),size=(207,310),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":332,"itemWidth":226}
				</convert>
			</widget>
			<widget enableWrapAround="1" margin="25,25" mode="grid" selectionZoom="1.1" position="10,135" size="1180,720" render="Listbox" scrollbarMode="showNever" source="list_b">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(10,10),size=(356,200),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":220,"itemWidth":376}
				</convert>
			</widget>
			<widget enableWrapAround="1" mode="grid" position="30,160" size="1180,670" render="Listbox" scrollbarMode="showNever" source="list_l">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(15,10),size=(350,200),png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":220,"itemWidth":380}
				</convert>
			</widget>
		</screen>"""
	else:
		skin = """
		<screen position="center,120" size="820,550" title="DMI DataManager - TMDB (Bilder)">
			<layout name="Button_Small"/>
			<layout name="Button_Small_name"/>
			<widget name="info" position="10,60" size="800,25" font="Regular;20"/>
			<widget enableWrapAround="1" margin="15,12" mode="grid" selectionZoom="1.14" position="13,95" size="800,450" render="Listbox" scrollbarMode="showNever" source="list_p">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(10,5),size=(133,200),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":210,"itemWidth":153}
				</convert>
			</widget>
			<widget enableWrapAround="1" margin="20,12" mode="grid" selectionZoom="1.1" position="25,95" size="780,450" render="Listbox" scrollbarMode="showNever" source="list_b">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(5,5),size=(356,200),scale_flags=SCALE_STRETCH,png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":210,"itemWidth":366}
				</convert>
			</widget>
			<widget enableWrapAround="1" mode="grid" position="10,100" size="800,450" render="Listbox" scrollbarMode="showNever" source="list_l">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryPixmapAlphaTest(pos=(10,10),size=(380,190),png=1)],
				"fonts":[gFont("Regular",0)],"itemHeight":210,"itemWidth":400}
				</convert>
			</widget>
		</screen>"""

	LOAD_BATCH = 12
	LOAD_MARGIN = 6

	if sz_w >= 2560:
		PIC_SIZES = {"posters": (230, 345), "backdrops": (613, 345), "logos": (805, 345)}
	elif sz_w >= 1920:
		PIC_SIZES = {"posters": (240, 360), "backdrops": (410, 230), "logos": (400, 230)}
	else:
		PIC_SIZES = {"posters": (153, 230), "backdrops": (410, 230), "logos": (440, 220)}

	def __init__(self, session, pic_type, data):
		Screen.__init__(self, session)
		self.session = session
		self.pic_type = pic_type
		self.row_type = data[2]
		self.row_id = data[0]
		self.tmdb_id = data[6]
		self.data = data

		self["actions"] = ActionMap(["OkCancelActions", "SetupActions", "ColorActions"],
		{
			"cancel":			self.keyCancel,
			"red":				self.keyCancel,
			"green":			self.keyGreen,
			"yellow":			self.keyYellow,
			"blue":				self.keyBlue,
			"ok":				self.keyOk,
			"previousSection":	self.pageUp,
			"nextSection":		self.pageDown,
		})

		self['key_red'] = Label(_("Exit"))
		self['key_green'] = Label("Backdrops")
		self['key_yellow'] = Label("Posters")
		self['key_blue'] = Label("Logos")
		self['info'] = Label("")

		self.itemlist = []

		self["list_p"] = List(self.itemlist)
		self["list_l"] = List(self.itemlist)
		self["list_b"] = List(self.itemlist)

		if self.pic_type == "posters":
			self.list_type = "list_p"
		elif self.pic_type == "backdrops":
			self.list_type = "list_b"
		elif self.pic_type == "logos":
			self.list_type = "list_l"

		self.changingDB = False
		self.listindex = 0
		self.picload = ePicLoad()
		self.picindex = 0
		self._picloads = {}

		self.image_json = None
		self.piclist = []
		self.loaded = 0
		self.loadBusy = False
		self.gen = 0
		for name in ("list_p", "list_l", "list_b"):
			self[name].onSelectionChanged.append(self.checkLoadMore)

		self.onLayoutFinish.append(self.loadPage)

	def keyGreen(self):
		self.list_type = "list_b"
		self.pic_type = "backdrops"
		self.loadPage()

	def keyYellow(self):
		self.list_type = "list_p"
		self.pic_type = "posters"
		self.loadPage()

	def keyBlue(self):
		self.list_type = "list_l"
		self.pic_type = "logos"
		self.loadPage()

	def loadPage(self):
		self["list_p"].hide()
		self["list_l"].hide()
		self["list_b"].hide()
		self.gen += 1
		self.loadBusy = False
		self.itemlist = []
		self.piclist = []
		self.loaded = 0
		self["list_p"].setList([])
		self["list_l"].setList([])
		self["list_b"].setList([])

		if self.image_json is not None:
			self.downloadData(None)
			return

		if self.row_type == "tv":
			url = "https://api.themoviedb.org/3/tv/" + self.tmdb_id + "/images?api_key=" + HARDCODED_API_KEY + "&language=en-US&include_image_language=de,en,null"
		else:
			url = "https://api.themoviedb.org/3/movie/" + self.tmdb_id + "/images?api_key=" + HARDCODED_API_KEY + "&language=en-US&include_image_language=de,en,null"
		agent = getRandomUserAgent()
		sniFactory = WebClientContextFactory(url) if "https" in url else None
		getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadData).addErrback(self.downloadErrorInfo, url)

	def downloadData(self, data):
		if data is not None:
			self.image_json = json.loads(data)
		data_json = self.image_json
		if not data_json:
			return

		count_b = len(data_json.get("backdrops",{}))
		count_p = len(data_json.get("posters",{}))
		count_l = len(data_json.get("logos",{}))
		self['key_green'].setText("Backdrops (%s)" % count_b)
		self['key_yellow'].setText("Posters (%s)" % count_p)
		self['key_blue'].setText("Logos (%s)" % count_l)
		self.gen += 1
		self.loadBusy = False
		self.itemlist = []
		self.loaded = 0
		self.listindex = 0

		paths = []
		for pic in data_json.get(self.pic_type, []):
			paths.append(str(pic['file_path']))

		current = None
		if self.pic_type == "posters":
			current = self.data[3]
		elif self.pic_type == "backdrops":
			current = self.data[4]
		elif self.pic_type == "logos":
			current = self.data[7]
		if current and current in paths:
			paths.remove(current)
			paths.insert(0, current)
		self.piclist = paths

		if self.piclist:
			self.loadBatch()
		else:
			self.showList(0)

	def loadBatch(self):
		if self.loadBusy or self.loaded >= len(self.piclist):
			return
		self.loadBusy = True
		try:
			first = (self.loaded == 0)
			end = min(self.loaded + self.LOAD_BATCH, len(self.piclist))
			for pos in range(self.loaded, end):
				file_path = self.piclist[pos]
				filename, file_extension = os.path.splitext(file_path)
				url = "http://image.tmdb.org/t/p/w500" + file_path
				save_name = "/tmp/dmi_" + filename[1:] + file_extension
				if not fileExists(save_name):
					ptr = None
					agent = getRandomUserAgent()
					sniFactory = WebClientContextFactory(url) if "https" in url else None
					downloadPage(url, save_name, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadImageFinished, save_name, url, pos, self.gen).addErrback(self.downloadImageError, save_name, url)
				else:
					ptr = self.decodeImage(save_name)
				self.itemlist.append((save_name, ptr, url))
			self.loaded = end

			index = 0
			if not first:
				index = self[self.list_type].getIndex()
				if index is None:
					index = 0
			self.showList(index)
		finally:
			self.loadBusy = False

	def showList(self, index):
		self[self.list_type].setList(self.itemlist)
		self[self.list_type].setIndex(index)
		self["info"].setText(self.data[1] + " - Anzahl Bilder: %d/%d (%s)" % (self.loaded, len(self.piclist), self.pic_type.capitalize()))
		if self.itemlist:
			self[self.list_type].show()

	def checkLoadMore(self, *args):
		if self.loadBusy or not self.itemlist or self.loaded >= len(self.piclist):
			return
		current = self[self.list_type].getIndex()
		if current is None:
			return
		if current >= self.loaded - self.LOAD_MARGIN:
			self.loadBatch()

	def decodeImage(self, save_name):
		ptr = None
		size = self.PIC_SIZES.get(self.pic_type, (400, 300))
		scale = AVSwitch().getFramebufferScale()
		self.picload.setPara((size[0], size[1], scale[0], scale[1], False, 1, "#FF000000"))
		if fileExists(save_name):
			res = self.picload.startDecode(save_name, False)
			if not res:
				ptr = self.picload.getData()
		self.removeTmpFile(save_name)
		return ptr

	def removeTmpFile(self, save_name):
		try:
			if os_path.exists(save_name):
				os.remove(save_name)
		except:
			pass

	def downloadImageFinished(self, data, save_name, url, index, gen):
		if gen != self.gen or index >= len(self.itemlist):
			self.removeTmpFile(save_name)
			return
		ptr = self.decodeImage(save_name)
		self.itemlist[index] = (save_name, ptr, url)
		self[self.list_type].updateList(self.itemlist)

	def downloadImageError(self, error, save_name, url):
		self.removeTmpFile(save_name)

	def downloadErrorInfo(self, error, url):
		pass

	def keyOk(self):
		exist = self[self.list_type].getCurrent()
		if exist == None:
			return
		url = "/" + self[self.list_type].getCurrent()[2].split("/")[-1]

		conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
		conn.text_factory = str
		cur = conn.cursor()

		if self.pic_type == "posters":
			cur.execute('UPDATE media_cache SET poster_path = ? WHERE id = ?', (url, self.row_id))
		elif self.pic_type == "backdrops":
			cur.execute('UPDATE media_cache SET backdrop_path = ? WHERE id = ?', (url, self.row_id))
		elif self.pic_type == "logos":
			cur.execute('UPDATE media_cache SET logo_path = ? WHERE id = ?', (url, self.row_id))
		self.changingDB = True
		conn.commit()
		conn.close()

		try:
			for eventData in DreamMediaInfo._event_data_map:
				if self.pic_type == "backdrops":
					if self.data[4] == DreamMediaInfo._event_data_map[eventData][1].get("B"):
						DreamMediaInfo._event_data_map[eventData][1]["B"] = url
				elif self.pic_type == "posters":
					if self.data[3] == DreamMediaInfo._event_data_map[eventData][1].get("P"):
						DreamMediaInfo._event_data_map[eventData][1]["P"] = url
				elif self.pic_type == "logos":
					if self.data[7] == DreamMediaInfo._event_data_map[eventData][1].get("L"):
						DreamMediaInfo._event_data_map[eventData][1]["L"] = url
		except:
			import traceback
			traceback.print_exc()

		self.session.open(MessageBox,_("The selected image was set as default image."),MessageBox.TYPE_INFO, timeout=5)

		self.deleteOldImages()

	def deleteOldImages(self):
		if self.pic_type == "backdrops":
			filename = self.data[4]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "backdrop", ext)
		elif self.pic_type == "posters":
			filename = self.data[3]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "poster", ext)
		elif self.pic_type == "logos":
			filename = self.data[7]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "logo", ext)

		if filename:
			pic_name = os.path.join(DMI_IMAGE_PATH, filename)

			if os_path.exists(pic_name):
				os.remove(pic_name)

	def keyCancel(self):
		self.gen += 1
		self.itemlist = []
		self.piclist = []
		filelist = glob.glob("/tmp/dmi_*")
		for file in filelist:
			os.remove(file)
		self.close(self.changingDB)

	def pageDown(self):
		self[self.list_type].moveSelection("pageDown")
		self.checkLoadMore()

	def pageUp(self):
		self[self.list_type].moveSelection("pageUp")
		self.checkLoadMore()


class dmiDataManagerTMDBinfo(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiDataManagerTMDBinfo" position="center,center" size="2560,1440" title="Information">
			<ePixmap gradient="transparent,#13191c,vertical" position="0,740" size="2560,700" zPosition="-3"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,1040" size="2560,400" zPosition="-4"/>
			<ePixmap cornerDia="40,left" gradient="#13191c,#1b282f,vertical" position="100,770" size="2360,590" zPosition="-1"/>
			<widget name="backdrop" position="0,0" scale="fill" size="2560,1440" zPosition="-3"/>
			<widget backgroundColor="#28343b" cornerDia="60,top" font="Regular;40" foregroundColor="white" halign="center" name="rating" position="1860,700" size="600,70" valign="center"/>
			<widget cornerDia="30" name="poster" position="115,785" scale="fill" size="347,520"/>
			<widget font="Regular;48" name="title" noWrap="1" position="510,790" size="1280,54" transparent="1"/>
			<widget font="Regular;38" foregroundColor="#768b94" halign="right" name="type" position="1830,795" size="600,40" transparent="1"/>
			<widget font="Regular;36" name="text" position="510,875" size="1920,400" transparent="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" position="120,1335" size="180,45" text="Tmdb-id" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="tmdb_id" position="300,1335" size="140,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" halign="right" position="460,1335" size="130,45" text="Year" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="year" position="620,1335" size="140,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" halign="right" position="780,1335" size="150,45" text="Length" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="length" position="960,1335" size="160,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" halign="right" position="1210,1335" size="180,45" text="Genre" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="genre" position="1430,1335" size="700,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" cornerDia="40,bottom" position="100,1320" size="2360,70"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="2310,1330" size="130,50" text="EXIT" valign="center"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,110" size="1800,930" title="DMI DataManager - TMDB Info">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel backgroundColor="grey" position="1285,80" size="1,840"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,90" size="280,40" text="Title"/>
			<widget name="title" font="Regular;32" position="300,90" size="1000,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,140" size="280,40" text="Type"/>
			<widget name="type" font="Regular;32" position="300,140" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,190" size="280,40" text="Tmdb-id"/>
			<widget name="tmdb_id" font="Regular;32" position="300,190" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,240" size="280,40" text="Year"/>
			<widget name="year" font="Regular;32" position="300,240" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,290" size="280,40" text="Length"/>
			<widget name="length" font="Regular;32" position="300,290" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,340" size="280,40" text="Rating"/>
			<widget name="rating" font="Regular;32" position="300,340" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,390" size="280,40" text="Genre"/>
			<widget name="genre" font="Regular;32" position="300,390" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,450" size="280,40" text="Description"/>
			<widget name="text" font="Regular;30" position="10,500" size="1260,420"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,90" size="280,40" text="Backdrop:"/>
			<widget name="backdrop" position="1300,140" size="480,270"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1300,440" size="280,40" text="Poster:"/>
			<widget name="poster" position="1300,490" size="280,420"/>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" size="1200,610" title="DMI DataManager - TMDB Info">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel position="860,50" size="1,555" backgroundColor="grey"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,60" size="150,30" text="Title"/>
			<widget name="title" font="Regular;24" position="180,60" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,100" size="150,30" text="Type"/>
			<widget name="type" font="Regular;24" position="180,100" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,140" size="150,30" text="Tmdb-id"/>
			<widget name="tmdb_id" font="Regular;24" position="180,140" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,180" size="150,30" text="Year"/>
			<widget name="year" font="Regular;24" position="180,180" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,220" size="150,30" text="Length"/>
			<widget name="length" font="Regular;24" position="180,220" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,260" size="150,30" text="Rating"/>
			<widget name="rating" font="Regular;24" position="180,260" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,300" size="150,30" text="Genre"/>
			<widget name="genre" font="Regular;24" position="180,300" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,340" size="350,30" text="Description"/>
			<widget name="text" font="Regular;22" position="10,375" size="840,225"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,60" size="200,30" text="Backdrop:"/>
			<widget name="backdrop" position="870,100" size="320,180"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="870,300" size="200,30" text="Poster:"/>
			<widget name="poster" position="870,340" size="173,260"/>
		</screen>"""

	def __init__(self, session, type, tmdb_id):
		Screen.__init__(self, session)
		self.session = session
		self.tmdb_id = tmdb_id
		self.type = type

		self["actions"] = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "NumberActions", "MenuActions", "EPGSelectActions"], {
			"cancel":	self.keyCancel,
			"red":		self.keyCancel,
			"up":		self.keyUp,
			"down":		self.keyDown,
		}, -1)

		self['key_red'] = Label(_("Exit"))
		self['key_green'] = Label("")
		self['key_yellow'] = Label("")
		self['key_blue'] = Label("")
		self['backdrop'] = Pixmap()
		self['poster'] = Pixmap()
		self['logo'] = Pixmap()

		self['title'] = Label()
		self['type'] = Label(type.capitalize())
		self['tmdb_id'] = Label(tmdb_id)
		self['year'] = Label()
		self['length'] = Label()
		self['rating'] = Label()
		self['genre'] = Label()
		self['text'] = ScrollLabel()
		self.onLayoutFinish.append(self.loadPage)

	def keyDown(self):
		self['text'].pageDown()

	def keyUp(self):
		self['text'].pageUp()

	def loadPage(self):
		url = "https://api.themoviedb.org/3/%s/%s?api_key=%s&language=de&append_to_response=credits" % (self.type, self.tmdb_id, HARDCODED_API_KEY)
		agent = getRandomUserAgent()
		sniFactory = WebClientContextFactory(url) if "https" in url else None
		getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadData).addErrback(self.downloadErrorInfo, url)

	def downloadData(self, data):
		data_json = json.loads(data)
		poster = ""
		backdrop = ""
		title = ""
		org_title = ""
		overview = ""
		runtime = ""
		rating = "0"
		year = ""
		genre = ""
		country = ""
		rating_count = "0"
		number_of_episodes = ""
		number_of_seasons = ""
		if self.type == "movie" and 'release_date' in data_json and data_json['release_date']:
			year = str(data_json['release_date'].split("-")[0])
		elif self.type == "tv" and 'first_air_date' in data_json and data_json['first_air_date']:
			year = str(data_json['first_air_date'].split("-")[0])
		if 'name' in data_json:
			title = str(data_json['name'])
		elif 'title' in data_json:
			title = str(data_json['title'])
		if 'original_title' in data_json:
			org_title = str(data_json['original_title'].encode('utf-8'))
		if 'overview' in data_json:
			overview = str(data_json['overview'])
		if 'production_countries' in data_json:
			countries = data_json['production_countries']
			for country_value in countries:
				if country:
					country += " / "
				country += country_value.get("name")
			if country:
				overview += "\n" + str(country) + " " + year
				if org_title and org_title != title:
					overview += " (Originaltitel: %s)" % org_title
		if 'runtime' in data_json and data_json['runtime']:
			runtime = str(data_json['runtime']) + " min"
		elif 'episode_run_time' in data_json and data_json['episode_run_time']:
			runtime = str(data_json['episode_run_time'][0]) + " min"
		if 'vote_average' in data_json:
			rating = round(float(str(data_json['vote_average'])), 1)
		if 'vote_count' in data_json:
			rating_count = str(data_json['vote_count'])
			rating_count = '{0:n}'.format(int(rating_count))
		if 'genres' in data_json and data_json['genres']:
			genres = data_json['genres']
			for genre_value in genres:
				if genre:
					genre += ", "
				genre += genre_value.get("name")
		if 'number_of_episodes' in data_json:
			number_of_episodes = str(data_json['number_of_episodes'])
		if 'number_of_seasons' in data_json:
			number_of_seasons = str(data_json['number_of_seasons'])

		if 'backdrop_path' in data_json and data_json['backdrop_path']:
			backdrop = "https://image.tmdb.org/t/p/w1280" + str(data_json['backdrop_path'])
		else:
			backdrop = ''
		if 'poster_path' in data_json and data_json['poster_path']:
			poster = "https://image.tmdb.org/t/p/w500" + str(data_json['poster_path'])
		else:
			poster = ''

		actors_text = ""
		if 'credits' in data_json and 'cast' in data_json['credits']:
			for actor in data_json['credits']['cast']:
				if actors_text: actors_text += ", "
				actors_text += str(actor['name']) + " (" + str(actor['character']) + ")"
		if actors_text:
			overview += "\n\nDarsteller:\n" + actors_text

		seasons_text = ""
		if 'seasons' in data_json:
			for season in data_json['seasons']:
				seasons_text += str(season['name']) + ", " + str(season['air_date']) + ", Anz. Episoden: " + str(season['episode_count']) + "\n"
		if seasons_text:
			overview += "\n\nStaffelübersicht:\n" + seasons_text

		self['title'].setText(title)
		self['year'].setText(year)
		self['length'].setText(runtime)
		self['rating'].setText("%s (abgestimmt: %s)" % (rating, rating_count))
		self['genre'].setText(str(genre))
		self['text'].setText(overview)

		if self.type == "tv" and number_of_episodes:
			self['type'].setText(self.type.capitalize() + " (Staffeln: %s, Episoden: %s)" % (number_of_seasons, number_of_episodes))

		urls = [(poster, "poster"), (backdrop, "backdrop")]
		for each in urls:
			(url, type) = each
			if url is not None:
				if url != "":
					filename, file_extension = os.path.splitext(url)
					save_name = "/tmp/dmi_" + type + file_extension
					agent = getRandomUserAgent()
					sniFactory = WebClientContextFactory(url) if "https" in url else None
					downloadPage(url, save_name, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadCallback, type, save_name).addErrback(self.downloadErrorInfo, url)

	def downloadCallback(self, retValue, type, save_name):
		pic = LoadPixmap(path=save_name)
		self[type].setPixmap(pic)
		del pic
		self[type].show()

	def downloadErrorInfo(self, error, url):
		pass

	def keyCancel(self):
		self.close()


class dmiDataManagerTMDBepisodeInfo(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiDataManagerTMDBepisodeInfo" position="center,740" size="2560,700" title="Information">
			<ePixmap cornerDia="40" gradient="#13191c,#1b282f,vertical" position="100,30" size="2360,560" zPosition="-2"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,40" size="2560,700" zPosition="-3"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,340" size="2560,400" zPosition="-4"/>
			<widget font="Regular;48" position="130,40" size="1700,54" name="title" transparent="1"/>
			<widget font="Regular;40" foregroundColor="#768b94" halign="right" name="rating" position="950,45" size="1470,48" transparent="1"/>
			<eLabel cornerDia="40" backgroundColor="#13191c" position="115,115" size="775,440" zPosition="-1"/>
			<widget cornerDia="30" name="backdrop" position="120,120" size="765,430"/>
			<widget font="Regular;45" foregroundColor="#768b94" name="episode" position="920,105" size="1510,55" transparent="1"/>
			<widget font="Regular;38" name="text" position="920,170" size="1510,380" transparent="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" position="120,585" size="180,45" text="Tmdb-id" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="tmdb_id" position="300,585" size="140,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" halign="right" position="460,585" size="130,45" text="Year" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="year" position="620,585" size="140,45" zPosition="1"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" halign="right" position="780,585" size="150,45" text="Length" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="length" position="960,585" size="160,45" zPosition="1"/>
	 		<eLabel backgroundColor="#41535c" cornerDia="40,bottom" position="100,570" size="2360,70"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="2310,580" size="130,50" text="EXIT" valign="center"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,110" name="dmiDataManagerTMDBepisodeInfo" size="1800,930" title="DMI DataManager - TMDB Info">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<widget name="backdrop" position="10,90" size="680,380"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,90" size="280,40" text="Title"/>
			<widget name="title" font="Regular;32" position="1000,90" size="700,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,140" size="280,40" text="Episode"/>
			<widget name="episode" font="Regular;32" position="1000,140" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,190" size="280,40" text="Tmdb-id"/>
			<widget name="tmdb_id" font="Regular;32" position="1000,190" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,240" size="280,40" text="Year"/>
			<widget name="year" font="Regular;32" position="1000,240" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,290" size="280,40" text="Length"/>
			<widget name="length" font="Regular;32" position="1000,290" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="710,340" size="280,40" text="Rating"/>
			<widget name="rating" font="Regular;32" position="1000,340" size="500,40"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="10,480" size="280,40" text="Description"/>
			<widget name="text" font="Regular;30" position="10,530" size="1790,400"/>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" name="dmiDataManagerTMDBepisodeInfo" size="1200,610" title="DMI DataManager - TMDB Info">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<widget name="backdrop" position="10,60" size="500,280"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="530,60" size="150,30" text="Episode"/>
			<widget name="episode" font="Regular;24" position="690,60" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="530,100" size="150,30" text="Tmdb-id"/>
			<widget name="tmdb_id" font="Regular;24" position="690,100" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="530,140" size="150,30" text="Year"/>
			<widget name="year" font="Regular;24" position="690,140" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="530,180" size="150,30" text="Length"/>
			<widget name="length" font="Regular;24" position="690,180" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="530,220" size="150,30" text="Rating"/>
			<widget name="rating" font="Regular;24" position="690,220" size="500,30"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="10,360" size="350,30" text="Description"/>
			<widget name="text" font="Regular;22" position="10,395" size="1180,200"/>
		</screen>"""

	def __init__(self, session, tv_id, season_number, episode_number, series_name, episode_numbers, backdrop=None):
		Screen.__init__(self, session)
		self.session = session
		self.tv_id = tv_id
		self.season_number = season_number
		self.episode_number = episode_number
		self.series_name = series_name
		self.episode_numbers = episode_numbers
		self.backdrop = backdrop

		self["actions"] = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "NumberActions", "MenuActions", "EPGSelectActions"], {
			"cancel":	self.keyCancel,
			"red":		self.keyCancel,
			"up":		self.keyUp,
			"down":		self.keyDown,
			"left":		self.keyLeft,
			"right":	self.keyRight,
		}, -1)

		self['key_red'] = Label(_("Exit"))
		self['key_green'] = Label("")
		self['key_yellow'] = Label("")
		self['key_blue'] = Label("")
		self['backdrop'] = Pixmap()
		self['logo'] = Pixmap()

		self['title'] = Label(series_name)
		self['episode'] = Label()
		self['tmdb_id'] = Label(tv_id)
		self['year'] = Label()
		self['length'] = Label()
		self['rating'] = Label()
		self['text'] = ScrollLabel()
		self.onLayoutFinish.append(self.loadPage)

	def keyLeft(self):
		if self.episode_number > 1:
			self.episode_number -= 1
			self.loadPage()
		else:
			return False

	def keyRight(self):
		if self.episode_number < self.episode_numbers:
			self.episode_number += 1
			self.loadPage()
		else:
			return False

	def keyDown(self):
		self['text'].pageDown()

	def keyUp(self):
		self['text'].pageUp()

	def loadPage(self):
		self["backdrop"].setPixmap(gPixmapPtr())
		lang = config.plugins.dreammediainfo.api_langs.value.split(",")[0]
		url = "https://api.themoviedb.org/3/tv/%s/season/%s/episode/%s?api_key=%s&language=%s&append_to_response=credits" % (self.tv_id, self.season_number, self.episode_number, HARDCODED_API_KEY, lang)

		agent = getRandomUserAgent()
		sniFactory = WebClientContextFactory(url) if "https" in url else None
		getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadData).addErrback(self.downloadErrorInfo, url)

	def downloadData(self, data):
		data_json = json.loads(data)
		poster = ""
		backdrop = ""
		title = ""
		org_title = ""
		overview = ""
		runtime = ""
		rating = "0"
		year = ""
		country = ""
		rating_count = "0"
		number_of_episodes = ""
		number_of_seasons = ""
		if 'air_date' in data_json and data_json['air_date']:
			year = str(data_json['air_date'].split("-")[0])
		if 'name' in data_json:
			title = str(data_json['name'])
		elif 'title' in data_json:
			title = str(data_json['title'])
		if 'original_title' in data_json:
			org_title = str(data_json['original_title'].encode('utf-8'))
		if 'overview' in data_json:
			overview = str(data_json['overview'])

		if 'runtime' in data_json and data_json['runtime']:
			runtime = str(data_json['runtime']) + " min"
		elif 'episode_run_time' in data_json and data_json['episode_run_time']:
			runtime = str(data_json['episode_run_time'][0]) + " min"
		if 'vote_average' in data_json:
			rating = round(float(str(data_json['vote_average'])), 1)
		if 'vote_count' in data_json:
			rating_count = str(data_json['vote_count'])
			rating_count = '{0:n}'.format(int(rating_count))

		if 'still_path' in data_json and data_json['still_path']:
			backdrop = "https://image.tmdb.org/t/p/w780" + str(data_json['still_path'])
		else:
			if self.backdrop:
				backdrop = self.backdrop
			else:
				backdrop = ''

		actors_text = ""
		if 'credits' in data_json and 'cast' in data_json['credits']:
			for actor in data_json['credits']['cast']:
				if actors_text: actors_text += ", "
				actors_text += str(actor['name']) + " (" + str(actor['character']) + ")"
		if actors_text:
			overview += _("\n\nactors:\n") + actors_text

		self['year'].setText(year)
		self['length'].setText(runtime)
		self['rating'].setText(_("%s (voted: %s)") % (rating, rating_count))
		self['text'].setText(overview)

		se = "S%02dE%02d" % (int(self.season_number), int(self.episode_number))
		self['episode'].setText("%s %s" % (se, title))

		if backdrop:
			url = backdrop
			filename, file_extension = os.path.splitext(url)
			save_name = "/tmp/dmi_backdrop" + file_extension
			agent = getRandomUserAgent()
			sniFactory = WebClientContextFactory(url) if "https" in url else None
			downloadPage(url, save_name, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadCallback, save_name).addErrback(self.downloadErrorInfo, url)

	def downloadCallback(self, retValue, save_name):
		pic = LoadPixmap(path=save_name)
		self["backdrop"].setPixmap(pic)
		del pic
		self["backdrop"].show()

	def downloadErrorInfo(self, error, url):
		pass

	def keyCancel(self):
		self.close()


class dmiDataManagerTMDBdataEdit(Screen, ConfigListScreen):
	def __init__(self, session, media_id=None):
		Screen.__init__(self, session)
		self.session = session
		self.media_id = media_id
		self.skinName = ["dmiDataManagerTMDBdataEdit", "Setup",]

		self["actions"] = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "NumberActions", "MenuActions", "EPGSelectActions"], {
			"cancel":	self.keyCancel,
			"red":		self.keyCancel,
			"green":	self.keySave,
		}, -1)

		self['key_red'] = Label(_("Exit"))
		self['key_green'] = Label(_("Save"))
		self['key_yellow'] = Label("")
		self['key_blue'] = Label("")

		self.list = []

		conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
		conn.text_factory = str
		cur = conn.cursor()
		cur.execute('SELECT * from media_cache WHERE id = ?', (self.media_id,))
		data = cur.fetchone()
		conn.close()

		if data:
			data_title = str(data[2])
			data_key = str(data[1])
			data_type = str(data[3])
		else:
			data_title = "no db data title found"
			data_key = "no db data key found"
			data_type = "tv"

		self.config_data_title = NoSave( ConfigText(default=data_title, fixed_size = False) )
		self.config_data_key = NoSave( ConfigText(default=data_key, fixed_size = False) )
		dataTypeChoices = []
		dataTypeChoices.append(("tv",_("Tv")))
		dataTypeChoices.append(("movie",_("Movie")))
		if data_type not in ("tv", "movie"):
			data_type = "tv"
		self.config_data_type = NoSave( ConfigSelection(choices=dataTypeChoices, default=data_type) )

		self.createConfigList()
		ConfigListScreen.__init__(self, self.list, on_change = self.changed)

		self.setTitle(_("DMI - edit db data - %s") % data_title)

	def createConfigList(self):
		self.list = []
		self.list.append(getConfigListEntry(_("db data title"), self.config_data_title))
		self.list.append(getConfigListEntry(_("db data key"), self.config_data_key))
		self.list.append(getConfigListEntry(_("db data type"), self.config_data_type))

	def changed(self):
		pass

	def reloadConfig(self):
		self.list = []
		self.createConfigList()
		self["config"].setList(self.list)

	def keySave(self):
		if self["config"].isChanged():

			conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
			conn.text_factory = str
			cur = conn.cursor()

			sql_update = ''
			if self.config_data_title.isChanged():
				sql_update += 'title = "%s"' % self.config_data_title.value
			if self.config_data_key.isChanged():
				if sql_update: sql_update += ', '
				sql_update += 'key = "%s"' % self.config_data_key.value
			if self.config_data_type.isChanged():
				if sql_update: sql_update += ', '
				sql_update += 'type = "%s"' % self.config_data_type.value
			sql = 'UPDATE media_cache SET %s WHERE id = ?' % sql_update
			cur.execute(sql, (self.media_id,))
			conn.commit()
			conn.close()

			self.close(True)
		else:
			self.close()
