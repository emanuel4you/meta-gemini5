# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _

import random
from six.moves import http_cookiejar
import gzip
import re
import json
import six
from six.moves import urllib_request, urllib_parse, urllib_error, urllib_response
import socket
import time

class ResolverError(Exception):
    pass

class HttpResponse:
	def __init__(self, response):
		self._response = response
		self._nodecode = False
	
	@property
	def content(self):
		html = self._response.read()
		encoding = None
		try:
			if self._response.headers['content-encoding'].lower() == 'gzip':
				html = gzip.GzipFile(fileobj=six.BytesIO(html)).read()
		except:
			pass

		if self._nodecode:
			return html

		try:
			content_type = self._response.headers['content-type']
			if 'charset=' in content_type:
				encoding = content_type.split('charset=')[-1]
		except:
			pass

		if encoding is None:
			epattern = r'<meta\s+http-equiv="Content-Type"\s+content="(?:.+?);\s+charset=(.+?)"'
			epattern = epattern.encode('utf8') if six.PY3 else epattern
			r = re.search(epattern, html, re.IGNORECASE)
			if r:
				encoding = r.group(1).decode('utf8') if six.PY3 else r.group(1)

		if encoding is not None:
			html = html.decode(encoding, errors='ignore')
		else:
			html = html.decode('ascii', errors='ignore') if six.PY3 else html
		return html

class Net:
	_cj = http_cookiejar.LWPCookieJar()
	_proxy = None
	_user_agent = 'Mozilla/5.0 (Windows NT 6.3; rv:36.0) Gecko/20100101 Firefox/36.0'
	_http_debug = False
	
	def __init__(self, cookie_file='', proxy='', user_agent='', ssl_verify=True, http_debug=False):
		pass
		
	def http_GET(self, url, headers={}, compression=True, redirect=True):
		return self._fetch(url, headers=headers, compression=compression, redirect=redirect)
		
	def http_POST(self, url, form_data, headers={}, compression=True, jdata=False, redirect=True):
		return self._fetch(url, form_data, headers=headers, compression=compression, jdata=jdata, redirect=redirect)
		 
	def http_HEAD(self, url, headers={}):
		request = urllib_request.Request(url)
		request.get_method = lambda: 'HEAD'
		request.add_header('User-Agent', self._user_agent)
		for key in headers:
			request.add_header(key, headers[key])
		response = urllib_request.urlopen(request)
		return HttpResponse(response)
	
	def http_DELETE(self, url, headers={}):
		request = urllib_request.Request(url)
		request.get_method = lambda: 'DELETE'
		request.add_header('User-Agent', self._user_agent)
		for key in headers:
			request.add_header(key, headers[key])
		response = urllib_request.urlopen(request)
		return HttpResponse(response)
		
	def _fetch(self, url, form_data={}, headers={}, compression=True, jdata=False, redirect=True):
		req = urllib_request.Request(url)
		if form_data:
			if jdata:
				form_data = json.dumps(form_data)
			elif isinstance(form_data, six.string_types):
				form_data = form_data
			else:
				form_data = urllib_parse.urlencode(form_data, True)
			form_data = form_data.encode('utf-8') if six.PY3 else form_data
			req = urllib_request.Request(url, form_data)
		req.add_header('User-Agent', self._user_agent)
		for key in headers:
			req.add_header(key, headers[key])
		if compression:
			req.add_header('Accept-Encoding', 'gzip')
		if jdata:
			req.add_header('Content-Type', 'application/json')
		host = req.host if six.PY3 else req.get_host()
		req.add_unredirected_header('Host', host)
		try:
			if not redirect:
				opener = urllib_request.build_opener(NoRedirection())
				response = opener.open(req, timeout=20)
			else:
				response = urllib_request.urlopen(req, timeout=15)
		except urllib_error.HTTPError as e:
			if e.code == 403 and 'cloudflare' in e.hdrs.get('server', ''):
				import ssl
				ctx = ssl.SSLContext(ssl.PROTOCOL_TLSv1_2)
				ctx.set_alpn_protocols(['http/1.1'])
				handlers = [urllib_request.HTTPSHandler(context=ctx)]
				opener = urllib_request.build_opener(*handlers)
				try:
					response = opener.open(req, timeout=15)
				except urllib_error.HTTPError as e:
					if e.code == 403:
						ctx = ssl.SSLContext(ssl.PROTOCOL_TLSv1_1)
						ctx.set_alpn_protocols(['http/1.1'])
						handlers = [urllib_request.HTTPSHandler(context=ctx)]
						opener = urllib_request.build_opener(*handlers)
						try:
							response = opener.open(req, timeout=15)
						except urllib_error.HTTPError as e:
							response = e
			else:
				raise

		return HttpResponse(response)

class ResolveUrl(object):
	name = 'generic'
	domains = ['localdomain']
	pattern = None
	
	net = Net()
	
	def get_media_url(self, host, media_id):
		pass
		
	def get_url(self, host, media_id):
		pass
		 
	def get_host_and_id(self, url):
		r = re.search(self.pattern, url, re.I)
		if r:
			return r.groups()
		else:
			return False
			
	def valid_url(self, url, host):
		if isinstance(host, six.string_types):
			host = host.lower()

		if url:
			return re.search(self.pattern, url, re.I) is not None
		else:
			return any(host in domain.lower() for domain in self.domains)
			
	def _get_host(self, host):
		if '.' not in host:
			for domain in self.domains:
				if host in domain:
					return domain

		return host
		
	def _default_get_url(self, host, media_id, template=None):
		if template is None:
			template = 'http://{host}/embed-{media_id}.html'
		host = self._get_host(host)
		return template.format(host=host, media_id=media_id)
