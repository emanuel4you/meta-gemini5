# -*- coding: utf-8 -*-
# coded by zombi,friends and KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

from __future__ import print_function
from Plugins.Plugin import PluginDescriptor
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Components.ConfigList import ConfigListScreen
from Components.config import config, ConfigSubsection, ConfigText, ConfigYesNo, ConfigInteger, ConfigSelection, getConfigListEntry
from Components.ActionMap import ActionMap
from Components.Label import Label
from Tools.Directories import fileExists, resolveFilename, SCOPE_LANGUAGE
from Tools.BoundFunction import boundFunction
import os, io, sqlite3, time, shutil, json, re
from Components.ScrollLabel import ScrollLabel
from enigma import getDesktop, eTimer, eServiceCenter
from . import dmi_api
from Components.Converter.DreamMediaInfo import _event_data, _get_search_heuristics

plugin_version = "3.0-r14"

sz_w = getDesktop(0).size().width()

TEXT_DOMAIN = "DreamMediaInfo"
LOCALE_PATH = "/usr/lib/enigma2/python/Plugins/Extensions/%s/locale" % TEXT_DOMAIN

def _T(text):
	try:
		if hasattr(text, 'encode'):
			return text.encode("utf-8", "ignore")
		return text
	except Exception:
		return str(text)

import gettext
from Components.Language import language

lang = language.getLanguage()
os.environ["LANGUAGE"] = lang[:2]
gettext.bindtextdomain(TEXT_DOMAIN, LOCALE_PATH)
gettext.bindtextdomain("enigma2", resolveFilename(SCOPE_LANGUAGE))
gettext.textdomain(TEXT_DOMAIN)

def _(txt):
	try:
		translation = gettext.dgettext(TEXT_DOMAIN, txt)
		if translation != txt:
			return translation
	except Exception:
		pass
	return txt

from .dmiContentManager import dmiDataManagerTMDB
from .dmiTMDBSearch import dmiTMDBsearch

LOG_PATH = "/tmp/dreammediainfo_debug.log"
DEFAULT_TTL_HOURS = 48
DEFAULT_DB_PATH = "/data/dreammediainfo.db"
DEFAULT_LANGS = "de,en"
DMI_IMAGE_FOLDER = "/data/dmi_image/"
LAST_AUTO_CLEANUP_PATH = "/etc/enigma2/dreammediainfo_autocleanup.ts"
DB_PATH_CHOICES = {"/data/dreammediainfo.db": "/data/dreammediainfo.db"}

config.plugins.dreammediainfo = ConfigSubsection()
config.plugins.dreammediainfo.api_langs = ConfigText(default=DEFAULT_LANGS, fixed_size = False)
config.plugins.dreammediainfo.db_path = ConfigSelection(choices=DB_PATH_CHOICES, default=DEFAULT_DB_PATH)
config.plugins.dreammediainfo.ttl_hours = ConfigInteger(default=DEFAULT_TTL_HOURS, limits=(1, 8760))
config.plugins.dreammediainfo.debug = ConfigYesNo(default=True)
config.plugins.dreammediainfo.enable_tmdb = ConfigYesNo(default=False)
config.plugins.dreammediainfo.enable_tmdb_images = ConfigYesNo(default=False)
config.plugins.dreammediainfo.max_db_size_mb = ConfigInteger(default=100, limits=(10, 500))

default_tmdb_counter = json.dumps({"date": time.strftime("%Y-%m-%d"), "count": 0})
config.plugins.dreammediainfo.tmdb_counter = ConfigText(default=default_tmdb_counter, fixed_size = False)

dmi_api._load_tmdb_counter()

def recreate_db(db_path):
	try:
		d = os.path.dirname(db_path)
		if d and not os.path.exists(d):
			os.makedirs(d)
		if os.path.exists(db_path) and os.path.getsize(db_path) <= 100:
			try:
				os.remove(db_path)
			except Exception:
				pass

		conn = sqlite3.connect(db_path)
		cur = conn.cursor()

		cur.execute("""CREATE TABLE IF NOT EXISTS media_cache (
			id INTEGER PRIMARY KEY AUTOINCREMENT,
			key TEXT UNIQUE,
			title TEXT,
			type TEXT,
			tmdb_id TEXT,
			data TEXT,
			ts INTEGER,
			poster_path TEXT,
			backdrop_path TEXT,
			logo_path TEXT
		)""")

		cur.execute("CREATE TABLE IF NOT EXISTS episode_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE, data TEXT, ts INTEGER)")
		cur.execute("CREATE TABLE IF NOT EXISTS match_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, key TEXT UNIQUE, se TEXT, ts INTEGER)")
		cur.execute("CREATE TABLE IF NOT EXISTS epg_to_tmdb (id INTEGER PRIMARY KEY AUTOINCREMENT, epg_title TEXT, tmdb_title TEXT, tmdb_id TEXT)")
		cur.execute("CREATE INDEX IF NOT EXISTS isMedia ON media_cache (id, tmdb_id, type)")
		conn.commit()
		conn.close()
		os.chmod(db_path, 0o644)
		return True
	except Exception:
		import traceback
		traceback.print_exc()
		return False


def cleanup_db(db_path, mode, ttl_hours=48):
	total_cleaned_count = 0
	total_images_deleted = 0
	conn = None

	if mode == 'all' or mode == 'images_only':
		try:
			if os.path.exists(DMI_IMAGE_FOLDER):
				for item in os.listdir(DMI_IMAGE_FOLDER):
					item_path = os.path.join(DMI_IMAGE_FOLDER, item)
					if os.path.isfile(item_path) or os.path.islink(item_path):
						os.unlink(item_path)
						total_images_deleted += 1
					elif os.path.isdir(item_path):
						shutil.rmtree(item_path)
		except Exception:
			pass
		if mode == 'images_only':
			return 0, total_images_deleted
		if mode == 'all':
			return 0, total_images_deleted

	try:
		if not os.path.exists(db_path):
			return 0, 0

		conn = sqlite3.connect(db_path)
		cur = conn.cursor()

		ttl_seconds = int(ttl_hours) * 3600
		cutoff_ts = int(time.time()) - ttl_seconds

		if mode == 'expired':
			sql_select_images = "SELECT poster_path, backdrop_path, logo_path FROM media_cache WHERE ts > 0 and ts < ?"
			cur.execute(sql_select_images, (cutoff_ts,))

			image_paths_to_delete = set()
			for row in cur.fetchall():
				for path_fragment in row:
					if path_fragment and path_fragment != 'None':
						full_path = os.path.join(DMI_IMAGE_FOLDER, os.path.basename(path_fragment))
						image_paths_to_delete.add(full_path)

			for full_path in image_paths_to_delete:
				try:
					if os.path.exists(full_path) and os.path.isfile(full_path):
						os.remove(full_path)
						total_images_deleted += 1
				except Exception:
					pass

		tables = ["media_cache", "episode_cache", "match_cache"]

		for table in tables:
			sql = ""
			params = ()

			if mode == 'expired':
				sql = "DELETE FROM %s WHERE ts > 0 and ts < ?" % table
				params = (cutoff_ts,)
			elif mode == 'error':
				if table == "media_cache" or table == "episode_cache":
					sql = "DELETE FROM %s WHERE data = '{}' OR data IS NULL OR data = '{\"episodes\": []}'" % table
				else:
					continue

			if sql:
				cur.execute(sql, params)
				total_cleaned_count += cur.rowcount

		conn.commit()
		conn.close()

		return total_cleaned_count, total_images_deleted

	except Exception:
		if conn:
			conn.close()
		return -1, 0

def compress_db(db_path):
	try:
		conn = sqlite3.connect(db_path)
		conn.text_factory = str
		conn.cursor().execute("VACUUM")
		conn.commit()
		conn.close()
	except Exception:
		pass

def do_auto_cleanup_on_startup():

	db_path = config.plugins.dreammediainfo.db_path.value

	if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
		recreate_db(db_path)
		if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
			return

	if config.plugins.dreammediainfo.max_db_size_mb.value < 10:
		return

	CLEANUP_INTERVAL_SECONDS = 24 * 3600
	current_ts = int(time.time())
	last_cleanup_ts = 0

	if os.path.exists(LAST_AUTO_CLEANUP_PATH):
		try:
			with open(LAST_AUTO_CLEANUP_PATH, "r") as f:
				last_cleanup_ts = int(f.read().strip())
		except Exception:
			pass

	if (current_ts - last_cleanup_ts) < CLEANUP_INTERVAL_SECONDS:
		return

	try:
		max_size_bytes = config.plugins.dreammediainfo.max_db_size_mb.value * 1024 * 1024

		if os.path.exists(db_path) and os.path.getsize(db_path) > max_size_bytes:
			conn = sqlite3.connect(db_path)
			cursor = conn.cursor()
			DELETE_BATCH_SIZE = 1000

			while os.path.getsize(db_path) > max_size_bytes:
				cursor.execute("DELETE FROM media_cache WHERE id IN (SELECT id FROM media_cache ORDER BY ts ASC LIMIT ?)", (DELETE_BATCH_SIZE,))
				cursor.execute("DELETE FROM episode_cache WHERE id IN (SELECT id FROM episode_cache ORDER BY ts ASC LIMIT ?)", (DELETE_BATCH_SIZE,))
				cursor.execute("DELETE FROM match_cache WHERE id IN (SELECT id FROM match_cache ORDER BY ts ASC LIMIT ?)", (DELETE_BATCH_SIZE,))

				conn.commit()
				if cursor.rowcount == 0:
					break

			conn.close()
			compress_db(db_path)

	except Exception:
		pass

	try:
		with open(LAST_AUTO_CLEANUP_PATH, "w") as f:
			f.write(str(current_ts))
	except Exception:
		pass

def getSizeText(total_size):
	if total_size >= 1024 * 1024:
		return "%.2f MB" % (total_size / (1024.0 * 1024.0))
	elif total_size >= 1024:
		return "%.1f KB" % (total_size / 1024.0)
	else:
		return "%d Bytes" % total_size

def get_dir_size(path='.'):
	total_size = 0
	try:
		if os.path.isdir(path):
			for dirpath, dirnames, filenames in os.walk(path):
				for f in filenames:
					fp = os.path.join(dirpath, f)
					if not os.path.islink(fp):
						total_size += os.path.getsize(fp)
			return total_size
		elif os.path.isfile(path):
			return os.path.getsize(path)
		else:
			return 0
	except Exception:
		return 0

def get_db_stats(db_path):
	stats = {
		"Media_Cache": 0, "Episode_Cache": 0, "Match_Cache": 0,
		"Poster_Count": 0, "Backdrop_Count": 0, "Logo_Count": 0,
		"Image_Folder_Size": "0 Bytes", "Size": "0 Bytes", "TMDB_Counter": -1
	}
	total_size = 0

	if os.path.exists(db_path):
		try:
			total_size = os.path.getsize(db_path)
			conn = sqlite3.connect(db_path)
			cur = conn.cursor()
			cur.execute("SELECT COUNT(*) FROM media_cache"); stats["Media_Cache"] = cur.fetchone()[0]
			cur.execute("SELECT COUNT(*) FROM episode_cache"); stats["Episode_Cache"] = cur.fetchone()[0]
			cur.execute("SELECT COUNT(*) FROM match_cache"); stats["Match_Cache"] = cur.fetchone()[0]
			conn.close()
		except Exception:
			if conn: conn.close()
			pass

	try:
		stats["TMDB_Counter"] = dmi_api.get_current_tmdb_access_count()
	except Exception:
		stats["TMDB_Counter"] = -2

	stats["Size"] = getSizeText(total_size)

	image_size_bytes = get_dir_size(DMI_IMAGE_FOLDER)
	stats["Image_Folder_Size"] = getSizeText(image_size_bytes)

	if os.path.isdir(DMI_IMAGE_FOLDER):
		for filename in os.listdir(DMI_IMAGE_FOLDER):
			if os.path.isfile(os.path.join(DMI_IMAGE_FOLDER, filename)):
				lower_filename = filename.lower()
				if "_poster" in lower_filename:
					stats["Poster_Count"] += 1
				elif "_backdrop" in lower_filename:
					stats["Backdrop_Count"] += 1
				elif "_logo" in lower_filename:
					stats["Logo_Count"] += 1

	return stats

class CacheCleanupScreen(Screen, ConfigListScreen):
	def __init__(self, session, db_path, ttl_value):
		if sz_w >= 2560:
			self.skin = """
			<screen backgroundColor="#ff000000" flags="wfNoBorder" name="CacheCleanupScreen" position="center,center" size="1500,650" title="DreamMediaInfo - Cache Cleanup">
				<eLabel backgroundColor="background" cornerDia="40" position="0,80" size="1500,570" zPosition="-1"/>
				<eLabel cornerDia="160" backgroundColor="background" position="40,0" size="160,160" zPosition="-1"/>
				<eLabel font="Regular;55" foregroundColor="white" halign="center" position="60,20" size="120,120" text="Info" transparent="1" valign="center"/>
				<widget font="Regular;48" halign="right" noWrap="1" position="260,100" render="Label" size="1200,58" source="Title"/>
				<eLabel backgroundColor="#13191c" cornerDia="80" font="Regular;34" foregroundColor="white" halign="center" position="center,460" size="1200,80" text="Use the left and right buttons to change an option." valign="center"/>
				<widget backgroundColor="green" cornerDia="40,bottom" font="Regular;36" foregroundColor="white" halign="center" position="0,580" shadowBlur="5.0" shadowColor="black" size="1500,70" name="key_green" valign="center" zPosition="1"/>
				<widget enableWrapAround="1" name="config" position="40,200" scrollbarMode="showOnDemand" size="1420,210"/>
			</screen>"""
		elif sz_w >= 1920:
			self.skin = """
			<screen name="CacheCleanupScreen" position="center,center" size="1200,150" title="DreamMediaInfo - Cache Cleanup">
				<layout name="2Button"/>
				<layout name="2Button_name"/>
				<widget enableWrapAround="1" name="config" position="10,90" scrollbarMode="showOnDemand" size="1180,45"/>
			</screen>"""
		else:
			self.skin = """
			<screen name="CacheCleanupScreen" position="center,center" size="820,100" title="DreamMediaInfo - Cache Cleanup">
				<layout name="2Button"/>
				<layout name="2Button_name"/>
				<widget enableWrapAround="1" name="config" scrollbarMode="showOnDemand" position="10,60" size="800,30"/>
			</screen>"""

		Screen.__init__(self, session)
		self.db_path = db_path
		self.ttl_value = ttl_value

		self.cleanup_choices_list = [
			("all", _("Delete Entire Cache (Recreate)")),
			("expired", _("Delete Only Expired Entries (after TTL)")),
			("error", _("Delete Only Error Entries (no TMDB data)")),
			("images_only", _("Delete Only Image Cache")),
		]

		self.list = [
			getConfigListEntry(_("Select Cache Mode:"),
				ConfigSelection(
					choices=self.cleanup_choices_list
				),
				_("Warning: 'Delete Entire Cache' is a final action.")
			)
		]

		ConfigListScreen.__init__(self, self.list, session=session)
		self.cleanup_mode = self.list[0][1]

		self["actions"] = ActionMap(["OkCancelActions", "ColorActions"],
		{
			"ok": self.start_cleanup,
			"cancel": self.close,
			"red": self.close,
			"green": self.start_cleanup,
		}, -2)

		self["key_red"] = Label(_("Cancel"))
		self["key_green"] = Label(_("Start Cleanup"))
		self.onShown.append(self.setWindowTitle)

	def setWindowTitle(self):
		self.setTitle(_T(_("DreamMediaInfo - Cache Cleanup")))

	def start_cleanup(self):
		mode = self.cleanup_mode.value
		if mode == 'all':
			self.confirm_recreate()
		elif mode == 'images_only':
			self.confirm_image_only_cleanup()
		else:
			display_mode = dict(self.cleanup_choices_list).get(mode, mode)
			msg = _("Should the cache be cleaned up in mode '%s'?") % display_mode
			self.session.openWithCallback(
				self.run_cleanup_with_mode,
				MessageBox,
				_T(msg),
				MessageBox.TYPE_YESNO
			)

	def confirm_recreate(self):
		def cb(result):
			if result:
				db_count, total_images_deleted = cleanup_db(self.db_path, 'all', self.ttl_value)

				try:
					if os.path.exists(self.db_path):
						os.remove(self.db_path)
				except Exception as e:
					self.session.open(MessageBox, _T(_("Error deleting the old database file!") + "\n" + str(e)), MessageBox.TYPE_ERROR)
					self.close()
					return

				ok = recreate_db(self.db_path)
				if ok:
					msg = _("Database and image cache recreated.")
					if total_images_deleted > 0:
						msg += _("\n%d images were also deleted.") % total_images_deleted
					self.session.open(MessageBox, _T(msg), MessageBox.TYPE_INFO, timeout=6)
					self.close(True)
				else:
					self.session.open(MessageBox, _T(_("Error creating the database structure!")), MessageBox.TYPE_ERROR)
					self.close()
		msg = _("Do you want to delete the entire database and recreate it? This will also delete ALL cached images.")
		self.session.openWithCallback(cb, MessageBox, _T(msg), MessageBox.TYPE_YESNO)

	def confirm_image_only_cleanup(self):
		def cb(result):
			if result:
				db_count, total_images_deleted = cleanup_db(self.db_path, 'images_only', self.ttl_value)

				if db_count >= 0:
					msg = _("Image Cache Cleanup completed.")
					if total_images_deleted > 0:
						msg += _("\n%d images were deleted.") % total_images_deleted
					else:
						msg += _("\nNo images found to delete.")

					msg += _("\n\nNote: The database entries for the images are preserved.")

					self.session.open(MessageBox, _T(msg), MessageBox.TYPE_INFO, timeout=8)
					self.close(True)
				else:
					self.session.open(MessageBox, _T(_("Error during image cleanup!")), MessageBox.TYPE_ERROR)
					self.close()

		msg = _("Do you want to delete ONLY the cached images? The database entries will NOT be deleted.")
		self.session.openWithCallback(cb, MessageBox, _T(msg), MessageBox.TYPE_YESNO)

	def run_cleanup_with_mode(self, result):
		if result:
			count, img_count = cleanup_db(self.db_path, self.cleanup_mode.value, self.ttl_value)

			if count >= 0:
				msg = _("Cleanup completed. %d entries deleted.") % count
				if img_count > 0:
					msg += _("\n%d images were also deleted.") % img_count

				self.session.open(MessageBox, _T(msg), MessageBox.TYPE_INFO, timeout=5)
				self.close(True)
			else:
				self.session.open(MessageBox, _T(_("Error during cleanup!")), MessageBox.TYPE_ERROR)
				self.close()

class LogViewerScreen(Screen):
	def __init__(self, session):
		if sz_w >= 2560:
			self.skin = """
			<screen backgroundColor="#ff000000" flags="wfNoBorder" name="LogViewerScreen" position="center,center" size="1920,1080" title="DreamMediaInfo - Debug Log">
				<eLabel backgroundColor="#41535c" cornerDia="40,top" position="0,0" size="1920,70" zPosition="-1"/>
				<eLabel backgroundColor="#28343b" cornerDia="40,bottom" position="0,70" size="1920,1010" zPosition="-3"/>
				<widget backgroundColor="#41535c" font="Regular;42" foregroundColor="white" position="60,12" render="Label" size="1280,48" source="Title"/>
				<widget backgroundColor="#41535c" font="Regular;40" foregroundColor="white" halign="right" position="1360,14" render="Label" size="500,40" source="global.CurrentTime">
					<convert type="ClockToText">Format:%a %d.%m.  %H:%M</convert>
				</widget>
				<eLabel backgroundColor="#13191c" cornerDia="40" position="20,100" size="1880,880" zPosition="-2"/>
				<widget font="Regular;32" name="logger" position="40,120" size="1840,840" transparent="1"/>
				<eLabel backgroundColor="#41535c" cornerDia="60" font="Regular;34" foregroundColor="white" halign="center" position="1740,1000" size="140,60" text="EXIT" valign="center"/>
			</screen>"""
		elif sz_w >= 1920:
			self.skin = """
			<screen name="LogViewerScreen" position="center,170" size="1200,820" title="DreamMediaInfo - Debug Log">
				<widget name="logger" position="10,10" size="1180,800" font="Regular;22"/>
			</screen>"""
		else:
			self.skin = """
			<screen name="LogViewerScreen" position="center,110" size="820,520" title="DreamMediaInfo - Debug Log">
				<widget name="logger" position="10,10" size="800,500" font="Regular;16"/>
			</screen>"""

		Screen.__init__(self, session)

		log_content_raw = _("Log file not found: %s") % LOG_PATH

		if os.path.exists(LOG_PATH):
			try:
				with io.open(LOG_PATH, "r", encoding="utf-8", errors='ignore') as f:
					content = f.read()


				all_lines = content.replace('\r\n', '\n').replace('\r', '\n').split('\n')
				log_content_raw = u'\n'.join(all_lines)

			except Exception:
				log_content_raw = _T(_("Error reading log file."))

		self["logger"] = ScrollLabel(_T(log_content_raw))
		self["actions"] = ActionMap(["OkCancelActions", "ColorActions", "WizardActions"],
		{
			"cancel": self.close,
			"red": self.close,
			"up": self["logger"].pageUp,
			"down": self["logger"].pageDown,
		}, -2)

		self["red"] = Label(_T(_("Close")))
		self.onShown.append(self.setWindowTitle)

	def setWindowTitle(self):
		self.setTitle(_T(_("DreamMediaInfo - Debug Log")))

class DreamMediaInfoSetup(Screen, ConfigListScreen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="DreamMediaInfoSetup" position="center,center" size="1920,1080" title="DreamMediaInfo - Settings">
			<eLabel backgroundColor="#41535c" cornerDia="40,top" position="0,0" size="1920,70" zPosition="-1"/>
			<eLabel backgroundColor="#28343b" cornerDia="40,bottom" position="0,70" size="1920,1010" zPosition="-3"/>
			<widget backgroundColor="#41535c" font="Regular;42" foregroundColor="white" position="60,12" render="Label" size="1280,48" source="Title"/>
			<widget backgroundColor="#41535c" font="Regular;40" foregroundColor="white" halign="right" position="1360,14" render="Label" size="500,40" source="global.CurrentTime">
				<convert type="ClockToText">Format:%a %d.%m.  %H:%M</convert>
			</widget>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="20,100" size="1880,880" zPosition="-2"/>
			<widget enableWrapAround="1" name="config" position="40,120" scrollbarMode="showOnDemand" size="1840,730" transparent="1"/>
			<widget backgroundColor="#13191c" font="Regular;32" foregroundColor="#768b94" halign="center" name="db_size_info" noWrap="1" position="center,922" size="1520,40"/>
			<eLabel backgroundColor="#41535c" cornerDia="50" font="Regular;32" foregroundColor="white" halign="center" position="40,910" size="130,50" text="Info" valign="center"/>
			<eLabel backgroundColor="#41535c" cornerDia="50" font="Regular;32" foregroundColor="white" halign="center" position="1750,910" size="130,50" text="menu" valign="center"/>
			<eLabel backgroundColor="green" cornerDia="40,bottom" position="0,1062" size="640,18"/>
			<eLabel backgroundColor="blue" cornerDia="40,bottom" position="1280,1062" size="640,18"/>
			<eLabel backgroundColor="yellow" position="620,1062" size="680,18"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_green" position="0,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_yellow" position="640,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_blue" position="1280,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen name="DreamMediaInfoSetup" position="center,170" size="1200,820" title="DreamMediaInfo - Settings">
			<layout name="Button_Small"/>
			<layout name="Button_Small_name"/>
			<widget enableWrapAround="1" name="config" position="10,90" scrollbarMode="showOnDemand" size="1180,540"/>
			<eLabel backgroundColor="#eeeeee" cornerRadius="60" font="Regular;32" foregroundColor="black" halign="center" position="center,650" size="300,60" text="Information" valign="center"/>
			<widget font="Regular;28" foregroundColor="yellow" halign="center" name="db_size_info" position="center,740" size="1000,70"/>
		</screen>"""
	else:
		skin = """
		<screen name="DreamMediaInfoSetup" position="center,110" size="820,520" title="DreamMediaInfo - Settings">
			<layout name="Button_Small"/>
			<layout name="Button_Small_name"/>
			<widget enableWrapAround="1" name="config" scrollbarMode="showOnDemand" position="10,60" size="800,330"/>
			<eLabel backgroundColor="#eeeeee" cornerRadius="32" font="Regular;22" foregroundColor="black" halign="center" position="center,420" size="200,32" text="Information" valign="center"/>
			<widget font="Regular;18" foregroundColor="yellow" halign="center" name="db_size_info" position="center,470" size="650,50"/>
		</screen>"""

	def _show_message(self, msg, type=MessageBox.TYPE_INFO, callback=None, timeout=None):
		self.session.openWithCallback(callback, MessageBox, _T(msg), type=type, timeout=timeout)

	def __init__(self, session, args=None):
		self.session = session
		Screen.__init__(self, session)

		self.api_langs = config.plugins.dreammediainfo.api_langs
		self.dbpath = config.plugins.dreammediainfo.db_path
		self.ttl = config.plugins.dreammediainfo.ttl_hours
		self.debug = config.plugins.dreammediainfo.debug
		self.enable_tmdb = config.plugins.dreammediainfo.enable_tmdb
		self.enable_tmdb_images = config.plugins.dreammediainfo.enable_tmdb_images
		self.max_db_size_mb = config.plugins.dreammediainfo.max_db_size_mb

		self["db_size_info"] = Label()
		self.setDbSizeText()

		self.list = []
		ConfigListScreen.__init__(self, self.list, session=session, on_change = self.changed)
		self.updateConfigList()

		self["actions"] = ActionMap(
			["OkCancelActions", "ColorActions", "SetupActions", "MenuActions", "EPGSelectActions"],
			{
				"ok": self.keyOk,
				"cancel": self.cancel,
				"red": self.openManager, #self.cancel,
				"green": self.save,
				"yellow": self.show_cleanup_menu,
				"blue": self.show_stats_or_log,
				"info": self.show_db_stats,
				"menu": self.openManager,
			},
			-2
		)

		self["key_red"] = Label(_T(_("Datamanager")))
		self["key_green"] = Label(_T(_("Save")))
		self["key_yellow"] = Label(_T(_("Cache Options")))
		self["key_blue"] = Label(_T(_("Maintenance")))
		self.onShown.append(self.setWindowTitle)

	def openManager(self):
		try:
			self.session.open(dmiDataManagerTMDB)
		except:
			import traceback
			traceback.print_exc()

	def setDbSizeText(self):
		stats = get_db_stats(self.dbpath.value)
		total_entries = "{0:n}".format(stats.get("Media_Cache", 0) + stats.get("Episode_Cache", 0) + stats.get("Match_Cache", 0))
		tmdb_counter = "{0:n}".format(stats.get("TMDB_Counter", 0))
		self.db_size_text = _("DB Size: %s | Image Cache: %s | Total Entries: %s") % (stats.get("Size", "N/A"), stats.get("Image_Folder_Size", "N/A"), total_entries) + " | " + _("TMDB Api-accesses: %s") % tmdb_counter
		self["db_size_info"].setText(self.db_size_text)

	def changed(self):
		pass

	def updateConfigList(self, config_item=None):
		self.list = []
		self.list.extend([
			getConfigListEntry(_("TMDB Configuration")),
			getConfigListEntry(_("Activate TMDB Search"), self.enable_tmdb, _("If enabled, online search for media information will be performed.")),
			getConfigListEntry(_("Activate TMDB Image Cache (Poster/Backdrop/Logo)"), self.enable_tmdb_images, _("If set to 'No', DreamMediaInfo will only load text metadata and ignore all image paths. This saves local storage.")),
			getConfigListEntry(_("API Languages (CSV, e.g. de,en)"), self.api_langs),
			getConfigListEntry(_("Cache & System")),
			getConfigListEntry(_("Cache TTL (Hours)"), self.ttl),
			getConfigListEntry(_("Max. DB-Größe (MB)"), self.max_db_size_mb, _("Löscht die ältesten Einträge, wenn die Datenbank dieses Limit überschreitet. (Wird automatisch beim Start geprüft)")),
			getConfigListEntry(_("DB Path"), self.dbpath),
			getConfigListEntry(_("Debugging")),
			getConfigListEntry(_("Activate Debug Log"), self.debug, _("If enabled, the actual logging must be implemented in the main plugin."))
		])
		self["config"].setList(self.list)

	def setWindowTitle(self):
		self.setTitle(_T(_("DreamMediaInfo - Settings")) + " - v%s" % plugin_version)

	def keyOk(self):
		if self["config"].getCurrent()[1] == self.dbpath:
			return
		ConfigListScreen.keyOK(self)

	def save(self):
		self.saveAll()
		db_path = config.plugins.dreammediainfo.db_path.value
		if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
			recreate_db(db_path)

		if config.plugins.dreammediainfo.enable_tmdb_images.value:
			try:
				if not os.path.exists(DMI_IMAGE_FOLDER):
					os.makedirs(DMI_IMAGE_FOLDER, exist_ok=True)
					os.chmod(DMI_IMAGE_FOLDER, 0o755)
			except Exception as e:
				pass

		self._show_message(_("Settings saved.\nNew values will be applied automatically."), timeout=6)
		self.close()

	def cancel(self):
		self.close()

	def show_cleanup_menu(self):
		path = self.dbpath.value
		if not os.path.exists(path) or os.path.getsize(path) == 0:
			recreate_db(path)

		if not os.path.exists(path):
			self._show_message(_("Database not found:\n%s") % path, timeout=6)
			return

		self.session.openWithCallback(self.show_cleanup_menu_callback, CacheCleanupScreen, path, self.ttl.value)

	def show_cleanup_menu_callback(self, retvalue=None):
		if retvalue:
			self.setDbSizeText()

	def show_stats_or_log(self):
		class StatLogMenu(Screen, ConfigListScreen):
			def __init__(self, session, parent):
				if sz_w >= 2560:
					self.skin = """
					<screen backgroundColor="#ff000000" flags="wfNoBorder" name="StatLogMenu" position="center,center" size="1920,1080" title="Maintenance Menu">
					 	<eLabel backgroundColor="#41535c" cornerDia="40,top" position="0,0" size="1920,70" zPosition="-1"/>
						<eLabel backgroundColor="#28343b" cornerDia="40,bottom" position="0,70" size="1920,1010" zPosition="-3"/>
						<widget backgroundColor="#41535c" font="Regular;42" foregroundColor="white" position="60,12" render="Label" size="1280,48" source="Title"/>
						<widget backgroundColor="#41535c" font="Regular;40" foregroundColor="white" halign="right" position="1360,14" render="Label" size="500,40" source="global.CurrentTime">
							<convert type="ClockToText">Format:%a %d.%m.  %H:%M</convert>
						</widget>
						<eLabel backgroundColor="#13191c" cornerDia="40" position="20,100" size="1880,880" zPosition="-2"/>
						<widget enableWrapAround="1" name="config" position="40,120" scrollbarMode="showOnDemand" size="1840,620" transparent="1"/>
						<ePixmap gradient="#28343b,white,horizontal" position="40,760" size="630,3"/>
						<ePixmap gradient="white,#28343b,horizontal" position="1250,760" size="630,3"/>
						<eLabel backgroundColor="#28343b" cornerDia="90" font="Regular;34" foregroundColor="white" halign="center" position="center,715" size="490,90" text="TMDB Legal Notice" valign="center"/>
						<widget backgroundColor="#13191c" font="Regular;34" foregroundColor="#768b94" halign="center" position="60,840" size="1800,119" name="tmdb_notice" valign="center"/>
						<eLabel backgroundColor="#41535c" cornerDia="60" font="Regular;34" foregroundColor="white" halign="center" position="1740,1000" size="140,60" text="EXIT" valign="center"/>
					</screen>"""
				elif sz_w >= 1920:
					self.skin = """
					<screen name="StatLogMenu" position="center,center" size="1000,450" title="Maintenance Menu">
						<widget enableWrapAround="1" name="config" position="20,10" scrollbarMode="showOnDemand" size="960,360"/>
						<widget font="Regular;26" foregroundColor="yellow" halign="center" name="tmdb_notice" position="20,370" size="960,60" />
					</screen>"""
				else:
					self.skin = """
					<screen name="StatLogMenu" position="center,center" size="620,290" title="Maintenance Menu">
						 <widget enableWrapAround="1" name="config" scrollbarMode="showOnDemand" position="10,5" size="600,210"/>
						 <widget font="Regular;18" foregroundColor="yellow" halign="center" name="tmdb_notice" position="10,240" size="600,45"/>
					</screen>"""

				Screen.__init__(self, session)
				self.stat_action = ConfigSelection(choices=[("stats", "")], default="stats")
				self.log_action = ConfigSelection(choices=[("log", "")], default="log")
				self.backup_action = ConfigSelection(choices=[("backup", "")], default="backup")
				self.restore_action = ConfigSelection(choices=[("restore", "")], default="restore")
				self.compress_action = ConfigSelection(choices=[("compress", "")], default="compress")

				tmdb_text = _("This Plugin uses TMDB and the TMDB API but is not endorsed, certified, or otherwise approved by TMDB.")
				self["tmdb_notice"] = Label(_T(tmdb_text))

				self.list = [
					getConfigListEntry(_("Information")),
					getConfigListEntry(_("Show Database Statistics"), self.stat_action),
					getConfigListEntry(_("Show Debug Log File"), self.log_action),
					getConfigListEntry(_("Manual DB Maintenance")),
					getConfigListEntry(_("Backup Database"), self.backup_action),
					getConfigListEntry(_("Restore Database (Info)"), self.restore_action),
					getConfigListEntry(_("Compress Database"), self.compress_action),
				]

				ConfigListScreen.__init__(self, self.list, session=session)
				self["actions"] = ActionMap(["OkCancelActions"], {"ok": self.execute_action, "cancel": self.close,}, -2)
				self.onShown.append(self.setWindowTitle)

			def setWindowTitle(self):
				self.setTitle(_T(_("Maintenance Menu")))

			def execute_action(self):
				self.close(self["config"].getCurrent()[1].value)

		self.session.openWithCallback(self.StatLogMenuCallback, StatLogMenu, self)

	def StatLogMenuCallback(self, action=None):
		if action == "stats": self.show_db_stats()
		elif action == "log": self.show_debug_log()
		elif action == "backup": self.backup_db()
		elif action == "restore": self.restore_db()
		elif action == "compress": self.compress_db()

	def backup_db(self):
		db_path = self.dbpath.value
		backup_path_default = "/data/dreammediainfo_backup_%s.db" % time.strftime("%Y%m%d_%H%M%S")

		if not os.path.exists(db_path):
			self._show_message(_("Source file not found: %s") % db_path, MessageBox.TYPE_ERROR)
			return

		def perform_backup(result):
			if result:
				try:
					shutil.copyfile(db_path, backup_path_default)
					msg = _("Database successfully backed up to:\n%s") % backup_path_default
					self.session.open(MessageBox, msg, MessageBox.TYPE_INFO, timeout=10)
				except Exception as e:
					msg = _("Error backing up the database:\n%s") % str(e)
					self.session.open(MessageBox, msg, MessageBox.TYPE_ERROR)

		msg = _("Should the database be backed up now?\nDestination: %s") % backup_path_default
		self.session.openWithCallback(perform_backup, MessageBox, msg, MessageBox.TYPE_YESNO)

	def restore_db(self):
		db_path = self.dbpath.value
		msg = _("Restore Information:\n\nTo manually restore the database, copy the backup file (e.g., dreammediainfo_backup_*.db) to:\n\n%s\n\nand rename it to 'dreammediainfo.db' (or the value under 'DB Path').\n\nNote: The destination folder must exist.") % os.path.dirname(db_path)
		self._show_message(msg, timeout=15)

	def compress_db(self):
		size_before = os.path.getsize(self.dbpath.value) if os.path.exists(self.dbpath.value) else 0
		compress_db(self.dbpath.value)
		size_after = os.path.getsize(self.dbpath.value) if os.path.exists(self.dbpath.value) else 0
		self.setDbSizeText()
		msg = _("Database was compressed\n(before: %s, after: %s)") % (getSizeText(size_before), getSizeText(size_after))
		self._show_message(msg, timeout=15)

	def show_db_stats(self):
		stats = get_db_stats(self.dbpath.value)
		msg = _("Database Statistics (%s):\n\n") % os.path.basename(self.dbpath.value)

		if "Media_Cache" in stats:
			msg += _("Total DB Size: %s\n") % stats.get("Size", "N/A")
			msg += _("---------------------------------------------\n")
			msg += _("Movie/Series Details (media_cache): %s entries\n") % "{0:n}".format(stats.get("Media_Cache", 0))
			msg += _("Season JSON Data (episode_cache): %s entries\n") % "{0:n}".format(stats.get("Episode_Cache", 0))
			msg += _("EPG Episode Matches (match_cache): %s entries\n") % "{0:n}".format(stats.get("Match_Cache", 0))

			msg += _("\nImage Folder Size: %s\n") % stats.get("Image_Folder_Size", "N/A")
			msg += _("------------------------------------------------\n")
			msg += _("Poster Files: %s\n") % "{0:n}".format(stats.get("Poster_Count", 0))
			msg += _("Backdrop Files: %s\n") % "{0:n}".format(stats.get("Backdrop_Count", 0))
			msg += _("Logo Files: %s\n") % "{0:n}".format(stats.get("Logo_Count", 0))

			tmdb_counter = "{0:n}".format(stats.get("TMDB_Counter", -1))
			msg += _("\n\nTMDB API-accesses (today): %s\n") % tmdb_counter if stats.get("TMDB_Counter", -1) >= 0 else _("TMDB API-accesses (today): error on retrieving.\n")
			msg += _("------------------------------------------------")
		else:
			msg += _("The database is empty or damaged.")

		try:
			self.session.open(MessageBox, _T(msg), MessageBox.TYPE_INFO, timeout=15)
		except Exception as e:
			self.session.open(MessageBox, _("Error displaying statistics:\n%s") % str(e), MessageBox.TYPE_ERROR, timeout=6)

	def show_debug_log(self):
		if not config.plugins.dreammediainfo.debug.value:
			msg = _("The Debug Log option is currently DISABLED in the settings.")
			msg += _("\n\nNote: The actual logging logic must be implemented in the main DreamMediaInfo Converter file.")
			self._show_message(msg, MessageBox.TYPE_WARNING, timeout=8)

		self.session.open(LogViewerScreen)

g_cleanup_timer = None
g_cleanup_timer_conn = None

def main(session, **kwargs):
	try:
		session.open(DreamMediaInfoSetup)
	except Exception as e:
		if session:
			try:
				import traceback
				msg = _("Kritischer Fehler beim Start des DreamMediaInfo Setups:\n%s") % str(e)
				session.open(MessageBox, _T(msg), MessageBox.TYPE_ERROR)
			except Exception:
				pass

def eventInfo(session, event=None, service=None, *args, **kwargs):
	try:
		if not event:
			s = session.nav.getCurrentService()
			if s:
				info = s.info()
				event = info.getEvent(0)
				sref = session.nav.getCurrentlyPlayingServiceReference()
				info = eServiceCenter.getInstance().info(sref)
				if not event:
					event = info.getEvent(sref)

		if event:
			title, short, desc, dur = _event_data(event)
			ident = (title or "") + (short or "")[:60] + (desc or "")[:60]
			from Components.Converter.DreamMediaInfo import DreamMediaInfo
			data = {}
			db_key = None

			if ident in DreamMediaInfo._event_data_map:
				data = DreamMediaInfo._event_data_map[ident][1]
				db_key = data.get("db_key", None)
			session.open(dmiDataManagerTMDB, db_key=db_key)
		else:
			session.open(dmiDataManagerTMDB)

	except:
		import traceback, sys
		traceback.print_exc()

def resetEventDataMap(session, event=None, service=None, *args, **kwargs):
	try:
		if event:
			title, short, desc, dur = _event_data(event)
			ident = (title or "") + (short or "")[:60] + (desc or "")[:60]
			from Components.Converter.DreamMediaInfo import DreamMediaInfo
			if ident in DreamMediaInfo._event_data_map:
				del DreamMediaInfo._event_data_map[ident]
				for inst in DreamMediaInfo.instances:
					if ident == inst._last_ident:
						inst._last_ident = ""
						inst._text = ""
						inst.changed((inst.CHANGED_ALL,))

	except:
		import traceback, sys
		traceback.print_exc()

def eventInfoSearch(session, event=None, service=None, *args, **kwargs):
	try:
		if not event:
			s = session.nav.getCurrentService()
			if s:
				info = s.info()
				event = info.getEvent(0)
				sref = session.nav.getCurrentlyPlayingServiceReference()
				info = eServiceCenter.getInstance().info(sref)
				if not event:
					event = info.getEvent(sref)

		if event:
			title, short, desc, dur = _event_data(event)
			is_series, title_clean, series_title_part, episode_subtitle, year = _get_search_heuristics(title, short, desc, dur)
			session.open(dmiTMDBsearch, title, False, event, year, "tv" if is_series else "movie", None)

	except:
		import traceback, sys
		traceback.print_exc()

def Plugins(**kwargs):
	global g_cleanup_timer
	global g_cleanup_timer_conn

	try:
		dmi_api._ensure_db_at(config.plugins.dreammediainfo.db_path.value)
	except:
		import traceback
		traceback.print_exc()

	if g_cleanup_timer is None:
		try:
			do_auto_cleanup_on_startup()

			g_cleanup_timer = eTimer()
			g_cleanup_timer_conn = g_cleanup_timer.callback.append(do_auto_cleanup_on_startup)

			SIX_HOURS_MS = 21600000
			g_cleanup_timer.start(SIX_HOURS_MS)

		except Exception:
			pass

	return [
		PluginDescriptor(name="DreamMediaInfo", description=_("Settings for DreamMediaInfo Converter"), where=PluginDescriptor.WHERE_PLUGINMENU, icon="dreammediainfo.svg", fnc=main),

		PluginDescriptor(name="DMI DataManager (TMDB)", description="DMI DataManager", where=[PluginDescriptor.WHERE_EVENTINFO,PluginDescriptor.WHERE_EPG_SELECTION_SINGLE_BLUE,PluginDescriptor.WHERE_EVENTVIEW,PluginDescriptor.WHERE_CHANNEL_SELECTION_RED], icon = "dreammediainfo.svg", fnc = eventInfo, needsRestart = False),

		PluginDescriptor(name=_("DMI reset current epg-entry-data"), description="DMI", where=[PluginDescriptor.WHERE_EPG_SELECTION_SINGLE_BLUE,PluginDescriptor.WHERE_EVENTVIEW], icon = "dreammediainfo.svg", fnc = resetEventDataMap, needsRestart = False),

		PluginDescriptor(name="DMI Suche (TMDB)", description="DMI Suche TMDB", where=[PluginDescriptor.WHERE_EVENTINFO,PluginDescriptor.WHERE_EPG_SELECTION_SINGLE_BLUE,PluginDescriptor.WHERE_EVENTVIEW,PluginDescriptor.WHERE_CHANNEL_SELECTION_RED], icon = "dreammediainfo.svg", fnc = eventInfoSearch, needsRestart = False),
	]
