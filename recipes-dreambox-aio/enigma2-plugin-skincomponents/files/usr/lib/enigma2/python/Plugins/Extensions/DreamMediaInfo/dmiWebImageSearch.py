# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

from __future__ import print_function
from Components.ActionMap import ActionMap
from Components.Label import Label
from Components.config import config
from Components.Sources.List import List
from Components.Pixmap import Pixmap
from Components.AVSwitch import AVSwitch
from Tools.Directories import fileExists
from Tools.BoundFunction import boundFunction
from Tools.LoadPixmap import LoadPixmap
from Screens.VirtualKeyBoard import VirtualKeyBoard as NTIVirtualKeyBoard
from enigma import ePixmap, eTimer, ePicLoad, gPixmapPtr, getDesktop, eSize, ePoint
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
import sys, os, shutil, urllib, sqlite3
from re import sub as re_sub
from os import path as os_path
class _ImghdrCompat:
    @staticmethod
    def what(f, h=None):
        try:
            from PIL import Image
            with Image.open(f) as im:
                return (im.format or "").lower() or None
        except Exception:
            return None
imghdr = _ImghdrCompat()
from Components.Renderer.DreamMediaInfoImage import DMI_IMAGE_PATH
from Components.Converter.DreamMediaInfo import DreamMediaInfo
from html.parser import HTMLParser
import random, string, json
import re as _re

from twisted.internet.ssl import ClientContextFactory
from twisted.web.client import getPage, downloadPage
from twisted.internet._sslverify import ClientTLSOptions

try:
	from urllib.parse import urllib.parse as urlparse
except ImportError:
	from urlparse import urllib.parse as urlparse

try:
	from PIL import Image
	PLIinstalled = True
except:
	PLIinstalled = False

from .plugin import sz_w, _
from .dmi_api import _db_get, _db_set, _db_get_select

def generate_random_string(length):
	characters = string.ascii_letters + string.digits
	random_string = "".join(random.choice(characters) for i in range(length))
	return random_string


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


class DreamMediaInfoWebsearch(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="DreamMediaInfoWebsearch" position="center,740" size="2560,700">
			<ePixmap cornerDia="40" gradient="#13191c,#1b282f,vertical" position="100,30" size="2360,560" zPosition="-2"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,40" size="2560,700" zPosition="-3"/>
			<ePixmap gradient="transparent,#13191c,vertical" position="0,340" size="2560,400" zPosition="-4"/>
	 		<widget font="Regular;38" foregroundColor="#768b94" halign="right" name="fileinfo" noWrap="1" position="900,45" size="1520,45" transparent="1"/>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="115,50" size="810,460" zPosition="-1"/>
			<widget cornerDia="30" name="backdrop" position="120,55" size="800,450"/>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="115,790" size="310,460" zPosition="-1"/>
			<widget enableWrapAround="1" position="950,105" render="Listbox" scrollbarMode="showOnDemand" size="1480,399" source="list" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryText(pos=(20,0),size=(1440,57),flags=RT_VALIGN_CENTER,text=0),],
				"fonts":[gFont("Regular",36)],"itemHeight":57}
				</convert>
			</widget>
			<eLabel backgroundColor="#41535c" cornerDia="40,bottom" position="100,520" size="2360,70"/>
			<eLabel backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" position="120,534" size="180,45" text="Suchtext:" zPosition="1"/>
			<widget backgroundColor="#41535c" font="Regular;36" foregroundColor="#ffffff" name="searchtext" position="300,534" size="1900,45" zPosition="1"/>
			<eLabel backgroundColor="background" cornerDia="50" font="Regular;32" halign="center" position="2310,530" size="130,50" text="menu" valign="center"/>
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
		<screen position="center,center" size="1800,930">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel backgroundColor="grey" position="1085,80" size="1,785"/>
			<widget enableWrapAround="1" position="10,90" size="1060,765" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryText(pos=(10,0),size=(1040,45),flags=RT_VALIGN_CENTER,text=0)],
				"fonts":[gFont("Regular",28)],"itemHeight":45}
				</convert>
			</widget>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1100,90" size="300,40" text="Bild:"/>
			<widget name="backdrop" position="1100,140" size="672,378"/>
			<widget name="fileinfo" font="Regular;32" position="1100,540" size="6720,40"/>
			<eLabel backgroundColor="grey" position="10,865" size="1780,1"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="15,880" size="160,40" text="Suchtext:"/>
			<widget name="searchtext" font="Regular;32" position="180,880" size="1100,40"/>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" size="1200,610">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel position="810,50" size="1,520" backgroundColor="grey"/>
			<widget enableWrapAround="1" position="10,60" size="790,504" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryText(pos=(10,0),size=(870,28),flags=RT_VALIGN_CENTER,text=0)],
				"fonts":[gFont("Regular",18)],"itemHeight":28}
				</convert>
			</widget>
			<eLabel font="Regular;24" foregroundColor="yellow" position="820,60" size="200,30" text="Bild:"/>
			<widget name="backdrop" position="820,100" size="370,210"/>
			<widget name="fileinfo" font="Regular;22" position="820,320" size="370,30"/>
			<eLabel backgroundColor="grey" position="10,570" size="1180,1"/>
			<eLabel font="Regular;22" foregroundColor="yellow" position="10,578" size="105,28" text="Suchtext:"/>
			<widget name="searchtext" font="Regular;22" position="120,578" size="720,28"/>
		</screen>"""

	def __init__(self, session, title_search, event=None, ctype="", cyear="", serviceName=None, dbEntry=None):
		Screen.__init__(self, session)
		self.session = session
		clean_title_search = title_search
		self.title_search = clean_title_search
		self.org_title_search = clean_title_search
		self.searchEngine = "bing"
		self.dbEntry = dbEntry
		self.useSearchTextOptimize = True

		self.event = event
		if ctype:
			self.content_type = str(ctype)
		self.content_year = None
		if cyear:
			self.content_year = str(cyear)

		self.serviceName = serviceName
		self.imageSize = "large"
		self.srcFileToSaveAsFallback = None

		self["actions"] = ActionMap(["DMI_Search_Actions", "OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "MenuActions", "EPGSelectActions"], {
			"cancel": self.keyCancel,
			"red": self.keyInfo,
			"green": self.keyGreen,
			"yellow": self.keyYellow,
			"blue_short": self.keyBlue,
			"blue_long": self.keyBlueLong,
			"ok": self.keyGreen,
			"menu": self.keyMenu,
			"info": self.keyInfo,
		}, -1)

		self['key_red'] = Label("")
		self['key_green'] = Label("")
		self['key_yellow'] = Label("%s Image" % self.imageSize)
		self['key_blue'] = Label("Suche anpassen")
		self['searchtext'] = Label(self.getWidgetSearchText())
		self['fileinfo'] = Label("")

		self['backdrop'] = Pixmap()

		self.itemlist = []
		self["list"] = List(self.itemlist)
		self["list"].onSelectionChanged.append(self.onSelectionChanged)
		self.listindex = 0
		self.savingFallback = False
		self.msgTxt = ""
		self.bingSearchStart = 0
		self.webSearchImageAspect = ""
		self.picload = ePicLoad()
		self.onLayoutFinish.append(self.reloadPage)
		self.onLayoutFinish.append(self.LayoutFinished)
		self.setTitle("DMI DataManager - %s Bilder-Suche" % self.searchEngine.upper())

	def reloadPage(self):
		self.loadPage()

	def LayoutFinished(self):
		self.wSize = self['backdrop'].instance.size()
		self.scale = AVSwitch().getFramebufferScale()

	def getWidgetSearchText(self):
		search_text = self.title_search
		if self.content_year:
			search_text += " (%s - %s)" % (self.content_type.capitalize(), self.content_year)
		else:
			search_text += " (%s)" % self.content_type.capitalize()
		return search_text

	def onSelectionChanged(self):
		if self.srcFileToSaveAsFallback and os_path.exists(self.srcFileToSaveAsFallback):
			os.remove(self.srcFileToSaveAsFallback)
		self.showInfo()

	def loadPage(self):
		self.itemlist = [(_("Search running ..."), "")]
		self["list"].setList(self.itemlist)
		self.itemlist = []
		query_title = urllib.quote_plus(self.title_search)
		content_type = getattr(self, "content_type", "")
		search_query = self.title_search

		if self.useSearchTextOptimize:
			if content_type in ("movie", "film"):
				search_query = "%s film movie backdrop" % self.title_search
			elif content_type in ("series", "tv", "tvshow", "show"):
				search_query = "%s tv series backdrop" % self.title_search
			elif content_type in ("documentary", "doku"):
				search_query = "%s documentary" % self.title_search
			elif content_type in ("sport", "sports"):
				search_query = "%s sport broadcast" % self.title_search
			elif content_type in ("news", "nachrichten"):
				search_query = "%s news broadcast" % self.title_search
			else:
				search_query = "%s movie series backdrop" % self.title_search
			print("[DMI] use optimized search text",search_query)
		else:
			print("[DMI] use normal search text",search_query)

		query_title = urllib.quote_plus(search_query.encode("utf-8"))
		url = "https://www.bing.com/images/async?q=%s&first=%s&count=20&mmasync=1&adlt=strict&safeSearch=Strict&qft=+filterui:imagesize-%s%s" % (query_title, self.bingSearchStart, self.imageSize, self.webSearchImageAspect)

		agent = getRandomUserAgent()
		sniFactory = WebClientContextFactory(url) if "https" in url else None
		getPage(url, contextFactory=sniFactory, timeout=10, agent=agent).addCallback(self.downloadData).addErrback(self.downloadErrorInfo, url)

	def downloadData(self, data):
		self.itemlist = []

		BLOCKED_WORDS = (
			"porn", "xxx", "sex", "adult", "nude", "naked", "erotic",
			"playboy", "penthouse", "brazzers", "redtube", "xvideos",
			"xhamster", "youporn", "pornhub", "onlyfans", "escort",
			"hentai", "nsfw", "fetish", "pussy", "cock", "boobs",
			"nipple", "vagina", "dildo", "milf", "slut",
		)

		iusc_matches = _re.findall(r'<a[^>]+class="[^"]*iusc[^"]*"[^>]+m="([^"]+)"', data)
		if not iusc_matches:
			iusc_matches = _re.findall(r'<a[^>]+m="([^"]+)"[^>]+class="[^"]*iusc[^"]*"', data)

		for m_raw in iusc_matches:
			try:
				m_str = HTMLParser().unescape(m_raw)
				m_data = json.loads(m_str)
				murl = m_data.get("murl", "")
				title = str(m_data.get("t", "")).encode("utf-8")
				if not murl:
					continue
				img_w = int(m_data.get("mw", 0))
				img_h = int(m_data.get("mh", 0))
				if img_w > 0 and img_h > 0:
					img_max = max(img_w, img_h)
					img_min = min(img_w, img_h)
					if img_h > img_w * 1.6:
						continue
					if self.imageSize == "medium":
						if img_max < 500:
							continue
						if img_max >= 1280:
							continue
					elif self.imageSize == "large":
						if img_max < 1280:
							continue
						if img_max >= 3840:
							continue
					elif self.imageSize == "wallpaper":
						if img_max < 1920 or img_min < 1080:
							continue

				murl_lower = murl.lower()
				title_lower = title.lower()
				blocked = False
				for block_word in BLOCKED_WORDS:
					if block_word in murl_lower or block_word in title_lower:
						blocked = True
						break
				if blocked:
					continue

				if murl and (murl.lower().endswith((".jpg",".jpeg",".png")) or ".jpg" in murl.lower() or ".jpeg" in murl.lower() or ".png" in murl.lower()):
					imageurl = self.getCleanLink(murl)
					self.itemlist.append((title, imageurl))
			except Exception as e:
				pass

		if not self.itemlist:
			lines = data.split("&quot;murl&quot;:&quot;")
			lines.pop(0)
			for line in lines:
				url = line.split("&quot;,&quot;")[0]
				if url.lower().endswith((".jpg",".jpeg",".png")) or ".jpg" in url.lower() or ".jpeg" in url.lower() or ".png" in murl.lower():
					url_lower = url.lower()
					blocked = False
					for block_word in BLOCKED_WORDS:
						if block_word in url_lower:
							blocked = True
							break
					if blocked:
						continue
					imageurl = self.getCleanLink(url)
					pos1 = line.find('<li><a title="')
					pos2 = line.find('" href="',pos1 + len("<li><a title="))
					title=""
					if pos1 and pos2:
						title = str(HTMLParser().unescape(line[pos1+len("<li><a title=")+1:pos2]))
					self.itemlist.append((title, imageurl))

		if not self.itemlist:
			self.itemlist.append(("keine Suchtreffer gefunden", ""))

		self["list"].setList(self.itemlist)
		self.setTitle("DMI DataManager - BING Bilder-Suche (%s)" % len(self.itemlist))

	def getCleanLink(self, imagelink):
		imagelink = str(urllib.unquote(HTMLParser().unescape(str(imagelink))))
		imagelink = imagelink.replace(" ","%20")
		imagelink = imagelink.replace("ß","%C3%9F")
		imagelink = imagelink.replace("ä","%C3%A4")
		imagelink = imagelink.replace("ü","%C3%BC")
		imagelink = imagelink.replace("ö","%C3%B6")
		imagelink = imagelink.replace("©","%C2%A9")
		imagelink = imagelink.replace("–","%E2%80%93") #special char for "-"

		if imagelink.startswith("https://www.ardmediathek.de/img?imwidth="):
			imwidth = imagelink.split("&")[0].split("=")[1]
			imagelink = imagelink.replace("&url=","").replace(imagelink.split("&")[0],"").replace("{width}",imwidth)
		return imagelink

	def showInfo(self):
		entry = self['list'].getCurrent()
		self['fileinfo'].setText("")
		if not entry or entry[1] == "":
			return
		self['backdrop'].hide()
		self['key_red'].setText(_("image info"))
		url = str(self['list'].getCurrent()[1])
		type = "backdrop"
		if url != "":
			filename, file_extension = os.path.splitext(url)
			save_name = "/tmp/dmi_websearch" + file_extension
			self.srcFileToSaveAsFallback = save_name
			agent = getRandomUserAgent()
			try:
				if hasattr(self, "deferred"):
					self.deferred.cancel()
					del self.deferred
				sniFactory = WebClientContextFactory(url) if "https" in url else None
				self.deferred = downloadPage(url, save_name, contextFactory=sniFactory, timeout=10, agent=agent)
				self.lastDownloadUrl = url
				self.reloadCount = 0
				self.deferred.addCallback(self.downloadCallback, save_name, url)
				self.deferred.addErrback(self.downloadErrorInfo, url)
				self['fileinfo'].setText(_("Loading ..."))
			except:
				import traceback, sys
				traceback.print_exc()

	def downloadCallback(self, retValue, save_name, url):
		if self.lastDownloadUrl == url and os_path.exists(save_name):
			imgWhat = str(imghdr.what(save_name)).upper()
			if imgWhat not in ("JPEG","PNG", "NONE"):
				self['fileinfo'].setText(_("Fehler: fehlerhaftes Bildformat (%s)") % imgWhat)
				return
			self.picload.setPara((self.wSize.width(), self.wSize.height(), self.scale[0], self.scale[1], False, 0, "#FF000000"))
			res = self.picload.startDecode(save_name, False)
			pic = self.picload.getData()
			if not pic:
				pic = LoadPixmap(path=save_name)
			if not pic:
				pic = gPixmapPtr()
			self['backdrop'].setPixmap(pic)
			self['backdrop'].show()
			del pic
			self['key_green'].setText(_("save image"))
			file_stats = os.stat(save_name)
			fileinfo = _("Fileinfo: %s KB") % int(file_stats.st_size/1024)
			if PLIinstalled:
				try:
					img = Image.open(save_name)
					fileinfo += " - %sx%s" % (img.size[0], img.size[1])
				except:
					pass
			if save_name.lower().endswith(("jpg","jpeg")) or imgWhat == "JPEG":
				fileinfo += " - JPG"
			elif save_name.lower().endswith("png") or imgWhat == "PNG":
				fileinfo += " - PNG"
			self['fileinfo'].setText(fileinfo)
		elif self.lastDownloadUrl == url:
			self['fileinfo'].setText(_("Fehler beim Download"))

	def downloadErrorInfo(self, error, url):
		error = str(error)
		if "defer.CancelledError" in error:
			return
		try:
			if "OpenSSL.SSL.Error" in error or "307 Temporary Redirect" in error or "307 Moved Temporarily" in error:
				if url.startswith("http://") or ("307 Temporary Redirect" in error and self.reloadCount < 11):
					url = url.replace("http://", "https://")
					agent = getRandomUserAgent()
					sniFactory = WebClientContextFactory(url) if "https" in url else None
					self.deferred = downloadPage(url, self.srcFileToSaveAsFallback, contextFactory=sniFactory, timeout=10, agent=agent)
					self.lastDownloadUrl = url
					self.deferred.addCallback(self.downloadCallback, self.srcFileToSaveAsFallback, url)
					self.deferred.addErrback(self.downloadErrorInfo, url)
					self.reloadCount += 1
					return
				if "OpenSSL.SSL.Error" in error:
					error = "OpenSSL-Error"
				elif "307 Temporary Redirect" in error:
					error = "307 Temporary Redirect"
				elif "307 Moved Temporarily" in error:
					error = "307 Moved Temporarily"
			elif url.startswith("http://") and ("403 Forbidden" in error and self.reloadCount<11):
				url = url.replace("http://", "https://")
				agent = getRandomUserAgent()
				sniFactory = WebClientContextFactory(url) if "https" in url else None
				self.deferred = downloadPage(url, self.srcFileToSaveAsFallback, contextFactory=sniFactory, timeout=10, agent=agent)
				self.lastDownloadUrl = url
				self.deferred.addCallback(self.downloadCallback, self.srcFileToSaveAsFallback, url)
				self.deferred.addErrback(self.downloadErrorInfo, url)
				self.reloadCount +=1
				print("[DMI] downloadErrorInfo - reload url", self.reloadCount, url)
				return
			else:
				pos = error.find("'>: ")
				if pos>0:
					error = error[pos + len("'>: "):].rstrip("]").strip()
		except:
			import traceback, sys
			traceback.print_exc()
		self['fileinfo'].setText(_("Bild nicht erreichbar, Eintrag wird entfernt... (Fehler: %s)") % error)
		try:
			current_entry = self['list'].getCurrent()
			if current_entry and current_entry[1] == url:
				if not hasattr(self, "remove_tmr"):
					self.remove_tmr = eTimer()
				self.remove_tmr_conn = self.remove_tmr.timeout.connect(boundFunction(self.removeEntryCallback, url))
				self.remove_tmr.start(1000, True)
		except:
			pass

	def removeEntryCallback(self, url):
		try:
			new_itemlist = [item for item in self.itemlist if item[1] != url]
			if len(new_itemlist) < len(self.itemlist):
				idx = self['list'].getIndex()
				self.itemlist = new_itemlist
				self['list'].setList(self.itemlist)
				if idx < len(self.itemlist):
					self['list'].setIndex(idx)
				elif len(self.itemlist) > 0:
					self['list'].setIndex(len(self.itemlist) - 1)
				self.setTitle("DMI DataManager - BING Bilder-Suche (%s)" % len(self.itemlist))
		except:
			pass

	def keyCancel(self):
		if hasattr(self, "deferred"):
			self.deferred.cancel()
			del self.deferred
		self.close(self.savingFallback)

	def keyGreen(self):
		list = []
		list.append((_("as Backdrop-Image"), "backdrop"))
		list.append((_("as Poster-Image"), "poster"))
		list.append((_("as Logo-Image"), "logo"))

		self.session.openWithCallback(
			self.keyGreenCallback,
			ChoiceBox,
			windowTitle = _("save image as ..."),
			title = _("Please select an option below."),
			list = list,
		)

	def keyGreenCallback(self, retValue):
		retValue = retValue and retValue[1]
		if not retValue:
			return

		images_path = DMI_IMAGE_PATH

		old_imageName = ""
		self.dbImageName = ""
		self.oldImageName = ""
		if self.dbEntry is None:
			data = None
			if self.content_type == "movie" and self.content_year:
				key = storage_key = "%s_%s_%s" % (self.org_title_search.lower(), self.content_year, self.content_type)
				params = (key,)
				sql = "SELECT id, tmdb_id, poster_path, backdrop_path, logo_path FROM media_cache WHERE key = ?"
				data = _db_get_select(config.plugins.dreammediainfo.db_path.value, sql, params)
			if not data:
				key = storage_key = "%s_%s" % (self.org_title_search.lower(), self.content_type)
				params = (key,)
				sql = "SELECT id, tmdb_id, poster_path, backdrop_path, logo_path FROM media_cache WHERE key = ?"
				data = _db_get_select(config.plugins.dreammediainfo.db_path.value, sql, params)
			title = str(self.org_title_search)
			if data:
				(id, tmdb_id, poster, backdrop, logo) = data
			else:
				id = ""
				tmdb_id = ""
				poster = ""
				backdrop = ""
				logo = ""

			self.dbEntry = (id, title, self.content_type, poster, backdrop, "", tmdb_id, logo, "", title, key)

		if retValue == "poster":
			if self.dbEntry[3] and self.dbEntry[3] != "None":
				old_imageName = os.path.splitext(self.dbEntry[3])[0].lstrip('/')
			imageText = "Poster-Image"
		elif retValue == "backdrop":
			if self.dbEntry[4] and self.dbEntry[4] != "None":
				old_imageName = os.path.splitext(self.dbEntry[4])[0].lstrip('/')
			imageText = "Backdrop-Image"
		elif retValue == "logo":
			if self.dbEntry[7] and self.dbEntry[7] != "None":
				old_imageName = os.path.splitext(self.dbEntry[7])[0].lstrip('/')
			imageText = "Logo-Image"

		if old_imageName:
			ext = os.path.splitext(old_imageName)[1] or ".jpg"
			old_imageName = old_imageName + "_" + retValue + ext
			self.oldImageName = old_imageName

		new_imageName = generate_random_string(28)
		self.dbImageName = "/" + new_imageName + ".jpg"
		new_imageName = new_imageName + "_" + retValue + ".jpg"

		eventName = self.org_title_search
		overwrite_text = ""
		existFallbackImage = None

		if old_imageName and fileExists(images_path + old_imageName):
			existFallbackImage = images_path + old_imageName
			overwrite_text = "\n\nHinweis:\nEs besteht bereits ein lokales %s.\nDas bestehende lokale %s wird dabei überschrieben." % (imageText, imageText)
		self.session.openWithCallback(boundFunction(self.saveFallbackCallback, images_path, new_imageName, retValue), DMIfallbackMessageBox, "Soll das aktuelle Bild als lokales %s gespeichert werden ?\n\n'%s' %s" % (imageText, eventName, overwrite_text),eventImage=self.srcFileToSaveAsFallback, fallbackImage=existFallbackImage, imageType = retValue)

	def saveFallbackCallback(self, images_path, imageName, type, retValue):
		if retValue:
			if self.dbEntry and not self.dbEntry[0]:
				data = {"id": ""}
				key = storage_key = "%s_%s" % (self.org_title_search.lower(), self.content_type)
				title = str(self.org_title_search)
				path = config.plugins.dreammediainfo.db_path.value
				id = _db_set(path, key, title, self.content_type, data, False)
				dbEntryList = list(self.dbEntry)
				dbEntryList[0] = id
				self.dbEntry = tuple(dbEntryList)

			self.tmr = eTimer()
			self.tmr_conn = self.tmr.timeout.connect(boundFunction(self.saveFallbackCallback1,images_path, imageName, type, retValue))
			self.msgBox = self.session.openWithCallback(self.showSaveMessage, MessageBox, "Das Bild wird gespeichert ...", MessageBox.TYPE_INFO)
			self.tmr.start(50,True)

	def saveFallbackCallback1(self, images_path, imageName, type, retValue):
		if retValue and self.dbEntry:
			if not os_path.exists(images_path):
				createDir(images_path)
			filename = images_path + imageName
			imageSize = ""
			fileSize = ""
			if PLIinstalled and os_path.exists(self.srcFileToSaveAsFallback):
				try:
					img = Image.open(self.srcFileToSaveAsFallback)
					if type == "backdrop":
						base_width = 1280
					elif type in ("poster", "logo"):
						base_width = 500
					if img.size[0] > base_width:
						wpercent = (base_width / float(img.size[0]))
						hsize = int((float(img.size[1]) * float(wpercent)))
						img = img.resize((base_width, hsize), Image.ANTIALIAS)
					img.save(filename, format="JPEG")
					imageSize = "%sx%s" % (img.size[0], img.size[1])
				except:
					import traceback, sys
					traceback.print_exc()
					self['backdrop'].instance.save(ePixmap.FMT_JPEG, filename)
			else:
				self['backdrop'].instance.save(ePixmap.FMT_JPEG, filename)

			if os_path.exists(filename):
				file_stats = os.stat(filename)
				fileSize = "%s KB" % int(file_stats.st_size/1024)
			msgTxt = "Das Bild für '%s' wurde gespeichert." % self.dbEntry[1]
			msgTxt += "\n\nDatei: " + filename
			msgTxt += "\nTyp: " + type.capitalize()
			if fileSize:
				msgTxt += "\nGröße: " + fileSize
			if imageSize:
				msgTxt += "\nAuflösung: " + imageSize

			self.msgTxt = msgTxt
			self.msgBox.close()
			self.savingFallback = True

			if self.dbImageName:
				conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
				conn.text_factory = str
				cur = conn.cursor()
				if type == "poster":
					cur.execute('UPDATE media_cache SET poster_path = ? WHERE id = ?', (self.dbImageName, self.dbEntry[0]))
				elif type == "backdrop":
					cur.execute('UPDATE media_cache SET backdrop_path = ? WHERE id = ?', (self.dbImageName, self.dbEntry[0]))
				elif type == "logo":
					cur.execute('UPDATE media_cache SET logo_path = ? WHERE id = ?', (self.dbImageName, self.dbEntry[0]))
				self.changingDB = True
				conn.commit()
				conn.close()

				self.deleteOldImages(type)

				try:
					for eventData in DreamMediaInfo._event_data_map:
						db_key = DreamMediaInfo._event_data_map[eventData][1].get("db_key")
						if type == "backdrop":
							imagepath = DreamMediaInfo._event_data_map[eventData][1].get("B")
							if (self.dbEntry[4] and self.dbEntry[4] == imagepath) or (self.dbEntry[10] and self.dbEntry[10] == db_key):
								DreamMediaInfo._event_data_map[eventData][1]["B"] = self.dbImageName
						elif type == "poster":
							imagepath = DreamMediaInfo._event_data_map[eventData][1].get("P")
							if (self.dbEntry[3] and self.dbEntry[3] == imagepath) or (self.dbEntry[10] and self.dbEntry[10] == db_key):
								DreamMediaInfo._event_data_map[eventData][1]["P"] = self.dbImageName
						elif type == "logo":
							imagepath = DreamMediaInfo._event_data_map[eventData][1].get("L")
							if (self.dbEntry[7] and self.dbEntry[7] == imagepath) or (self.dbEntry[10] and self.dbEntry[10] == db_key):
								DreamMediaInfo._event_data_map[eventData][1]["L"] = self.dbImageName

					dbEntryList = list(self.dbEntry)
					if type == "backdrop":
						dbEntryList[4] = self.dbImageName
					elif type == "poster":
						dbEntryList[3] = self.dbImageName
					elif type == "logo":
						dbEntryList[7] = self.dbImageName
					self.dbEntry = tuple(dbEntryList)

				except:
					import traceback
					traceback.print_exc()

	def deleteOldImages(self, type):
		if type == "backdrop":
			filename = self.dbEntry[4]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "backdrop", ext)
		elif type == "poster":
			filename = self.dbEntry[3]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "poster", ext)
		elif type == "logo":
			filename = self.dbEntry[7]
			if filename:
				filename_base = os.path.splitext(filename)[0].lstrip('/')
				ext = os.path.splitext(filename)[1] or ".jpg"
				filename = "%s_%s%s" % (filename_base, "logo", ext)

		if filename:
			pic_name = os.path.join(DMI_IMAGE_PATH, filename)
			if os_path.exists(pic_name):
				os.remove(pic_name)

	def showSaveMessage(self):
		if self.msgTxt:
			self.session.open(MessageBox, self.msgTxt, MessageBox.TYPE_INFO)

	def keyMenu(self):
		entry = self['list'].getCurrent()
		if entry:
			list = []
			list.append((_("add '%s' to search") % "backdrop", "search_backdrop"))
			list.append((_("add '%s' to search") % "poster", "search_poster"))
			list.append((_("add '%s' to search") % "logo", "search_logo"))
			list.append((_("add '%s' to search") % "wallpaper", "search_wallpaper"))
			list.append((_("add '%s' to search") % "movie", "search_movie"))
			list.append((_("add '%s' to search") % "serie", "search_serie"))
			if self.serviceName:
				list.append((_("add '%s' to search") % self.serviceName, "search_service"))
			if not "-wide" in self.webSearchImageAspect:
				list.append((_("search for wide images"), "search_wide"))
			if not "-tall" in self.webSearchImageAspect:
				list.append((_("search for narrow images"), "search_tall"))
			if self.webSearchImageAspect:
				list.append((_("search for all images"), "search_all"))
			if self.useSearchTextOptimize:
				list.append((_("don't use search text optimization"), "normal_searchtext"))
			else:
				list.append((_("use search text optimization"), "optimize_searchtext"))
			if self.searchEngine == "bing":
				list.append((_("more search results"), "search_next"))

			self.session.openWithCallback(
				self.keyMenuCallback,
				ChoiceBox,
				windowTitle = _("Menu Web-Image-Search"),
				title = _("Please select an option below."),
				list = list,
			)

	def keyMenuCallback(self, retValue):
		if retValue:
			try:
				search_text = self.title_search
				if retValue[1] == "search_next":
					self.bingSearchStart += 21
				elif retValue[1] in ("search_wide", "search_tall", "search_all"):
					if retValue[1] == "search_all":
						self.webSearchImageAspect = ""
					else:
						self.webSearchImageAspect = "+filterui:aspect-%s" % retValue[1].split("_")[1]
					self.bingSearchStart = 0
				elif retValue[1] in ("search_service",):
					search_text += " " + self.serviceName
					self.bingSearchStart = 0
				elif retValue[1] in ("search_movie", "search_serie"):
					search_text = re_sub(' movie$| serie$', '', search_text)
					search_text += " " + retValue[1].split("_")[1]
					self.bingSearchStart = 0
				elif retValue[1] == "normal_searchtext":
					self.useSearchTextOptimize = False
				elif retValue[1] == "optimize_searchtext":
					self.useSearchTextOptimize = True
				else:
					search_text = re_sub(' \+poster$| \+backdrop$', '', search_text)
					search_text = re_sub('  \+logo$| \+wallpaper$', '', search_text)
					search_text += " +" + retValue[1].split("_")[1]
					self.bingSearchStart = 0
				self.newSearchCallback(False,search_text)
			except:
				import traceback, sys
				traceback.print_exc()

	def keyInfo(self):
		entry = self['list'].getCurrent()
		if entry:
			msgTxt  = _("Info for selected entry\n\n")
			msgTxt += "Text: " + str(entry[0]) + "\n"
			msgTxt += "ImageUrl: " + str(entry[1]) + "\n"
			msgTxt += self['fileinfo'].getText()
			self.session.open(MessageBox, msgTxt, MessageBox.TYPE_INFO)

	def keyBlue(self):
		self.session.openWithCallback(
			boundFunction(self.newSearchCallback, True),
			NTIVirtualKeyBoard,
			title = _("Enter text to search for"),
			text = self.title_search)

	def keyBlueLong(self):
		self.session.openWithCallback(
			boundFunction(self.newSearchCallback, True),
			NTIVirtualKeyBoard,
			title = _("Enter text to search for"),
			text = self.org_title_search)

	def newSearchCallback(self, resetSearchStart=False, retValue=None):
		if retValue:
			if resetSearchStart:
				self.bingSearchStart = 0
			self.title_search = retValue
			self['searchtext'].setText(self.getWidgetSearchText())
			self.reloadPage()

	def keyYellow(self):
		if self.imageSize == "medium":
			self.imageSize = "large"
		elif self.imageSize == "large":
			self.imageSize = "wallpaper"
		else:
			self.imageSize = "medium"
		self['key_yellow'].setText("%s Image" % self.imageSize)
		self.reloadPage()


class DMIfallbackMessageBox(MessageBox):
	if sz_w == 1280:
		skin = """
		<screen name="DMIfallbackMessageBox" position="center,175" size="900,0" title="Message">
			<widget name="text" position="110,15" size="450,0" font="Regular;22"/>
			<widget name="QuestionPixmap" pixmap="skin_default/icons/input_question.png" position="30,30" size="53,53"/>
			<widget name="eventPicture" position="620,10" scale="fill" size="250,150"/>
			<widget name="fallbackPicture" position="620,180" scale="fill" size="250,150"/>
			<widget name="list" position="20,0" size="860,90"/>
		</screen>"""
	else:
		skin = """
		<screen name="DMIfallbackMessageBox" position="center,300" size="1200,0" title="Message">
			<widget font="Regular;30" name="text" position="160,30" size="640,0"/>
			<widget name="QuestionPixmap" pixmap="Default-FHD/skin_default/icons/input_question.svg" position="20,20" size="100,100"/>
			<widget name="eventPicture" position="840,20" scale="fill" size="335,200"/>
			<widget name="fallbackPicture" position="840,260" scale="fill" size="335,200"/>
			<widget enableWrapAround="1" name="list" position="20,0" size="1160,100"/>
		</screen>"""

	def __init__(self, session, text, type = MessageBox.TYPE_YESNO, timeout = -1, close_on_any_key = False, default = True, enable_input = True, msgBoxID = None, windowTitle = None, additionalActionMap=None, title = _("Message"),eventImage=None, fallbackImage=None, imageType="backdrop"):
		MessageBox.__init__(self, session, text, type = type, timeout = timeout, close_on_any_key = close_on_any_key, default = default, enable_input = enable_input, msgBoxID = msgBoxID, windowTitle = windowTitle, additionalActionMap=additionalActionMap, title = title)

		self.eventImage = str(eventImage)
		self.fallbackImage = str(fallbackImage)
		self.imageType = str(imageType)
		self.skinName = ["DMIfallbackMessageBox", "EDMfallbackMessageBox"]
		self["eventPicture"] = Pixmap()
		self["fallbackPicture"] = Pixmap()
		self["fallbackPicture"].hide()
		self.picload = ePicLoad()

		self.onLayoutFinish.append(self.onLayoutFinished)

	def onLayoutFinished(self):
		self.resizeWidgets()
		if self.imageType == "cover":
			self["eventPicture"].instance.setScale(ePixmap.SCALE_TYPE_HEIGHT)
			self["fallbackPicture"].instance.setScale(ePixmap.SCALE_TYPE_HEIGHT)
		elif self.imageType == "logo":
			self["eventPicture"].instance.setScale(ePixmap.SCALE_TYPE_WIDTH)
			self["fallbackPicture"].instance.setScale(ePixmap.SCALE_TYPE_WIDTH)

		self.wSize = self["eventPicture"].instance.size()
		self.scale = AVSwitch().getFramebufferScale()
		self.picload.setPara((self.wSize.width(), self.wSize.height(), self.scale[0], self.scale[1], False, 0, "#FF000000"))
		res = self.picload.startDecode(self.eventImage, False)
		pic = self.picload.getData()
		self["eventPicture"].setPixmap(pic)

		if self.fallbackImage:
			self["fallbackPicture"].instance.setPixmapFromFile(self.fallbackImage)
			self["fallbackPicture"].show()

	def resizeWidgets(self):
		try:
			orgtextwidth = self["text"].instance.size().width()
			textsize = self["text"].getSize()
			if sz_w == 1920:
				newtextHeight = textsize[1] + 110
			else:
				newtextHeight = textsize[1] + 90
			self["text"].instance.resize(eSize(*(orgtextwidth, newtextHeight)))
			if sz_w == 1920:
				wsizey = newtextHeight + 120
			else:
				wsizey = newtextHeight + 90
			orgwidth = self.instance.size().width()
			self.instance.resize(eSize(*(orgwidth,wsizey)))
			listpos = self["list"].instance.position()
			self["list"].instance.move(ePoint(listpos.x(),newtextHeight))
		except:
			import traceback, sys
			traceback.print_exc()
