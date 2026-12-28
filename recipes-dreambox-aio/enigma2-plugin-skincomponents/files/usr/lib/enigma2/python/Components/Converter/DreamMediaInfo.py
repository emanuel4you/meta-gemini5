# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.
#
# =================================================================
# format for Multi-Type
# <convert type="DreamMediaInfo">Multi,{%r } {| Jahr: %y} {| %se} {| FSK %f} {| %g}</convert>
# <convert type="DreamMediaInfo">sr</convert>
# Text between {} will be written only if value is not empty
# Text before { or after } will written every time
#
# '%n' = Title
# '%g' = Genre
# '%se' = SeasonEpisode
# '%e' = Episodetitle (Event-ShortDescription as fallback)
# '%r' = Rating
# '%f' = FSK
# '%t' = Typ (Serie/Movie)
# '%c' = Cast
# '%o' = Overview
# '%y' = Year
# 'sr' = Rating-Star
# '%P' = Poster Path Suffix
# '%B' = Backdrop Path Suffix
# '%L' = Logo Path Suffix
# '%PC' = Poster or Picon (displays the cover art; if no cover art is available, the channel picon is displayed)
# '%PB' = Backdrop or Picon (displays the backdrop; if no backdrop is available, the channel picon is displayed)
# ==================================================================

from Components.Converter.Converter import Converter
from Components.Element import cached
from Components.config import config
from Tools.BoundFunction import boundFunction
from ServiceReference import ServiceReference
from enigma import eTimer, eServiceReference, eServiceCenter, iServiceInformation, iPlayableServicePtr
import re, time, threading, json
from os import path as os_path
import sqlite3

from Plugins.Extensions.DreamMediaInfo.dmi_api import _norm, _short, _extract_se_from_text, _db_get, _db_get_select, _db_get_match, _db_get_season_data, _db_get_tv_variants, _tv_key_variants, TMDBApiHelper, IGNORED_TITLES

TIMER_INTERVAL_MS = 250
CLEANUP_INTERVAL_MINUTES = 60
DEBOUNCE_DELAY_MS = 400

jsonLinksData = None

def isTmdbTitleInJson(contentTitle=""):
	jsonLinks = getJsonLinksData()
	for link in jsonLinks:
		if link['content_title'] == contentTitle:
			return True
			break
	return None

def resetJsonLinksData():
	global jsonLinksData
	jsonLinksData = None

def getJsonLinksData(getJsonFilename=False):
	global jsonLinksData

	if jsonLinksData is None:
		jsonLinksData = []
		jsonFilename = ""
		jsonFile_org = "/usr/lib/enigma2/python/Plugins/Extensions/DreamMediaInfo/dmi_default_title_links.json"
		jsonFile_user = "/etc/enigma2/dmi_default_title_links.json"
		if os_path.exists(jsonFile_user):
			jsonFilename = jsonFile_user
		elif os_path.exists(jsonFile_org):
			jsonFilename = jsonFile_org
		if jsonFilename:
			jsonData = open(jsonFilename).read()
			try:
				jsonLinksData = json.loads(jsonData)
			except:
				import traceback, sys
				traceback.print_exc()
				from API import session
				exc_type, exc_value, exc_traceback = sys.exc_info()
				error_txt = "\n".join(traceback.format_exception_only(exc_type, exc_value))
				msgtxt = "Fehler beim Laden der 'dmi_default_title_links.json'!\n\nError:\n%s" % error_txt
				session.open(MessageBox,msgtxt,MessageBox.TYPE_ERROR, timeout=15, title="DreamMediaInfo")

	if getJsonFilename:
		jsonFilename = ""
		jsonFile_org = "/usr/lib/enigma2/python/Plugins/Extensions/DreamMediaInfo/dmi_default_title_links.json"
		jsonFile_user = "/etc/enigma2/dmi_default_title_links.json"
		if os_path.exists(jsonFile_user):
			jsonFilename = jsonFile_user
		elif os_path.exists(jsonFile_org):
			jsonFilename = jsonFile_org
		return (jsonLinksData, jsonFilename)
	return jsonLinksData

def _get_link_title(ev_name=None):

	jsonLinks = getJsonLinksData()
	for link in jsonLinks:
		if link['compare_type'] == "complete":
			if link['epg_title'] == ev_name:
				return str(link['content_title'])
		elif link['compare_type'] == "startswith":
			if ev_name.startswith(link['epg_title']):
				return str(link['content_title'])
		elif link['compare_type'] == "startswithreplace":
			if ev_name.startswith(link['epg_title']) and ev_name != link['epg_title']:
				return str(ev_name.replace(link['epg_title'],link['content_title']))
		elif link['compare_type'] == "regex":
			regexString = str(link['epg_title'])
			if re.search(regexString , str(ev_name), re.IGNORECASE):
				return str(link['content_title'])

	data = _db_get_select(config.plugins.dreammediainfo.db_path.value, 'SELECT tmdb_title FROM epg_to_tmdb WHERE epg_title = ? LIMIT 1', (ev_name,))
	if data is not None:
		(ev_name,) = data

	return ev_name

def _clean_event_name(ev_name=None):
	if not ev_name:
		return ""

	clean_name = ev_name.strip()

	clean_name = clean_name.replace("\xc2\xa0"," ") # replace special ' '
	clean_name = clean_name.replace("\xe2\x80\x93","-") # replace special '-'
	clean_name = clean_name.replace("\xe2\x80\x94","-") # replace special '-'
	clean_name = clean_name.replace("—", "-")
	clean_name = clean_name.replace("\xe2\x80\xa6","") # replace special '...'
	clean_name = clean_name.replace("\xe2\x80\x8b","") # replace special ''

	clean_name = re.sub('\:\ ', ' - ', clean_name)
	clean_name = re.sub('\–\ ', ' - ', clean_name)
	clean_name = re.sub('\ \(\d+\/\d+\)$', '', clean_name)
	clean_name = re.sub('\ \(S\d+\/E\d+\)$', '', clean_name)
	clean_name = re.sub('\ \(1\)', ' 1 ', clean_name)
	clean_name = re.sub('\ \(2\)', ' 2 ', clean_name)
	clean_name = re.sub('\ \(3\)', ' 3 ', clean_name)
	clean_name = re.sub('\ \(\d+\)$', '', clean_name)
	clean_name = re.sub('\ \(Wh\.\)$', '', clean_name)
	clean_name = re.sub('\!+$', '', clean_name)
	clean_name = re.sub('\(Extended Directors Cut\)$', '', clean_name)
	clean_name = re.sub('\(Uncut\)$', '', clean_name)

	SUFFIXES_REGEX = r'(?:Director\'s\ Cut|Extended Director\'s Cut|Extended Cut|Extended\ Version|XXL-Version|Uncut\ Cut|Uncut Version)'
	clean_name = re.sub(r'\ \(' + SUFFIXES_REGEX + r'\)$', '', clean_name, flags=re.IGNORECASE)
	clean_name = re.sub(r'\ \[' + SUFFIXES_REGEX + r'\]$', '', clean_name, flags=re.IGNORECASE)
	clean_name = re.sub(r'\ ' + SUFFIXES_REGEX + r'$', '', clean_name, flags=re.IGNORECASE)

	clean_name = clean_name.replace(' ^`^s', '').replace(' ^`^y','')
	clean_name = re.sub('\Teil\d+$', '', clean_name)
	clean_name = re.sub('\Folge\d+$', '', clean_name)

	clean_name = re.sub('\ \-\ \d+\ SEK$', '', clean_name)
	clean_name = re.sub('^Preview\d+\ \-\ ', '', clean_name)
	clean_name = re.sub('^Preview\ \-\ ', '', clean_name)

	if clean_name == "Instinct - Auf Mörderjagd":
		clean_name = "Instinct"

	return clean_name.strip()

def _event_data(ev=None):
	if not ev:
		return "", "", "", 0
	try:
		ev_name = ev.getEventName()
		ev_short = ev.getShortDescription() or ""
		ev_desc = ev.getExtendedDescription() or ""

		fs_patterns = ["Gesamt:", "Verwendet:", "Frei:", "Bytes", "/media/"]

		if any(p in ev_short or p in ev_desc for p in fs_patterns):
			if "/media/" in ev_desc and ev_desc.endswith(".ts"):
				pass
			else:
				return "", "", "", 0

		ev_name_clean = _clean_event_name(ev_name)

		ev_desc = ev_desc.replace("\xe2\x80\x93", "-")
		ev_desc = ev_desc.replace("\xe2\x80\x94", "-")
		ev_desc = ev_desc.replace("—", "-")
		ev_desc = re.sub(r'([sS]\d{1,2})\s+([eE]\d{1,3})', r'\1\2', ev_desc)
		
		ev_duration = ev.getDuration()
		if ev_duration  < 3600:
			if ev_name_clean.endswith((" 1", " 2", " 3")) and ev_name.endswith((" (1)"," (2)"," (3)")):
				ev_name_clean = re.sub(' 1$', '', ev_name_clean)
				ev_name_clean = re.sub(' 2$', '', ev_name_clean)
				ev_name_clean = re.sub(' 3$', '', ev_name_clean)

		return ev_name_clean or "", ev_short, ev_desc, ev_duration or 0
	except Exception:
		return "", "", "", 0

def _get_search_heuristics(title, short, desc, dur):
	is_series = (dur and dur < 4800) or any(w in (title + short) for w in ("Staffel", "Folge", "Episode", "Serie"))

	movie_keywords = ("Spielfilm", "Film", "Kinofilm")
	is_explicit_movie = any(w.lower() in (title.lower() + short.lower()) for w in movie_keywords)

	series_keywords = ("Staffel", "Folge", "Episode", "Serie")
	is_explicit_series = any(w in (title + short) for w in series_keywords)

	if is_explicit_movie and not is_explicit_series:
		is_series = False

	if not is_series and dur and dur >= 5000:
		if any(s in title for s in ("Nord bei Nordwest", "Tatort", "Polizeiruf 110", "Ein Fall für zwei", "Hubert und", "Wilsberg", "München Mord", "Der Trödeltrupp - Das Geld liegt im Keller")):
			is_series = True

	episode_subtitle = ""
	title_clean = re.sub(r"([sS]\d{1,2}[eE]\d{1,3}|\d{1,2}[xX]\d{1,3})", "", title).strip()

	series_title_part = ""

	parts = re.split(r" - |[\/]", title_clean, 1)

	if len(parts) > 1 and len(parts[0].strip()) > 3:
		series_title_part = parts[0].strip()
		subtitle_part = parts[1].strip()

		if is_series:
			if series_title_part.lower() != title_clean.lower():
				episode_subtitle = subtitle_part
			else:
				episode_subtitle = subtitle_part
		else:
			episode_subtitle = subtitle_part

	try:
		title_clean = _get_link_title(title_clean)
	except:
		import traceback
		traceback.print_exc()

	if not title_clean:
		title_clean = title

	year = None
	eventDesc = str(short or "")
	yearValues = re.findall(' \d{4}|\d{4}\.|\d{4} ', eventDesc)
	if len(yearValues) > 0:
		year = yearValues[-1].strip()
	if not year:
		eventDesc = str(desc or "")
		eventDesc = eventDesc.replace("\xc2\x8a","\n") # replace special line break
		yearValues = re.findall(' \d{4}$| \d{4}\.|\n\d{4}\.| \d{4}\n', eventDesc)
		if len(yearValues) > 0:
			year = yearValues[-1].strip(".").strip()

	if title_clean.lower() == "macgyver":
		if year and int(year) > 2010: year = "2016"
		if not year or (year and int(year) < 2010): year = "1985"

	return is_series, title_clean, series_title_part, episode_subtitle, year


class DreamMediaInfo(Converter):

	_event_data_map = {}
	instances = []
	_cleanup_timer = None
	_static_lock = threading.Lock()
	_active_workers = {}


	def __init__(self, type):
		Converter.__init__(self, type)
		self.raw = type or ""
		self.format_mode = self.raw.lower().startswith("multi,")
		self.format_str = self.raw[6:].strip() if self.format_mode else ""
		self._text = ""
		self.t = None
		self.threadEvent = None
		self.helper = TMDBApiHelper()

		DreamMediaInfo.instances.append(self)
		self._last_ident = ""

		self._shared_lock = DreamMediaInfo._static_lock
		self._shared_queue = []
		self._shared_timer = eTimer()
		self._shared_timer_conn = self._shared_timer.callback.append(self._flush_shared_queue)
		self.updateTimer = eTimer()
		self._suspended = False

		if DreamMediaInfo._cleanup_timer is None:
			DreamMediaInfo._start_cleanup_timer()

	@classmethod
	def _start_cleanup_timer(cls):
		interval_ms = CLEANUP_INTERVAL_MINUTES * 60 * 1000
		cls._cleanup_timer = eTimer()
		cls._cleanup_timer_conn = cls._cleanup_timer.callback.append(cls._cleanup_event_data_map)
		cls._cleanup_timer.start(interval_ms)

	@classmethod
	def _cleanup_event_data_map(cls):
		current_time = time.time()
		try:
			ttl_seconds = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
		except Exception:
			ttl_seconds = 48 * 3600

		if ttl_seconds <= 0:
			return

		with cls._static_lock:
			idents_to_delete = []
			for ident, data_tuple in list(cls._event_data_map.items()):
				try:
					ts = data_tuple[0]
					if current_time - ts > ttl_seconds:
						idents_to_delete.append(ident)
				except Exception:
					idents_to_delete.append(ident)

			for ident in idents_to_delete:
				del cls._event_data_map[ident]

	def _flush_shared_queue(self, **kwargs):
		try:
			with self._shared_lock:
				if not self._shared_queue:
					return

				jobs = list(self._shared_queue)
				self._shared_queue[:] = []
		except Exception:
			return

		for conv, txt, ident in jobs:
			try:
				if isinstance(txt, str):
					safe_txt = txt.encode("utf-8", "ignore")
				elif isinstance(txt, str):
					safe_txt = txt
				else:
					safe_txt = str(txt)
				if safe_txt is None:
					safe_txt = ""
				try:
					conv._text = safe_txt
					conv.changed((conv.CHANGED_ALL,))

					for inst in DreamMediaInfo.instances:
						if inst != conv and ident == inst._last_ident:
							inst.changed((inst.CHANGED_ALL,))
				except Exception:
					pass

				DreamMediaInfo._event_data_map[ident][1]["reload_time"]=0

			except Exception:
				pass

	def doSuspend(self, suspended):
		if getattr(self, "_in_suspend", False):
			return
		self._in_suspend = True
		try:
			Converter.doSuspend(self, suspended)
		except Exception:
			pass
		self._in_suspend = False
		self._suspended = suspended
		if suspended:
			self._shared_timer.stop()
		else:
			self._last_ident = None
			self._shared_timer.start(TIMER_INTERVAL_MS)
			self.changed((self.CHANGED_ALL,))

	def _render_block(self, block, vals):
		placeholders = re.findall(r"%([a-zA-Z]{1,2})", block)
		has_value = False
		out = block

		for k in placeholders:
			v = vals.get(k, "")

			if k == "n":
				v = vals.get("epg_title", "")

			elif k == "e":
				v_ep_title = vals.get("e", "")
				if v_ep_title:
					v = v_ep_title
				elif vals.get("is_series") or (vals.get("epg_short", "") and not config.plugins.dreammediainfo.enable_tmdb.value):
					epg_title = vals.get("epg_title", "")
					epg_short = vals.get("epg_short", "")

					epg_short_lines = epg_short.strip().split("\n")
					epg_short_first_line = epg_short_lines[0].strip() if epg_short_lines else ""

					if epg_short_first_line.lower() != epg_title.strip().lower():
						v = epg_short.strip()
					else:
						other_lines = epg_short_lines[1:]

						if other_lines:
							v = "\n".join(other_lines).strip()
						else:
							v = ""
				else:
					v = ""

			elif k == "r":
				try:
					v = "%.1f" % float(v) if v and float(v) > 0 else ""
				except Exception:
					v = ""

			elif k == "y":
				is_series = vals.get("is_series", False)
				if is_series:
					v = ""
				else:
					v = str(v)[:4] if str(v) else ""

			elif k == "f":
				try:
					f_val = float(v) if v else 0.0
					v = str(int(f_val)) if f_val > 0.0 else ""
				except Exception:
					v = ""

			elif k == "o":
				v = _short(v)

			elif k in ("P", "B", "L"):
				if config.plugins.dreammediainfo.enable_tmdb_images.value:
					v = vals.get(k, "")
				else:
					v = ""

			elif k in ("PC", "PB"):
				v = ""
				if config.plugins.dreammediainfo.enable_tmdb_images.value:
					image_type = {"PC": "P", "PB": "B"}.get(k)
					v = vals.get(image_type, "")
				if not v or v == "None":
					picon_sref = self._get_picon_sref()
					v = ("PICON:" + picon_sref) if picon_sref else ""

			if v and str(v).strip() not in ("0", "0.0", "-", "None", ""):
				has_value = True
			out = out.replace("%%%s" % k, v)

		return out.strip() if has_value else ""

	def _apply(self, fmt, vals):
		res = u""
		i = 0
		while i < len(fmt):
			if fmt[i] == "{":
				e = fmt.find("}", i)
				if e == -1:
					break
				block = fmt[i + 1:e]
				r = self._render_block(block, vals)
				if r:
					res += r
				i = e + 1
			else:
				res += fmt[i]
				i += 1
		return re.sub(r"\s{2,}", " ", res).strip()

	def _determine_final_cast(self, info, is_series, tv_id, se, lang_list):
		global_cast = ", ".join([c.get("name") for c in info.get("cast", [])])
		season_cast_string = ""

		if is_series and tv_id and se and re.match(r"^S(\d{2})", se):
			s_num_match = re.match(r"^S(\d{2})", se)
			if s_num_match:
				s_num = int(s_num_match.group(1))

				for lang in lang_list:
					ck_season_data = "%s|%d|%s" % (tv_id, s_num, lang)

					season_data, _ = _db_get_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data)

					if season_data and season_data.get("season_cast_string"):
						season_cast_string = season_data["season_cast_string"]
						break

		if season_cast_string:
			return season_cast_string
		elif not is_series:
			return global_cast
		return ""

	def _fetch_info(self, threadEvent, title, short, desc, dur, ident):
		se_check_completed = False

		if not title:
			with self._shared_lock:
				if ident in DreamMediaInfo._active_workers:
					del DreamMediaInfo._active_workers[ident]
			return ""

		try:
			is_series, title_clean, series_title_part, episode_subtitle, year = _get_search_heuristics(title, short, desc, dur)
			se_extracted = _extract_se_from_text((short.strip().split("\n")[0] or desc or "").strip())
			info = self.helper.query_db(title_clean, is_series, short, desc, year=year)

			tmdb_search_enabled = config.plugins.dreammediainfo.enable_tmdb.value
			db_key = ("%s_tv" if is_series else "%s_movie") % title_clean.lower()
			
			if ident in DreamMediaInfo._event_data_map:
				event_vals = DreamMediaInfo._event_data_map[ident][1]
				key = event_vals.get("db_key", "")
				if key:
					info, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
					if info:
						db_key = key
						is_series = event_vals.get("is_series", False)

			if not info and not is_series:
				key = "%s_tv" % title_clean.lower()
				info, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
				if info:
					is_series = True
					db_key = key
			
			if not info and series_title_part:
				own_info, own_key = self.helper.find_own_tv_entry(title_clean, tmdb_search_enabled and title.lower().strip() not in IGNORED_TITLES, short, desc, year_hint=year, duration_minutes=dur/60)
				if own_info:
					info = own_info
					db_key = own_key
					is_series = True

			if not info and series_title_part:
				if is_series:
					key = "%s_tv" % series_title_part.lower()
					db_key = key
					info, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
				else:
					key = ("%s_tv") % series_title_part.lower()
					db_key = key
					info, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
					if info: is_series = True

			if not info and tmdb_search_enabled and title.lower().strip() not in IGNORED_TITLES:
				info = self.helper.fetch_tmdb_and_store(title_clean, is_series, short, desc, year_hint=year, duration_minutes=dur/60)
				if not info and is_series and series_title_part and series_title_part.lower().strip() not in IGNORED_TITLES:
					info = self.helper.fetch_tmdb_and_store(series_title_part, is_series, short, desc, year_hint=year, duration_minutes=dur/60)

			elif not info and not tmdb_search_enabled:
				pass

			if info or not tmdb_search_enabled:
				se_check_completed = True

			overview = info and info.get("overview", "") or ""
			self.se = ""
			lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")
			ep_title = ""
			ep_cast = ""
			last_season_data = None

			poster_path = info.get("poster_path", "") if info else ""
			backdrop_path = info.get("backdrop_path", "") if info else ""
			logo_path = info.get("logo_path", "") if info else ""

			if not info and is_series and series_title_part:
				db_key = "%s_tv" % series_title_part.lower()
			elif info:
				db_key = info.get("db_key", db_key)

			if info:
				epg_short_for_match = short
				epg_desc_for_match = desc
				alternative_episode_name = episode_subtitle

				if is_series and info.get("_type","") == "movie":
					is_series = False
				elif not is_series and info.get("_type","") == "tv":
					is_series = True

				tv_id = info.get("id")

				if se_extracted:
					self.se = se_extracted

				if se_extracted and is_series or (is_series and info.get("number_of_seasons", 0)):
					if title and title.lower().strip() in IGNORED_TITLES:
						pass
					else:
						if tv_id:
							self.se, ep_title, ep_cast = self.helper.find_episode(
								info.get("id"),
								epg_short_for_match,
								epg_desc_for_match,
								info.get("number_of_seasons", 0),
								threadEvent,
								alternative_name=alternative_episode_name
							)

				se_check_completed = True

				if self.se and re.match(r"^S\d{2}$", self.se) and is_series and info.get("id"):
					s_num = int(self.se[1:])
					last_season_data = self.helper.get_last_season_data(tv_id, lang_list)
					if last_season_data and last_season_data.get("episodes"):
						first_ep = last_season_data["episodes"][0]
						self.se = "S%02dE%02d" % (s_num, first_ep.get("episode_number", 1))
						ep_title = first_ep.get("name", "Staffel %d" % s_num)
						overview = first_ep.get("overview", overview)
					else:
						self.se = ""

				if not ep_title and self.se and is_series and info.get("id"):
					if not last_season_data:
						ep_title = self.helper._get_episode_title_from_se(info["id"], self.se, lang_list)

				if not ep_cast:
					ep_cast = self._determine_final_cast(info, is_series, tv_id, self.se, lang_list)

				genres = ", ".join([g.get("name") for g in info.get("genres", [])])
				try:
					rating = "%.1f" % float(info.get("vote_average", 0) or 0)
				except Exception:
					rating = ""
				overview = _short(overview)
				year = (info.get("release_date") or info.get("first_air_date") or "")[:4]
				fskv = info.get("fsk", "")

				event_vals = {
					"id": tv_id or "",
					"n": info.get("name") or info.get("title") or "",
					"o": overview,
					"r": rating,
					"y": year,
					"g": genres,
					"c": ep_cast,
					"f": fskv,
					"t": "Series" if is_series else "Movie",
					"se": self.se,
					"e": ep_title,
					"epg_short": short,
					"epg_title": title,
					"is_series": is_series,
					"se_checked": se_check_completed,
					"db_key": db_key,
					"P": poster_path,
					"B": backdrop_path,
					"L": logo_path,
					"reload_time": time.time(),
				}
			else:
				event_vals = {
					"id": "",
					"n": "",
					"o": _short(desc),
					"r": "",
					"y": year or "",
					"g": "",
					"c": "",
					"f": "",
					"t": "Series" if is_series else "Movie",
					"se": "",
					"e": "",
					"epg_short": short,
					"epg_title": title,
					"is_series": is_series,
					"se_checked": se_check_completed,
					"db_key": db_key,
					"P": "",
					"B": "",
					"L": "",
					"reload_time": time.time(),
				}

			with self._shared_lock:
				DreamMediaInfo._event_data_map[ident] = (time.time(), event_vals)
				if ident in DreamMediaInfo._active_workers:
					del DreamMediaInfo._active_workers[ident]

			return self.getTextValue(ident)

		except Exception:
			event_vals = {
				"id": "",
				"n": "",
				"t": "Series" if is_series else "Movie",
				"epg_title": title,
				"is_series": is_series,
				"se_checked": False,
				"db_key": db_key,
				"P": "", "B": "", "L": "",
				"reload_time": time.time(),
			}

			with self._shared_lock:
				DreamMediaInfo._event_data_map[ident] = (time.time(), event_vals)
				if ident in DreamMediaInfo._active_workers:
					del DreamMediaInfo._active_workers[ident]

			return self.getTextValue(ident)

	def updateText(self, ident, title, short, desc, dur):
		with self._shared_lock:
			if ident in DreamMediaInfo._active_workers:
				return
			DreamMediaInfo._active_workers[ident] = time.time()

		if self.threadEvent and self.t and self.t.is_alive() and not self.threadEvent.is_set():
			self.threadEvent.set()

		def worker_thread(threadEvent, title, short, desc, dur):
			try:
				txt = self._fetch_info(threadEvent, title, short, desc, dur, ident)
				with self._shared_lock:
					self._shared_queue.append((self, txt, ident))
			except Exception:
				pass

		self.threadEvent = threading.Event()
		self.t = threading.Thread(target=worker_thread, name="DMIWorker", args=(self.threadEvent, title, short, desc, dur))
		self.t.setDaemon(True)
		self.t.start()

	def _render_from_db(self, title, short, desc, dur, ident):
		self.se = ""
		if not title:
			return None

		is_series, title_clean, series_title_part, episode_subtitle, year = _get_search_heuristics(title, short, desc, dur)

		if not title_clean:
			title_clean = title

		primary_key = ("%s_tv" if is_series else "%s_movie") % title_clean.lower()

		if primary_key.endswith("_movie") and year:
			primary_key = "%s_%s_movie" % (title_clean.lower(), year)

		if title_clean.lower() == "macgyver" and year:
			primary_key = "%s_%s_tv" % (title_clean.lower(), year)

		db_key = key = primary_key

		entry, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)

		if not entry and not is_series:
			db_key = "%s_movie" % title_clean.lower()
			entry, ts = _db_get(config.plugins.dreammediainfo.db_path.value, db_key)

		if not entry and series_title_part:
			own_entry, own_ts, own_key = _db_get_tv_variants(config.plugins.dreammediainfo.db_path.value, title_clean)
			if own_entry:
				entry, ts = own_entry, own_ts
				db_key = own_key
				is_series = True

		if not entry and series_title_part:
			if is_series:
				key = "%s_tv" % series_title_part.lower()
				db_key = key
				entry, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
			else:
				key = ("%s_tv") % series_title_part.lower()
				db_key = key
				entry, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
				if entry: is_series = True

		if not entry and not is_series:
			key = "%s_tv" % title_clean.lower()
			entry, ts = _db_get(config.plugins.dreammediainfo.db_path.value, key)
			if entry:
				db_key = key
				is_series = True

		ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
		if ts and (time.time() - ts) >= ttl:
			return None

		info = entry if isinstance(entry, dict) else {}
		if not info:
			return None

		epg_short_for_match = short
		epg_desc_for_match = desc

		se_extracted = _extract_se_from_text((epg_short_for_match.strip().split("\n")[0] or desc or "").strip())

		if se_extracted:
			self.se = se_extracted
		elif is_series:
			tv_id = info.get("id")
			if tv_id:
				raw = (epg_short_for_match.strip().split("\n")[0] or epg_desc_for_match or "").strip()
				if raw:
					text = _norm(raw)
					ck_match = "%s|%s" % (tv_id, text[:120])
					se_cached_match, ts_match = _db_get_match(config.plugins.dreammediainfo.db_path.value, ck_match)

					if not se_cached_match and episode_subtitle:
						ck_match = "%s|%s" % (tv_id, _norm(episode_subtitle)[:120])
						se_cached_match, ts_match = _db_get_match(config.plugins.dreammediainfo.db_path.value, ck_match)

					ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
					if se_cached_match and (time.time() - ts_match) < ttl:
						self.se = se_cached_match
					else:
						pass

		ep_title = ""
		ep_cast = ""
		tv_id = info.get("id")
		lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")
		if not ep_title and self.se and is_series and info.get("id"):
			ep_title = self.helper._get_episode_title_from_se(info["id"], self.se, lang_list)

		if not ep_cast:
			ep_cast = self._determine_final_cast(info, is_series, tv_id, self.se, lang_list)

		genres = ", ".join([g.get("name") for g in info.get("genres", [])])
		try:
			rating = "%.1f" % float(info.get("vote_average", 0) or 0)
		except Exception:
			rating = ""
		overview = _short(info.get("overview", ""))
		year_db = (info.get("release_date") or info.get("first_air_date") or "")[:4]

		fskv = info.get("fsk", "")

		poster_path = info.get("poster_path", "")
		backdrop_path = info.get("backdrop_path", "")
		logo_path = info.get("logo_path", "")

		event_vals = {
			"id": tv_id or "",
			"n": info.get("name") or info.get("title") or "",
			"o": overview,
			"r": rating,
			"y": year_db,
			"g": genres,
			"c": ep_cast,
			"f": fskv,
			"t": "Series" if is_series else "Movie",
			"se": self.se,
			"e": ep_title,
			"epg_short": short,
			"epg_title": title,
			"is_series": is_series,
			"db_key": db_key,
			"P": poster_path,
			"B": backdrop_path,
			"L": logo_path,
			"reload_time": time.time(),
		}

		with self._shared_lock:
			DreamMediaInfo._event_data_map[ident] = (time.time(), event_vals)

		return self.getTextValue(ident)

	def changed(self, what):
		Converter.changed(self, what)

	@cached
	def getText(self):
		if getattr(self, "_suspended", False):
			if isinstance(self._text, str):
				return self._text.encode("utf-8", "ignore")
			elif isinstance(self._text, str):
				return self._text
			else:
				return str(self._text or "")

		title, short, desc, dur = _event_data(self._get_event())
		ident = (title or "") + (short or "")[:60] + (desc or "")[:60]

		if ident != self._last_ident:
			self._last_ident = ident
			self.updateTimer.stop()

			current_time = time.time()
			ttl_seconds = 0
			try:
				ttl_seconds = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
			except Exception:
				pass

			data_tuple = None
			data_is_valid = False
			refetch_needed = False

			with self._shared_lock:
				data_tuple = DreamMediaInfo._event_data_map.get(ident)

			if data_tuple:
				try:
					ts, vals = data_tuple

					missing_image_path = False
					is_image_placeholder = self.raw in ("%P", "%B", "%L", "%PC", "%PB")
					if is_image_placeholder:
						poster = vals.get("P", "")
						backdrop = vals.get("B", "")
						logo = vals.get("L", "")
						missing_image_path = not poster and not backdrop and not logo

					if ts == 0:
						is_expired = False
					else:
						is_expired = ttl_seconds > 0 and current_time - ts >= ttl_seconds
					has_external_info = vals.get("r", "") or vals.get("o", "")
					is_placeholder = not has_external_info and vals.get("epg_title", "") == title
					is_series_event = vals.get("is_series", False)

					missing_se_but_not_checked = is_series_event and not vals.get("se", "") and not vals.get("se_checked", False)

					if is_expired:
						refetch_needed = True
					elif is_placeholder:
						refetch_needed = True
					elif missing_se_but_not_checked:
						refetch_needed = True
					elif missing_image_path:
						refetch_needed = True

					if "id" in vals and not vals.get("id",""):
						refetch_needed = False

					reload_time_val = DreamMediaInfo._event_data_map[ident][1].get("reload_time",0)

					if refetch_needed and reload_time_val + 2 < current_time:
						with self._shared_lock:
							if ident in DreamMediaInfo._event_data_map:
								DreamMediaInfo._event_data_map[ident][1]["reload_time"]=current_time
					else:
						if is_image_placeholder:
							self._text = self.getTextValue(ident)
						elif self.format_mode:
							self._text = self._apply(self.format_str, vals)
						else:
							self._text = self.getTextValue(ident)
						data_is_valid = True

				except Exception:
					import traceback
					traceback.print_exc()
					with self._shared_lock:
						if ident in DreamMediaInfo._event_data_map:
							del DreamMediaInfo._event_data_map[ident]

			if data_is_valid:
				return self._text.encode("utf-8", "ignore") if isinstance(self._text, str) else str(self._text)

			epg_vals = {"epg_title": title, "n": "", "t": "", "se": "", "e": "", "epg_short": short, "is_series": False, "se_checked": False, "db_key": "", "P": "", "B": "", "L": "", "reload_time": current_time}
			with self._shared_lock:
				DreamMediaInfo._event_data_map[ident] = (current_time, epg_vals)

			self._text = self.getTextValue(ident)

			try:
				cached_txt = self._render_from_db(title, short, desc, dur, ident)
				if cached_txt:
					if isinstance(cached_txt, str):
						cached_txt = cached_txt.encode("utf-8", "ignore")
					elif not isinstance(cached_txt, str):
						cached_txt = str(cached_txt)
					self._text = cached_txt

					data_tuple = DreamMediaInfo._event_data_map.get(ident, (0, {}) )

					needs_online_fetch = False
					is_series_check = data_tuple[1].get("is_series", False)
					se_checked_status = data_tuple[1].get("se_checked", False)

					missing_image_path_check = False
					if self.raw in ("%P", "%B", "%L", "%PC", "%PB"):
						poster = data_tuple[1].get("P", "")
						backdrop = data_tuple[1].get("B", "")
						logo = data_tuple[1].get("L", "")
						missing_image_path_check = not poster and not backdrop and not logo

					if is_series_check and not data_tuple[1].get("se", "") and not se_checked_status:
						needs_online_fetch = True
					elif not data_tuple[1].get("o", ""):
						needs_online_fetch = True
					elif missing_image_path_check:
						needs_online_fetch = True

					if "id" in data_tuple[1] and not data_tuple[1].get("id", ""):
						needs_online_fetch = False

					if needs_online_fetch and title.lower().strip() not in IGNORED_TITLES:
						self.updateTimer_conn = self.updateTimer.callback.append(boundFunction(self.updateText,ident, title, short, desc, dur))
						self.updateTimer.start(DEBOUNCE_DELAY_MS, True)
					return self._text or ""
			except Exception:
				pass

			if title and title.lower().strip() not in IGNORED_TITLES:
				try:
					self.updateTimer_conn = self.updateTimer.callback.append(boundFunction(self.updateText,ident, title, short, desc, dur))
					self.updateTimer.start(DEBOUNCE_DELAY_MS, True)
				except Exception:
					pass

		try:
			if ident == self._last_ident:
				self._last_ident = ident
				self._text = str(self.getTextValue(ident))
			if isinstance(self._text, str):
				return self._text.encode("utf-8", "ignore")
			elif isinstance(self._text, str):
				return self._text
			else:
				return str(self._text)
		except Exception:
			return ""

	text = property(getText)

	def _get_event(self):
		ev = None
		src = getattr(self, "source", None)
		if hasattr(src, "service") and isinstance(src.service, iPlayableServicePtr): #for movieplayer
			info = src.service and src.service.info()
			ev = info and info.getEvent(0)
		if not ev:
			ev = getattr(src, "event", None)
			if not ev and hasattr(src, "getCurrentEvent"):
				try:
					ev = src.getCurrentEvent()
				except Exception:
					ev = None
		return ev

	def _get_image_path_from_key(self, ident, image_type):
		data_tuple = DreamMediaInfo._event_data_map.get(ident, (0, {}) )
		vals = data_tuple[1]

		cached_db_key = vals.get("db_key")

		if vals.get(image_type.upper()):
			return vals.get(image_type.upper(), "")

		if not cached_db_key:
			return ""

		db_path = config.plugins.dreammediainfo.db_path.value

		try:
			conn = sqlite3.connect(str(db_path))
			conn.text_factory = str
			cur = conn.cursor()

			cur.execute("SELECT poster_path, backdrop_path, logo_path FROM media_cache WHERE key = ?", (cached_db_key,))
			row = cur.fetchone()
			conn.close()

			if row:
				poster_path, backdrop_path, logo_path = row
				if image_type == "P":
					return poster_path or ""
				elif image_type == "B":
					return backdrop_path or ""
				elif image_type == "L":
					return logo_path or ""
		except Exception:
			pass

		return ""

	def _get_current_service_ref(self):
		try:
			currentService = None
			if hasattr(self.source, "service"):
				service = self.source.service
				if isinstance(service, iPlayableServicePtr):
					info = service and service.info()
					currentService = info.getInfoString(iServiceInformation.sServiceref)
					info = eServiceCenter.getInstance().info(eServiceReference(currentService))
					if info:
						currentService = info.getInfoString(eServiceReference(currentService), iServiceInformation.sServiceref)
				elif isinstance(service, eServiceReference):
					currentService = service.toString()
			elif hasattr(self.source, "navcore"):
				currentService = self.source.navcore.getCurrentServiceReference().toString()
				if currentService.startswith("-1:"):
					currentService = None
				currentService1 = ServiceReference(self.source.navcore.getCurrentServiceReference())
				if isinstance(currentService, str) and currentService.startswith("1:0:0:0:0:0:0:0:0:0:/") and isinstance(currentService1, ServiceReference) and currentService1.getPath():
					info = currentService1 and currentService1.info()
					currentService = info and info.getInfoString(eServiceReference(currentService1.ref.toString()), iServiceInformation.sServiceref)
			elif hasattr(self.source, "currentService"):
				currentService = self.source.currentService
				if isinstance(currentService, ServiceReference) and currentService.getPath() and currentService.ref.toString().startswith("1:0:0:0:0:0:0:0:0:0:/") :
					info = currentService and currentService.info()
					currentService = info and info.getInfoString(eServiceReference(currentService.ref.toString()), iServiceInformation.sServiceref)
				else:
					currentService = self.source.currentService.ref.toString()
			if currentService:
				return currentService
		except Exception as e:
			pass

		try:
			ev = self._get_event()
			serviceref = getattr(ev, "serviceref", None) if ev else None
			if serviceref:
				return serviceref
		except Exception as e:
			pass

		try:
			src = getattr(self, "source", None)
			serviceref = getattr(src, "serviceref", None)
			if serviceref:
				return serviceref
		except Exception as e:
			pass

		try:
			from NavigationInstance import instance as navcore
			if navcore:
				cur = navcore.getCurrentServiceReference()
				if cur:
					return cur
		except Exception as e:
			pass

		return None

	def _get_picon_sref(self):
		try:
			serviceref = self._get_current_service_ref()
			if not serviceref:
				return ""

			if hasattr(serviceref, "toCompareString"):
				sref_str = serviceref.toCompareString()
			else:
				sref_str = str(serviceref)

			return sref_str
		except Exception:
			import traceback, sys
			traceback.print_exc()
			return ""

	def getTextValue(self, ident=None):
		if ident is None:
			ident = self._last_ident

		data_tuple = DreamMediaInfo._event_data_map.get(ident, (0, {}) )
		vals = data_tuple[1]

		try:
			if self.raw in ("%P", "%B", "%L"):
				if not config.plugins.dreammediainfo.enable_tmdb_images.value:
					return ""

				image_type = {"%P": "P", "%B": "B", "%L": "L"}.get(self.raw)
				if image_type:
					return self._get_image_path_from_key(ident, image_type)
				return ""

			if self.raw in ("%PC", "%PB"):
				poster_path = ""
				if config.plugins.dreammediainfo.enable_tmdb_images.value:
					image_type = {"%PC": "P", "%PB": "B"}.get(self.raw)
					poster_path = self._get_image_path_from_key(ident, image_type)

				if poster_path and poster_path != "None":
					return poster_path

				picon_sref = self._get_picon_sref()
				if picon_sref:
					return "PICON:" + picon_sref
				return ""

			if self.raw == "sr":
				try:
					rating = float(vals.get("r") or 0.0)
					return u"" if rating > 0.0 else u""
				except Exception:
					return u""

			if self.format_mode:
				return self._apply(self.format_str, vals)
			elif hasattr(self, "types") and self.types:
				out = []
				for t in self.types:
					k = t[0] if t else ""
					v = vals.get(k, "")

					if k == "r":
						try:
							v = "%.1f" % float(v) if v and float(v) > 0.0 else ""
						except Exception:
							v = ""

					elif k == "f":
						try:
							f_val = float(v) if v else 0.0
							v = str(int(f_val)) if f_val > 0.0 else ""
						except Exception:
							v = ""

					elif k == "se":
						v = v if v else ""

					elif k == "y":
						is_series = vals.get("is_series", False)
						if is_series:
							v = ""
						else:
							v = v

					elif k == "n":
						v = vals.get("epg_title", "")

					elif k == "e":
						v_ep_title = vals.get("e", "")
						if v_ep_title:
							v = v_ep_title
						elif vals.get("is_series") or (vals.get("epg_short", "") and not config.plugins.dreammediainfo.enable_tmdb.value):
							epg_title = vals.get("epg_title", "")
							epg_short = vals.get("epg_short", "")

							epg_short_lines = epg_short.strip().split("\n")
							epg_short_first_line = epg_short_lines[0].strip() if epg_short_lines else ""

							if epg_short_first_line.lower() != epg_title.strip().lower():
								v = epg_short.strip()
							else:
								other_lines = epg_short_lines[1:]

								if other_lines:
									v = "\n".join(other_lines).strip()
								else:
									v = ""
						else:
							v = ""

					if v:
						out.append(v)
				return " | ".join(out)
			return vals.get("epg_title", "")
		except Exception:
			return ""

def _dmi_to_str(v):
	if isinstance(v, str):
		return v.encode("utf-8", "ignore")
	elif isinstance(v, str):
		return v
	else:
		return str(v or "")

def dmiGetBackdropPathForEvent(ev=None):
	if not config.plugins.dreammediainfo.enable_tmdb_images.value:
		return ""

	title, short, desc, dur = _event_data(ev)
	if not title:
		return ""

	ident = (title or "") + (short or "")[:60] + (desc or "")[:60]

	data_tuple = DreamMediaInfo._event_data_map.get(ident)
	if data_tuple:
		backdrop = data_tuple[1].get("B", "")
		if backdrop:
			return _dmi_to_str(backdrop)

	is_series, title_clean, series_title_part, episode_subtitle, year = _get_search_heuristics(title, short, desc, dur)
	if not title_clean:
		title_clean = title

	db_path = config.plugins.dreammediainfo.db_path.value
	ttl_seconds = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600

	primary_key = ("%s_tv" if is_series else "%s_movie") % title_clean.lower()
	if primary_key.endswith("_movie") and year:
		primary_key = "%s_%s_movie" % (title_clean.lower(), year)

	keys_to_try = [primary_key]
	if not is_series:
		keys_to_try.append("%s_movie" % title_clean.lower())
	own_keys = _tv_key_variants(title_clean) if series_title_part else []
	for own_key in own_keys:
		if own_key not in keys_to_try:
			keys_to_try.append(own_key)
	if series_title_part:
		if is_series:
			keys_to_try.append("%s_tv" % series_title_part.lower())
		else:
			keys_to_try.append("%s_tv" % series_title_part.lower())
	if not is_series:
		keys_to_try.append("%s_tv" % title_clean.lower())

	for key in keys_to_try:
		try:
			entry, ts = _db_get(db_path, key)
		except Exception:
			entry, ts = None, 0

		if not entry:
			continue
		if ttl_seconds and ts and (time.time() - ts) >= ttl_seconds:
			if key in own_keys:
				break
			continue

		info = entry if isinstance(entry, dict) else {}
		backdrop = info.get("backdrop_path", "")
		if backdrop:
			return _dmi_to_str(backdrop)
		if key in own_keys:
			break

	return ""


def dmiFetchAndCacheBackdropForEvent(ev=None):
	if not config.plugins.dreammediainfo.enable_tmdb_images.value:
		return ""

	title, short, desc, dur = _event_data(ev)
	if not title or title.lower().strip() in IGNORED_TITLES:
		return ""

	ident = (title or "") + (short or "")[:60] + (desc or "")[:60]
	already = dmiGetBackdropPathForEvent(ev)
	if already and already != "None":
		return already

	with DreamMediaInfo._static_lock:
		if ident in DreamMediaInfo._active_workers:
			return ""
		DreamMediaInfo._active_workers[ident] = time.time()
	worker = DreamMediaInfo.__new__(DreamMediaInfo)
	worker.helper = TMDBApiHelper()
	worker.se = ""
	worker.raw = ""
	worker._shared_lock = DreamMediaInfo._static_lock

	try:
		threadEvent = threading.Event()
		worker._fetch_info(threadEvent, title, short, desc, dur, ident)
	except Exception:
		with DreamMediaInfo._static_lock:
			if ident in DreamMediaInfo._active_workers:
				del DreamMediaInfo._active_workers[ident]
		return ""

	bdPath = dmiGetBackdropPathForEvent(ev)
	return bdPath
