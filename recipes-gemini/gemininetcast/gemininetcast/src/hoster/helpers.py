# -*- coding: utf-8 -*-

import base64
import re
import six
#import xbmcgui
import jsunpack#, unjuice, unjuice2
from six.moves import urllib_parse, urllib_request, urllib_error
import common
from resolver import ResolverError

PY2 = six.PY2
PY3 = six.PY3

def get_hidden(html, form_id=None, index=None, include_submit=True):
	hidden = {}
	if form_id:
		pattern = r'''<form [^>]*(?:id|name)\s*=\s*['"]?%s['"]?[^>]*>(.*?)</form>''' % (form_id)
	else:
		pattern = '''<form[^>]*>(.*?)</form>'''

	html = cleanse_html(html)

	for i, form in enumerate(re.finditer(pattern, html, re.DOTALL | re.I)):
		common.logger.log(form.group(1))
		if index is None or i == index:
			for field in re.finditer('''<input [^>]*type=['"]?hidden['"]?[^>]*>''', form.group(1)):
				match = re.search(r'''name\s*=\s*['"]([^'"]+)''', field.group(0))
				match1 = re.search(r'''value\s*=\s*['"]([^'"]*)''', field.group(0))
				if match and match1:
					hidden[match.group(1)] = match1.group(1)

			if include_submit:
				match = re.search('''<input [^>]*type=['"]?submit['"]?[^>]*>''', form.group(1))
				if match:
					name = re.search(r'''name\s*=\s*['"]([^'"]+)''', match.group(0))
					value = re.search(r'''value\s*=\s*['"]([^'"]*)''', match.group(0))
					if name and value:
						hidden[name.group(1)] = value.group(1)

	common.logger.log_debug('Hidden fields are: %s' % (hidden))
	return hidden
	
def pick_source(sources, auto_pick=None):
	if len(sources) > 0:
		return sources[0][1]
	return None

def append_headers(headers):
	return '|||%s' % '&'.join(['%s=%s' % (key, urllib_parse.quote_plus(headers[key])) for key in headers])
	
def get_packed_data(html):
	packed_data = ''
	for match in re.finditer(r'''(eval\s*\(function\(p,a,c,k,e,.*?)</script>''', html, re.DOTALL | re.I):
		r = match.group(1)
		t = re.findall(r'(eval\s*\(function\(p,a,c,k,e,)', r, re.DOTALL | re.IGNORECASE)
		if len(t) == 1:
			if jsunpack.detect(r):
				packed_data += jsunpack.unpack(r)
		else:
			t = r.split('eval')
			t = ['eval' + x for x in t if x]
			for r in t:
				if jsunpack.detect(r):
					packed_data += jsunpack.unpack(r)
	return packed_data

def get_juiced_data(html):
	juiced_data = ''
	for match in re.finditer(r'(JuicyCodes\.Run.+?[;\n<])', html, re.DOTALL | re.I):
		if unjuice.test(match.group(1)):
			juiced_data += unjuice.run(match.group(1))

	return juiced_data


def get_juiced2_data(html):
	juiced_data = ''
	for match in re.finditer(r'(_juicycodes\(.+?[;\n<])', html, re.DOTALL | re.I):
		if unjuice2.test(match.group(1)):
			juiced_data += unjuice2.run(match.group(1))

	return juiced_data

def sort_sources_list(sources):
	if len(sources) > 1:
		try:
			sources.sort(key=lambda x: int(re.sub(r"\D", "", x[0])), reverse=True)
		except:
			common.logger.log_debug(r'Scrape sources sort failed |int(re.sub("\D", "", x[0])|')
			try:
				sources.sort(key=lambda x: re.sub("[^a-zA-Z]", "", x[0].lower()))
			except:
				common.logger.log_debug('Scrape sources sort failed |re.sub("[^a-zA-Z]", "", x[0].lower())|')
	return sources
	
def parse_sources_list(html):
	sources = []
	r = re.search(r'''['"]?sources['"]?\s*:\s*\[(.*?)\]''', html, re.DOTALL)
	if r:
		sources = [(match[1], match[0].replace(r'\/', '/')) for match in re.findall(r'''['"]?file['"]?\s*:\s*['"]([^'"]+)['"][^}]*['"]?label['"]?\s*:\s*['"]([^'"]*)''', r.group(1), re.DOTALL)]
	return sources
	
def parse_html5_source_list(html):
	label_attrib = 'type' if not re.search(r'''<source\s+src\s*=.*?data-res\s*=.*?/\s*>''', html) else 'data-res'
	sources = [(match[1], match[0].replace(r'\/', '/')) for match in re.findall(r'''<source\s+src\s*=\s*['"]([^'"]+)['"](?:.*?''' + label_attrib + r'''\s*=\s*['"](?:video/)?([^'"]+)['"])''', html, re.DOTALL)]
	return sources

def parse_smil_source_list(smil):
	sources = []
	base = re.search(r'base\s*=\s*"([^"]+)', smil).groups()[0]
	for i in re.finditer(r'src\s*=\s*"([^"]+)(?:"\s*(?:width|height)\s*=\s*"([^"]+))?', smil):
		label = 'Unknown'
		if (len(i.groups()) > 1) and (i.group(2) is not None):
			label = i.group(2)
		sources += [(label, '%s playpath=%s' % (base, i.group(1)))]
	return sources
	
def scrape_subtitles(html, rurl='', scheme='http', patterns=None, generic_patterns=True):
	return {}
	
def scrape_sources(html, result_blacklist=None, scheme='http', patterns=None, generic_patterns=True):
	if patterns is None:
		patterns = []

	def __parse_to_list(_html, regex):
		_blacklist = ['.jpg', '.jpeg', '.gif', '.png', '.js', '.css', '.htm', '.html', '.php', '.srt', '.sub', '.xml', '.swf', '.vtt', '.mpd']
		_blacklist = set(_blacklist + result_blacklist)
		streams = []
		labels = []
		for r in re.finditer(regex, _html, re.DOTALL):
			match = r.groupdict()
			stream_url = match['url'].replace('&amp;', '&')
			file_name = urllib_parse.urlparse(stream_url[:-1]).path.split('/')[-1] if stream_url.endswith("/") else urllib_parse.urlparse(stream_url).path.split('/')[-1]
			label = match.get('label', file_name)
			if label is None:
				label = file_name
			blocked = not file_name or any(item in file_name.lower() for item in _blacklist) or any(item in label for item in _blacklist)
			if stream_url.startswith('//'):
				stream_url = scheme + ':' + stream_url
			if '://' not in stream_url or blocked or (stream_url in streams) or any(stream_url == t[1] for t in source_list):
				continue
			labels.append(label)
			streams.append(stream_url)

		matches = zip(labels, streams) if six.PY2 else list(zip(labels, streams))
		if matches:
			common.logger.log_debug('Scrape sources |%s| found |%s|' % (regex, matches))
		return matches

	if result_blacklist is None:
		result_blacklist = []
	elif isinstance(result_blacklist, str):
		result_blacklist = [result_blacklist]

	html = html.replace(r"\/", "/")
	html += get_packed_data(html)

	source_list = []
	if generic_patterns or not patterns:
		source_list += __parse_to_list(html, r'''["']?label\s*["']?\s*[:=]\s*["']?(?P<label>[^"',]+)["']?(?:[^}\]]+)["']?\s*file\s*["']?\s*[:=,]?\s*["'](?P<url>[^"']+)''')
		source_list += __parse_to_list(html, r'''["']?\s*(?:file|src)\s*["']?\s*[:=,]?\s*["'](?P<url>[^"']+)(?:[^}>\]]+)["']?\s*label\s*["']?\s*[:=]\s*["']?(?P<label>[^"',]+)''')
		source_list += __parse_to_list(html, r'''video[^><]+src\s*[=:]\s*['"](?P<url>[^'"]+)''')
		source_list += __parse_to_list(html, r'''source\s+src\s*=\s*['"](?P<url>[^'"]+)['"](?:.*?res\s*=\s*['"](?P<label>[^'"]+))?''')
		source_list += __parse_to_list(html, r'''["'](?:file|url)["']\s*[:=]\s*["'](?P<url>[^"']+)''')
		source_list += __parse_to_list(html, r'''param\s+name\s*=\s*"src"\s*value\s*=\s*"(?P<url>[^"]+)''')
	for regex in patterns:
		source_list += __parse_to_list(html, regex)

	source_list = list(set(source_list))

	common.logger.log(source_list)
	source_list = sort_sources_list(source_list)

	return source_list
	
def get_media_url(
		url, result_blacklist=None, subs=False,
		patterns=None, generic_patterns=True,
		subs_patterns=None, generic_subs_patterns=True,
		referer=True, redirect=True, verifypeer=True):
	if patterns is None:
		patterns = []
	if subs_patterns is None:
		subs_patterns = []
	scheme = urllib_parse.urlparse(url).scheme
	if result_blacklist is None:
		result_blacklist = []
	elif isinstance(result_blacklist, str):
		result_blacklist = [result_blacklist]

def get_redirect_url(url, headers={}, form_data=None):
	class NoRedirection(urllib_request.HTTPRedirectHandler):
		def redirect_request(self, req, fp, code, msg, headers, newurl):
			return None

	if form_data:
		if isinstance(form_data, dict):
			form_data = urllib_parse.urlencode(form_data)
		request = urllib_request.Request(url, six.b(form_data), headers=headers)
	else:
		request = urllib_request.Request(url, headers=headers)

	opener = urllib_request.build_opener(NoRedirection())
	try:
		response = opener.open(request, timeout=20)
	except urllib_error.HTTPError as e:
		response = e
	return response.headers.get('location') or url
