# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

import urllib.request as urllib, urllib.parse, urllib.error, urllib.request as urllib2, json, os, re, time, threading, difflib, codecs, sqlite3, io
from Components.config import config

try:
	str
except NameError:
	str = str

LOG_PATH = "/tmp/dreammediainfo_debug.log"
LOG_MAX_LINES = 300

TMDB_LOCK = threading.RLock()
TMDB_ACCESS_COUNT = {"date": time.strftime("%Y-%m-%d"), "count": 0}

CUSTOM_IGNORED_TITLES_PATH = "/etc/enigma2/dreammediainfo_ignored_titles.txt"
DEFAULT_IGNORED_TITLES_PATH = os.path.dirname(__file__) + "/dreammediainfo_default_ignored.txt"

MAX_SEASON_RETRIES = 3

HARDCODED_API_KEY = "0110d378d44cde97e9f03654d3635022"

EPG_DURATION_TOLERANCE_FACTOR = 0.60
MIN_MOVIE_RUNTIME_MINUTES = 70

def _rotate_write(line):
	try:
		if os.path.exists(LOG_PATH):
			with io.open(LOG_PATH, "r", encoding="utf-8") as f:
				lines = f.readlines()
			lines = lines[-(LOG_MAX_LINES - 1):] + [line]
		else:
			lines = [line]
		with io.open(LOG_PATH, "w", encoding="utf-8") as f:
			f.writelines(lines)
	except Exception:
		pass

def log(*parts):
	try:
		if not config.plugins.dreammediainfo.debug.value:
			return
	except Exception:
		return
	try:
		msg = u" ".join([str(p) for p in parts])
		line = "[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
		_rotate_write(line)
		print("[DMI] log %s" % line)
	except Exception:
		pass

def _load_tmdb_counter():
	global TMDB_ACCESS_COUNT
	today = time.strftime("%Y-%m-%d")
	try:
		data = json.loads(config.plugins.dreammediainfo.tmdb_counter.value)
		if data and data.get("date", "") == today:
			TMDB_ACCESS_COUNT = data
		else:
			TMDB_ACCESS_COUNT = {"date": today, "count": 0}
			_save_tmdb_counter()
	except Exception:
		TMDB_ACCESS_COUNT = {"date": today, "count": 0}

def _save_tmdb_counter():
	try:
		tmdb_counter = json.dumps(TMDB_ACCESS_COUNT)
		config.plugins.dreammediainfo.tmdb_counter.value = tmdb_counter
		config.plugins.dreammediainfo.tmdb_counter.save()
	except Exception as e:
		log("Fehler beim Speichern des TMDB-Zählers:", e)

def _increment_tmdb_counter():
	global TMDB_ACCESS_COUNT
	with TMDB_LOCK:
		today = time.strftime("%Y-%m-%d")
		if TMDB_ACCESS_COUNT.get("date") != today:
			_load_tmdb_counter()
		TMDB_ACCESS_COUNT["count"] = TMDB_ACCESS_COUNT["count"] + 1
		_save_tmdb_counter()

def get_current_tmdb_access_count():
	with TMDB_LOCK:
		today = time.strftime("%Y-%m-%d")
		if TMDB_ACCESS_COUNT.get("date") != today:
			_load_tmdb_counter()
		return TMDB_ACCESS_COUNT["count"]

def _load_ignored_titles(path, list_name="Ignored_Titles"):
	titles = []
	if os.path.exists(path):
		try:
			with codecs.open(path, "r", "utf-8") as f:
				for line in f:
					title = line.strip().lower()
					if title and not title.startswith("#"):
						titles.append(title)
		except Exception as e:
			log("Fehler beim Laden von", list_name + ":", e)
		log("ignored titles loaded", list_name, len(titles))
	return titles

default_titles = _load_ignored_titles(DEFAULT_IGNORED_TITLES_PATH, "DEFAULT_IGNORED_TITLES")
custom_titles = _load_ignored_titles(CUSTOM_IGNORED_TITLES_PATH, "CUSTOM_IGNORED_TITLES")
IGNORED_TITLES = default_titles + custom_titles

def _ensure_db_at(path):
	try:
		d = os.path.dirname(path)
		if d and not os.path.exists(d):
			try: os.makedirs(d)
			except Exception: pass
		conn = sqlite3.connect(path)
		conn.text_factory = str
		try:
			cur = conn.cursor()
			cur.execute("""
				CREATE TABLE IF NOT EXISTS media_cache (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					key TEXT UNIQUE, title TEXT, type TEXT, tmdb_id TEXT, data TEXT, ts INTEGER,
					poster_path TEXT, backdrop_path TEXT, logo_path TEXT
				)
			""")
			cur.execute("""
				CREATE TABLE IF NOT EXISTS episode_cache (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					key TEXT UNIQUE, data TEXT, ts INTEGER
				)
			""")
			cur.execute("""
				CREATE TABLE IF NOT EXISTS match_cache (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					key TEXT UNIQUE, se TEXT, ts INTEGER
				)
			""")
			cur.execute("""
				CREATE TABLE IF NOT EXISTS epg_to_tmdb (
					id INTEGER PRIMARY KEY AUTOINCREMENT,
					epg_title TEXT, tmdb_title TEXT, tmdb_id TEXT
				)
			""")
			cur.execute("CREATE INDEX IF NOT EXISTS isMedia ON media_cache (id, tmdb_id, type)")

			conn.commit()
		except Exception as e:
			log("FEHLER beim Erstellen der DB-Tabellen:", e)
		finally:
			conn.close()
	except Exception as e:
		log("ensure_db error (Verbindung):", e)

def _db_get(path, key):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		cur.execute("SELECT tmdb_id, data, ts, poster_path, backdrop_path, logo_path FROM media_cache WHERE key = ?", (str(key),))
		row = cur.fetchone()
		conn.close()
		if row:
			try: data = json.loads(row[1] or "{}")
			except Exception: data = {}
			data["id"] = str(row[0])
			data["poster_path"] = str(row[3])
			data["backdrop_path"] = str(row[4])
			data["logo_path"] = str(row[5])

			return data, int(row[2] or 0)
	except Exception as e:
		log("db_get error", e)
	return None, 0

def _tv_key_variants(title):
	base = (title or "").lower().strip()
	if not base:
		return []
	keys = [base]
	tokens = [t for t in re.split(r"\s*[-:]\s*", base) if t.strip()]
	if len(tokens) > 1:
		for sep in (" - ", ": ", " ", "-", ":"):
			variant = sep.join(tokens)
			if variant not in keys:
				keys.append(variant)
	return ["%s_tv" % k for k in keys]

def _db_get_tv_variants(path, title):
	for key in _tv_key_variants(title):
		data, ts = _db_get(path, key)
		if data:
			return data, ts, key
	return None, 0, ""

def _db_get_select(path, sql, params, fetch="fetchone"):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		if params:
			cur.execute(sql, params)
		else:
			cur.execute(sql)
		if fetch == "fetchone":
			data = cur.fetchone()
		else:
			data = cur.fetchall()
		conn.close()
		return data
	except Exception as e:
		log("db_get error", e)
		import traceback
		traceback.print_exc()
	return None

def _db_set(path, key, title, mtype, data, save_ts = True):
	try:
		exist_data, ts = _db_get(path, key)

		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()

		log("_db_set exist_data: %s, data: %s" % (exist_data, data))
		if exist_data and str(data.get("id")) == str(exist_data.get("id")):
			log("use exist images to set to db")
			poster_path = exist_data.get("poster_path", "")
			if poster_path: data["poster_path"] = poster_path
			backdrop_path = exist_data.get("backdrop_path", "")
			if backdrop_path: data["backdrop_path"] = backdrop_path
			logo_path = exist_data.get("logo_path", "")
			if logo_path: data["logo_path"] = logo_path
		else:
			poster_path = data.get("poster_path", "")
			backdrop_path = data.get("backdrop_path", "")
			logo_path = data.get("logo_path", "")
		id = data.get("id")

		local_data = dict(data)
		if "poster_path" in local_data: del local_data["poster_path"]
		if "backdrop_path" in local_data: del local_data["backdrop_path"]
		if "logo_path" in local_data: del local_data["logo_path"]
		if "id" in local_data and local_data["id"]: del local_data["id"]

		js = json.dumps(local_data)
		if save_ts:
			ts = int(time.time())
		else:
			ts = 0

		log("write to db - key: %s, tmdb_id: %s, js: %s, poster: %s, backdrop: %s, logo: %s" % (str(key), str(id), js, poster_path, backdrop_path, logo_path))

		cur.execute("""INSERT OR REPLACE INTO media_cache
					  (key, title, type, tmdb_id, data, ts, poster_path, backdrop_path, logo_path)
					  VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
					(str(key), title, mtype, id, js, ts, poster_path, backdrop_path, logo_path))
		conn.commit()

		inserted_id= None
		try:
			inserted_id = cur.lastrowid
		except:
			import traceback, sys
			traceback.print_exc()
		conn.close()
		return inserted_id

	except Exception as e:
		log("db_set error", e)
		import traceback
		traceback.print_exc()

def _db_get_season_data(path, key):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		cur.execute("SELECT data, ts FROM episode_cache WHERE key = ?", (str(key),))
		row = cur.fetchone()
		conn.close()
		if row:
			try: data = json.loads(row[0] or "{}")
			except Exception: data = {}
			return data, int(row[1] or 0)
	except Exception as e:
		log("db_get_season_data error", e)
	return None, 0

def _db_set_season_data(path, key, data):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		js = json.dumps(data)
		ts = int(time.time())
		cur.execute("INSERT OR REPLACE INTO episode_cache (key, data, ts) VALUES (?, ?, ?)", (str(key), js, ts))
		conn.commit()
		conn.close()
	except Exception as e:
		log("db_set_season_data error", e)

def _db_get_match(path, key):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		cur.execute("SELECT se, ts FROM match_cache WHERE key = ?", (str(key),))
		row = cur.fetchone()
		conn.close()
		if row:
			return row[0] or "", int(row[1] or 0)
	except Exception as e:
		log("db_get_match error", e)
	return "", 0

def _db_set_match(path, key, se):
	try:
		conn = sqlite3.connect(path)
		conn.text_factory = str
		cur = conn.cursor()
		ts = int(time.time())
		cur.execute("INSERT OR REPLACE INTO match_cache (key, se, ts) VALUES (?, ?, ?)", (str(key), se, ts))
		conn.commit()
		conn.close()
	except Exception as e:
		log("db_set_match error", e)

def _norm(s):
	if not s: return ""
	s = s.lower()
	s = s.replace("\xc2\xa0"," ") # replace special ' '
	s = s.replace("\xe2\x80\x93","-") # replace special '-'
	s = s.replace("\xe2\x80\x94","-") # replace special '-'
	s = s.replace("—", "-")
	s = s.replace("\xe2\x80\xa6","") # replace special '...'
	s = s.replace("\xe2\x80\x8b","") # replace special ''
	s = re.sub(r"\s+\(staffel.+?\)", "", s)
	s = re.sub(r"\s+\(teil\s+\d+\/\d+\)", "", s)
	s = re.sub(r"\s+folge\s+\d+", "", s)
	s = re.sub(r"\s+staffel\s+\d+", "", s)
	s = re.sub(r"[-\:]$", "", s)
	s = s.replace(u"ä", "ae").replace(u"ö", "oe").replace(u"ü", "ue").replace(u"ß", "ss")
	s = re.sub(r"[^\w\s]", " ", s)
	s = re.sub(r"\s+", " ", s).strip()
	return s

def _short(txt, lim=300):
	if not txt: return ""
	t = re.sub(r"\s+", " ", txt.strip())
	return (t[:lim] + u"…") if len(t) > lim else t

def _extract_se_from_text(text):
	if not text: return ""
	m_de = re.search(r"(\d{1,2})[\s\.\,\:\-]*[sS](taffel|aison)[\s\.\,\:\-]*.*?[fF](olge|pisode)[\s\.\,\:\-]*(\d{1,3})", text)
	if m_de:
		try: return "S%02dE%02d" % (int(m_de.group(1)), int(m_de.group(4)))
		except Exception: pass
	m = re.search(r"[sS](\d{1,2})[eE](\d{1,3})", text)
	if m:
		try: return "S%02dE%02d" % (int(m.group(1)), int(m.group(2)))
		except Exception: return ""
	m = re.search(r"(\d{1,2})[xX](\d{1,3})", text)
	if m:
		try: return "S%02dE%02d" % (int(m.group(1)), int(m.group(2)))
		except Exception: return ""
	return ""

def _extract_fsk(data):
	fsk = ""
	for src in ("release_dates", "content_ratings"):
		for r0 in data.get(src, {}).get("results", []):
			try:
				if r0.get("iso_3166_1") == "DE":
					if "release_dates" in r0:
						for dd in r0["release_dates"]:
							cert = dd.get("certification")
							if cert and re.search(r"^\d{1,2}$", cert.strip()):
								fsk = cert
								break
					if not fsk and r0.get("rating"): fsk = r0["rating"]
					if fsk: break
			except Exception: pass
	fskv = re.findall(r"\d{1,2}", fsk)
	return fskv[0] if fskv else ""

def _get_best_logo_path(data, lang_list):
	logos = data.get('images', {}).get('logos', [])
	first_logo_path = None
	for lng in lang_list:
		for logo in logos:
			logo_path = logo.get("file_path", "")
			language = str(logo.get("iso_3166_1", "")).lower()
			if logo_path and not first_logo_path: first_logo_path = logo_path
			if logo_path and lng == language: return logo_path
	return first_logo_path or ""

def _clean_media_json(data, is_series):
	if not data: return {}
	lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")
	extracted_logo_path = _get_best_logo_path(data, lang_list)
	fsk_result = _extract_fsk(data)
	genres_list = data.get("genres", [])[:3]
	genres_string = u", ".join([g.get("name") for g in genres_list])
	credits = data.get("credits", {})
	cast_list = credits.get("cast", [])[:3]
	cast_string = u", ".join([c.get("name") for c in cast_list])

	cleaned = {
		"id": data.get("id"), "_type": data.get("_type"), "overview": data.get("overview"),
		"tagline": data.get("tagline"), "vote_average": data.get("vote_average"),
		"genres": genres_list, "genres_string": genres_string, "runtime": data.get("runtime"),
		"production_countries": data.get("production_countries"), "fsk": fsk_result,
		"poster_path": data.get("poster_path"), "backdrop_path": data.get("backdrop_path"),
		"logo_path": extracted_logo_path
	}

	cleaned["cast"] = [{"name": c.get("name"), "character": c.get("character")} for c in cast_list]
	cleaned["cast_string"] = cast_string

	if cleaned["_type"] == "tv":
		cleaned.update({
			"name": data.get("name"), "first_air_date": data.get("first_air_date"),
			"episode_run_time": data.get("episode_run_time"), "number_of_seasons": data.get("number_of_seasons")
		})
	else:
		cleaned.update({
			"title": data.get("title"), "release_date": data.get("release_date"), "revenue": data.get("revenue")
		})
	return cleaned

def _clean_season_json(data):
	cleaned = {"episodes": []}
	if not data or not data.get("episodes"): return cleaned
	cleaned["_season_overview"] = data.get("overview")
	cleaned["_season_poster_path"] = data.get("poster_path")

	credits = data.get("credits", {})
	cast_list = credits.get("cast", [])[:3]
	cast_string = u", ".join([c.get("name") for c in cast_list])
	cleaned["season_cast"] = [{"name": c.get("name"), "character": c.get("character")} for c in cast_list]
	cleaned["season_cast_string"] = cast_string

	for ep in data["episodes"]:
		cleaned["episodes"].append({
			"id": ep.get("id"), "name": ep.get("name"), "overview": ep.get("overview"),
			"episode_number": ep.get("episode_number"), "still_path": ep.get("still_path"),
			"air_date": ep.get("air_date")
		})
	return cleaned

class TMDBApiHelper(object):
	_exact_checked = set()

	def __init__(self):
		pass

	def _best_sorted(self, title, results, year_hint=None, names=(), is_requested_tv=False):
		title_n = _norm(title)
		scored_results = []
		parts = re.split(r"[-\:]", title)
		title_reversed_n = _norm(" ".join(reversed(parts))) if len(parts) > 1 else ""

		for r in results:
			cand = _norm(r.get("title") or r.get("name") or "")
			score = difflib.SequenceMatcher(None, title_n, cand).ratio()

			if title_n == cand: score += 10.0

			is_result_tv = r.get("media_type") == "tv"

			if is_result_tv and is_requested_tv:
				score += 100.0
			elif is_result_tv and not is_requested_tv:
				score -= 50.0
			elif not is_result_tv and is_requested_tv:
				score -= 50.0
			else:
				score += 1.0

			if not re.search(r"\s(\d+|[ivx]+)$", title_n) and len(title_n) > 5:
				match_seq_num = re.search(r"\s(\d+|[ivx]+)$", cand)
				if match_seq_num and len(cand) > len(title_n):
					num_str = match_seq_num.group(1).lower()
					if num_str not in ('1', 'i'):
						base_cand = cand.replace(match_seq_num.group(0), '')
						if difflib.SequenceMatcher(None, title_n, base_cand).ratio() > 0.8:
							score -= 0.35

			if cand and title_reversed_n:
				score_rev = difflib.SequenceMatcher(None, title_reversed_n, cand).ratio()
				if score_rev > score: score = score_rev + 0.15

			if len(cand) > 5 and cand in title_n: score = max(score, 0.90)

			try: score += float(r.get("popularity", 0)) / 1000.0
			except Exception: pass

			is_year_match = False
			if year_hint and r.get("release_date") and not is_requested_tv:
				try:
					hint_year = int(year_hint); tmdb_year = int(r["release_date"].split("-")[0])
					year_diff = abs(hint_year - tmdb_year)
					if year_diff == 0: score += 15.0; is_year_match = True
					elif year_diff == 1: score += 5.0; is_year_match = True
				except Exception: pass
			elif year_hint and "first_air_date" in r:
				year = str(r.get("first_air_date", "")).split("-")[0]
				if year and year <= year_hint:
					score += 0.5
					if int(year_hint) - int(year) <= 20: score += 0.2

			if is_year_match and is_result_tv and not is_requested_tv: score += 0.6

			try: ov = (r.get("overview") or "").lower()
			except Exception: ov = ""
			for n in names:
				try:
					if n.lower() in ov: score += 0.1
				except Exception: pass

			scored_results.append((score, r))

		scored_results.sort(key=lambda x: x[0], reverse=True)

		return scored_results

	def query_db(self, title, is_series, short="", desc="", year=None):
		key_base = title.lower()
		if not is_series:
			extracted_year = year

			if extracted_year:
				key          = "%s_%s_movie" % (key_base, extracted_year)
				key_fallback = "%s_movie"    % key_base
			else:
				key          = "%s_movie" % key_base
				key_fallback = None
		else:
			key          = "%s_tv" % key_base
			key_fallback = None

		if key_base == "macgyer" and year:
			key          = "%s_%s_tv" % (key_base, year)
			key_fallback = None

		db_path = config.plugins.dreammediainfo.db_path.value
		ttl     = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600

		data, ts = _db_get(db_path, key)
		if data and (time.time() - ts) < ttl:
			return data

		if key_fallback:
			data, ts = _db_get(db_path, key_fallback)
			if data and (time.time() - ts) < ttl:
				log("query_db fallback hit (ohne Jahr):", key_fallback)
				return data

		if not is_series and not year:
			try:
				conn = sqlite3.connect(db_path)
				conn.text_factory = str
				cur = conn.cursor()
				like_base = key_base.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
				cur.execute(
					"SELECT key, ts FROM media_cache WHERE key LIKE ? ESCAPE '\\' AND type='movie' ORDER BY ts DESC",
					(str(like_base + "\\_%\\_movie"),)
				)
				rows = cur.fetchall()
				conn.close()
				key_re = re.compile(r"^" + re.escape(key_base) + r"_\d{4}_movie$")
				for row in rows:
					if not key_re.match(str(row[0])):
						continue
					data, ts = _db_get(db_path, str(row[0]))
					if data and (time.time() - ts) < ttl:
						log("query_db fallback hit (mit Jahr):", str(row[0]))
						return data
					break
			except Exception as e:
				log("query_db fallback2 error:", e)

		return None

	def find_own_tv_entry(self, title, allow_tmdb=False, short="", desc="", year_hint=None, duration_minutes=None):
		db_path = config.plugins.dreammediainfo.db_path.value
		ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
		data, ts, key = _db_get_tv_variants(db_path, title)
		if data and (time.time() - ts) < ttl:
			return data, key
		check_key = (title or "").lower().strip()
		if allow_tmdb and check_key and check_key not in TMDBApiHelper._exact_checked:
			TMDBApiHelper._exact_checked.add(check_key)
			info = self.fetch_tmdb_and_store(title, True, short, desc, year_hint=year_hint, duration_minutes=duration_minutes, exact_only=True)
			if info:
				return info, info.get("db_key", key)
		return data, key

	def fetch_tmdb_and_store(self, title, is_series, short="", desc="", year_hint=None, duration_minutes=None, exact_only=False):
		original_title = title
		year = year_hint
		names = re.findall(r"[A-ZÄÖÜ][a-zäöüß]+\s+[A-ZÄÖÜ][a-zäöüß]+", (short or "") + " " + (desc or ""))

		MAX_RETRIES = 1 if exact_only else 2
		lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")

		if duration_minutes:
			log("EPG-Dauer für dynamische Prüfung (in Minuten):", duration_minutes)

		for attempt in range(MAX_RETRIES):
			for lang in lang_list:
				try:
					q = urllib.quote((title or "").encode("utf-8"))
					q = q.replace("%20-%20", "-")
					_increment_tmdb_counter()
					url = "https://api.themoviedb.org/3/search/multi?api_key=%s&language=%s&query=%s" % (HARDCODED_API_KEY, lang, q)
					resp = urllib2.urlopen(url, timeout=6).read()

					try: data = json.loads(resp)
					except Exception: data = json.loads(resp.decode("utf-8"))

					all_results = [r for r in data.get("results", []) if r.get("media_type") in ("movie", "tv")]
					sorted_results = self._best_sorted(title, all_results, year, names, is_requested_tv=is_series)

					if not sorted_results: continue

					for score, best_result in sorted_results:
						if exact_only and (best_result.get("media_type") != "tv" or _norm(best_result.get("name") or best_result.get("title") or "") != _norm(original_title)):
							continue
						try_media = best_result.get("media_type") or ("tv" if is_series else "movie")

						_increment_tmdb_counter()
						img_langs = "en,null,%s" % lang

						deturl = "https://api.themoviedb.org/3/%s/%s?api_key=%s&append_to_response=credits,release_dates,content_ratings,images&language=%s&include_image_language=%s" % (
							try_media, best_result["id"], HARDCODED_API_KEY, lang, img_langs)

						detresp = urllib2.urlopen(deturl, timeout=6).read()

						try: det = json.loads(detresp)
						except Exception:
							try: det = json.loads(detresp.decode("utf-8"))
							except Exception: det = {}

						if try_media == "movie":
							runtime_minutes = det.get("runtime", 0)

							if duration_minutes and runtime_minutes > 0:
								required_runtime = duration_minutes * EPG_DURATION_TOLERANCE_FACTOR
								if runtime_minutes < required_runtime:
									log("Movie-Treffer '%s' verworfen: Laufzeit %s Min. liegt unter %d%% der EPG-Dauer %s Min." % (det.get("title"), runtime_minutes, int(EPG_DURATION_TOLERANCE_FACTOR * 100), duration_minutes))
									continue
							elif runtime_minutes > 0 and runtime_minutes < MIN_MOVIE_RUNTIME_MINUTES:
								log("Movie-Treffer '%s' verworfen: Laufzeit %s Min. liegt unter Minimum %s Min." % (det.get("title"), runtime_minutes, MIN_MOVIE_RUNTIME_MINUTES))
								continue

							r1 = difflib.SequenceMatcher(None, _norm(original_title), _norm(best_result.get("title", ""))).ratio()
							if len(sorted_results) == 1 and r1 > 0.95:
								pass
							else:
								year_tmdb = (det.get("release_date") or det.get("first_air_date") or "")[:4]
								if year and year_tmdb:
									if abs(int(year) - int(year_tmdb)) >= 5:
										log("Movie-Treffer '%s' verworfen: Jahr-Differenz > 5 Jahre" % (det.get("title")))
										continue

						best_result.update(det or {})
						best_result["_type"] = try_media

						cleaned_data = _clean_media_json(best_result, is_series=(try_media=="tv"))

						try:
							storage_title = original_title.lower()
							if try_media == "movie" and year:
								storage_key = "%s_%s_movie" % (storage_title, year)
							elif try_media == "movie":
								storage_key = "%s_movie" % storage_title
							else:
								storage_key = "%s_tv" % storage_title

							if storage_title == "macgyver" and year:
								storage_key = "%s_%s_tv" % (storage_title, year)

							cleaned_data["db_key"] = storage_key

							_db_set(config.plugins.dreammediainfo.db_path.value, storage_key, original_title, try_media, cleaned_data)
						except Exception as e:
							log("fetch and store - db media write fail (HELPER)", e)
							return cleaned_data
						try:
							log("tmdb fetched and stored (HELPER, attempt %d)" % (attempt + 1), original_title, try_media, "id", best_result.get("id"))
							return cleaned_data
						except:
							import traceback
							traceback.print_exc()

				except Exception as e:
					log("tmdb query error (HELPER, full attempt %d/%d)" % (attempt + 1, MAX_RETRIES), e)
					if attempt < MAX_RETRIES - 1: time.sleep(2)
					continue
		return None

	def _get_episode_title_from_se(self, tv_id, se_str, lang_list):
		if not tv_id or not se_str or len(se_str) < 5 or se_str[0] != 'S' or se_str[3] != 'E': return ""
		try:
			s_num = int(se_str[1:3]); e_num = int(se_str[4:])
		except Exception: return ""

		for lang in lang_list:
			ck_season_data = "%s|%d|%s" % (tv_id, s_num, lang)
			j_season, ts_season = _db_get_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data)
			ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600

			if not j_season or (time.time() - ts_season) >= ttl:
				j_season = {}
				for attempt in range(MAX_SEASON_RETRIES):
					try:
						_increment_tmdb_counter()
						url = "https://api.themoviedb.org/3/tv/%s/season/%d?api_key=%s&language=%s&append_to_response=credits" % (tv_id, s_num, HARDCODED_API_KEY, lang)
						resp = urllib2.urlopen(url, timeout=4).read()
						j_season = json.loads(resp); break
					except Exception as e:
						log("_get_episode_title_from_se TMDB error (attempt %d)" % (attempt + 1), s_num, e)
						if attempt < MAX_SEASON_RETRIES - 1: time.sleep(1)

				if j_season and j_season.get("episodes"):
					cleaned_season_data = _clean_season_json(j_season)
					_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, cleaned_season_data)
					j_season = cleaned_season_data
				else:
					_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, {"episodes": []}); continue

			for ep in j_season.get("episodes", []):
				if ep.get("episode_number") == e_num:
					ep_title = ep.get("name") or ""
					if ep_title:
						return ep_title
		return ""

	def get_last_season_data(self, tv_id, lang_list):
		if not tv_id: return None
		ck = "%s|%s" % (tv_id, lang_list[0])
		series_data, _ = _db_get(config.plugins.dreammediainfo.db_path.value, ck)
		if not series_data: return None
		num_seasons = series_data.get("number_of_seasons", 0)
		if num_seasons < 1: return None

		s_num = num_seasons
		for lang in lang_list:
			ck_season_data = "%s|%d|%s" % (tv_id, s_num, lang)
			j_season, ts_season = _db_get_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data)
			ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600

			if not j_season or (time.time() - ts_season) >= ttl:
				j_season = {}
				for attempt in range(MAX_SEASON_RETRIES):
					try:
						_increment_tmdb_counter()
						url = "https://api.themoviedb.org/3/tv/%s/season/%d?api_key=%s&language=%s&append_to_response=credits" % (tv_id, s_num, HARDCODED_API_KEY, lang)
						resp = urllib2.urlopen(url, timeout=4).read()
						j_season = json.loads(resp); break
					except Exception as e:
						log("get_last_season_data TMDB error (attempt %d)" % (attempt + 1), s_num, e)
						if attempt < MAX_SEASON_RETRIES - 1: time.sleep(1)

				if j_season and j_season.get("season_number") == s_num:
					cleaned_season_data = _clean_season_json(j_season)
					_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, cleaned_season_data)
					j_season = cleaned_season_data
				else:
					_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, {"episodes": []}); continue

			if j_season and j_season.get("episodes") is not None:
				j_season["season_number"] = s_num
				return j_season

		return None

	def find_episode(self, tv_id, short, desc, seasons=0, threadEvent=None, alternative_name=None, readOnlyFromDB=False):
		if not tv_id: return "", "", ""

		MATCH_THRESHOLD = 0.80
		raw_epg_short = (short.strip().split("\n")[0] or "").strip()
		raw_epg_desc = (desc or "").strip()
		raw_text_for_norm = raw_epg_short or raw_epg_desc
		if not raw_text_for_norm and not alternative_name: return "", "", ""
		text_norm = _norm(raw_text_for_norm)
		ck_match = "%s|%s" % (tv_id, text_norm[:120])

		se_cached_match, ts_match = _db_get_match(config.plugins.dreammediainfo.db_path.value, ck_match)
		ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600
		if se_cached_match and (time.time() - ts_match) < ttl:
			return se_cached_match, "", ""

		se_short = _extract_se_from_text(raw_epg_short)
		if se_short:
			if not readOnlyFromDB:
				_db_set_match(config.plugins.dreammediainfo.db_path.value, ck_match, se_short)
			return se_short, "", ""

		se_desc = _extract_se_from_text(raw_epg_desc)
		if se_desc:
			if not readOnlyFromDB and se_desc:
				_db_set_match(config.plugins.dreammediainfo.db_path.value, ck_match, se_desc)
			return se_desc, "", ""

		year = None
		eventDesc = str(short or "")
		yearValues = re.findall(' \d{4}', eventDesc)
		if len(yearValues) > 0:
			year = yearValues[-1].strip()
			print("[DMI] use year: %s from shortDesc" % year)
		if not year:
			eventDesc = str(desc or "")
			eventDesc = eventDesc.replace("\xc2\x8a","\n")
			yearValues = re.findall(' \d{4}$| \d{4}\.|\n\d{4}\.| \d{4}\n', eventDesc)
			if len(yearValues) > 0:
				year = yearValues[-1].strip(".").strip()
				print("[DMI] use year: %s from extDesc" % year)

		if not seasons: seasons = 16
		else: seasons += 1
		lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")
		best_match_se = ""
		season_cast_string = ""
		best_ep_title = ""
		max_score = 0.0
		episodesCount = 0

		for s in reversed(range(0, seasons)):
			for lang in lang_list:
				if threadEvent and threadEvent.is_set(): return "", "", ""
				ck_season_data = "%s|%s|%s" % (tv_id, s, lang)
				season_data, ts_season = _db_get_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data)
				ttl = int(config.plugins.dreammediainfo.ttl_hours.value) * 3600

				if readOnlyFromDB and episodesCount > 300:
					return "", "", ""

				if season_data and (time.time() - ts_season) < ttl:
					if not season_data.get("episodes"): continue
					j = season_data
				elif readOnlyFromDB:
					continue
				else:
					j = {}
					for attempt in range(MAX_SEASON_RETRIES):
						try:
							_increment_tmdb_counter()
							url = "https://api.themoviedb.org/3/tv/%s/season/%s?api_key=%s&language=%s&append_to_response=credits" % (tv_id, s, HARDCODED_API_KEY, lang)
							resp = urllib2.urlopen(url, timeout=4).read()
							try: j = json.loads(resp)
							except Exception:
								try: j = json.loads(resp.decode("utf-8"))
								except Exception: j = {}
							break
						except Exception as e:
							if attempt < MAX_SEASON_RETRIES - 1: time.sleep(1)
							else: continue

					if j.get("episodes"):
						cleaned_season_data = _clean_season_json(j)
						_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, cleaned_season_data)
						j = cleaned_season_data
					else:
						_db_set_season_data(config.plugins.dreammediainfo.db_path.value, ck_season_data, {"episodes": []}); continue

				for ep in reversed(j.get("episodes", [])):
					episodesCount +=1
					name_n = _norm(ep.get("name") or "")
					over_n = _norm(ep.get("overview") or "")
					r1 = difflib.SequenceMatcher(None, text_norm, name_n).ratio() if name_n else 0
					r2 = difflib.SequenceMatcher(None, text_norm, over_n).ratio() if over_n else 0

					if alternative_name and r1 < MATCH_THRESHOLD:
						alt_text_norm = _norm(alternative_name)
						alt_ck_match = "%s|%s" % (tv_id, alt_text_norm[:120])
						r1 = difflib.SequenceMatcher(None, alt_text_norm, name_n).ratio() if name_n else 0
						if r1 >= MATCH_THRESHOLD: text_norm, ck_match = alt_text_norm, alt_ck_match

					if r1 < MATCH_THRESHOLD and raw_epg_short.startswith("Episode ") and year:
						year_tmdb = (ep.get("air_date") or "")[:4]
						if str(year) == str(year_tmdb):
							new_raw_epg_short = raw_epg_short.replace("Episode ", "Folge ")
							short_text_norm = _norm(new_raw_epg_short)
							r1 = difflib.SequenceMatcher(None, short_text_norm, name_n).ratio() if name_n else 0

					current_max_r = max(r1, r2)
					if (str(text_norm).startswith(str(name_n)) and len(name_n)> 5):
						current_max_r = max(current_max_r, 0.85)

					if str(tv_id) == "13945" and str(name_n).startswith("folge ") and (str(name_n).endswith(" " + str(text_norm)) and len(text_norm)>5):
						log("use episode by endswith", name_n, current_max_r, text_norm, tv_id)
						current_max_r = max(current_max_r, 1.0)

					se = "S%02dE%02d" % (s, ep.get("episode_number", 0))

					if current_max_r > max_score:
						max_score = current_max_r
						best_match_se = se
						season_cast_string = j.get("season_cast_string","")
						best_ep_title = ep.get("name","")
					if max_score >= 1.0: break

			if max_score >= 1.0: break

		if max_score > MATCH_THRESHOLD:
			if not readOnlyFromDB:
				_db_set_match(config.plugins.dreammediainfo.db_path.value, ck_match, best_match_se)
			return best_match_se, best_ep_title, season_cast_string

		lang_list = config.plugins.dreammediainfo.api_langs.value.split(",")
		ck = "%s|%s" % (tv_id, lang_list[0])
		series_data, _ = _db_get(config.plugins.dreammediainfo.db_path.value, ck)

		if series_data:
			num_seasons = series_data.get("number_of_seasons", 0)
			if num_seasons > 0:
				last_season_num = num_seasons
				se = "S%02d" % last_season_num
				return se, "", ""

		return "", "", ""

