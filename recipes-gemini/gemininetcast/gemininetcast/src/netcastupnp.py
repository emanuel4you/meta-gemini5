# -*- coding: utf-8 -*-
try:
	from Plugins.GP5.geminicomm.gcommtools import *
	ENIGMA2FOUND=True
except:
	from coherence.backends.netcastutils import *
	ENIGMA2FOUND=False
	
try:
	import streamlink as livestreamer
except:
	import livestreamer

try:
	from yt_dlp import YoutubeDL as myYoutubeDL
	YT_DLPFOUND=True
except:
	YT_DLPFOUND=False

from coherence.backend import AbstractBackendStore, Container, ROOT_CONTAINER_ID, BackendItem, LazyContainer
from coherence.upnp.core import DIDLLite
from coherence.upnp.core import utils

from twisted.web.resource import Resource
from twisted.web.static import NoRangeStaticProducer, StaticProducer
from twisted.internet import threads
from twisted.internet import defer
from twisted.web import server,http
from twisted.python.failure import Failure

def to_bytes(x):
	if isinstance(x, bytes):
		return x

	if isinstance(x, str):
		try:
			return x.encode('ascii')
		except UnicodeEncodeError:
			new_x = x.encode('ascii', errors='replace')
	try:
		return str(x).encode('ascii')
	except UnicodeEncodeError:
		new_x = str(x).encode('ascii', errors='replace')

	return new_x

def convertString(val):
	#return str(string).encode('utf-8', 'replace')
	return to_bytes(val).decode('utf-8', errors='ignore')
	
def encodeString(val):
	try:
		if isinstance(val,list):
			return ','.join(map(str,val))
		if isinstance(val,str):
			return str(val).encode('utf-8',  errors='ignore')
	except Exception as e:
		Log.e(e)
	return val

sourceupnplist=[
	'rtsp-rtp-udp:*:video/mpeg:*',
	'rtsp-rtp-udp:*:audio/mpeg:*',
	'http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_TN',
	'http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_SM',
	'http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_MED',
	'http-get:*:image/jpeg:DLNA.ORG_PN=JPEG_LRG',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_HD_50_AC3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_HD_60_AC3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_HP_HD_AC3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_HD_AAC_MULT5_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_HD_AC3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_HD_MPEG1_L3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_SD_AAC_MULT5_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_SD_AC3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=AVC_TS_MP_SD_MPEG1_L3_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_PS_NTSC',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_PS_PAL',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_TS_HD_NA_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_TS_SD_NA_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG_TS_SD_EU_ISO',
	'http-get:*:video/mpeg:DLNA.ORG_PN=MPEG1',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_MP_SD_AAC_MULT5',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_MP_SD_AC3',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_CIF15_AAC_520',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_CIF30_AAC_940',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_L31_HD_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_L32_HD_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_BL_L3L_SD_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_HP_HD_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_MP_HD_1080i_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=AVC_MP4_MP_HD_720p_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=MPEG4_P2_MP4_ASP_AAC',
	'http-get:*:video/mp4:DLNA.ORG_PN=MPEG4_P2_MP4_SP_VGA_AAC',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_HD_50_AC3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_HD_50_AC3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_HD_60_AC3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_HD_60_AC3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_HP_HD_AC3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_AAC_MULT5',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_AAC_MULT5_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_AC3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_AC3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_MPEG1_L3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_HD_MPEG1_L3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_AAC_MULT5',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_AAC_MULT5_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_AC3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_AC3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_MPEG1_L3',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=AVC_TS_MP_SD_MPEG1_L3_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_HD_NA',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_HD_NA_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_SD_EU',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_SD_EU_T',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_SD_NA',
	'http-get:*:video/vnd.dlna.mpeg-tts:DLNA.ORG_PN=MPEG_TS_SD_NA_T',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVSPLL_BASE',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVSPML_BASE',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVSPML_MP3',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVMED_BASE',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVMED_FULL',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVMED_PRO',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVHIGH_FULL',
	'http-get:*:video/x-ms-wmv:DLNA.ORG_PN=WMVHIGH_PRO',
	'http-get:*:video/3gpp:DLNA.ORG_PN=MPEG4_P2_3GPP_SP_L0B_AAC',
	'http-get:*:video/3gpp:DLNA.ORG_PN=MPEG4_P2_3GPP_SP_L0B_AMR',
	'http-get:*:audio/mpeg:DLNA.ORG_PN=MP3',
	'http-get:*:audio/x-ms-wma:DLNA.ORG_PN=WMABASE',
	'http-get:*:audio/x-ms-wma:DLNA.ORG_PN=WMAFULL',
	'http-get:*:audio/x-ms-wma:DLNA.ORG_PN=WMAPRO',
	'http-get:*:audio/x-ms-wma:DLNA.ORG_PN=WMALSL',
	'http-get:*:audio/x-ms-wma:DLNA.ORG_PN=WMALSL_MULT5',
	'http-get:*:audio/mp4:DLNA.ORG_PN=AAC_ISO_320',
	'http-get:*:audio/3gpp:DLNA.ORG_PN=AAC_ISO_320',
	'http-get:*:audio/mp4:DLNA.ORG_PN=AAC_ISO',
	'http-get:*:audio/mp4:DLNA.ORG_PN=AAC_MULT5_ISO',
	'http-get:*:audio/L16;rate=44100;channels=2:DLNA.ORG_PN=LPCM',
	'http-get:*:image/jpeg:*',
	'http-get:*:video/avi:*',
	'http-get:*:video/divx:*',
	'http-get:*:video/x-matroska:*',
	'http-get:*:video/mpeg:*',
	'http-get:*:video/mp4:*',
	'http-get:*:video/x-ms-wmv:*',
	'http-get:*:video/x-msvideo:*',
	'http-get:*:video/x-flv:*',
	'http-get:*:video/x-tivo-mpeg:*',
	'http-get:*:video/quicktime:*',
	'http-get:*:audio/mp4:*',
	'http-get:*:audio/x-wav:*',
	'http-get:*:audio/x-flac:*',
	'http-get:*:application/ogg:*'
]

#------------------------------Container----------------------------------

def _getchildren(self, start=0, end=0):
	if self.mysorted=='name':
		self.children=sorted(self.children, key=lambda x: x.name.lower())
	elif self.mysorted=='freesort':
		self.children=sorted(self.children, key=lambda x: x.freesort, reverse=True)
	if end != 0:
		return self.children[start:end]
	return self.children[start:]
	
class myContainer(Container):
	def __init__(self, parent, name, ID, **kwargs):
		Container.__init__(self, parent, convertString(name))
		self.mysorted = kwargs.get("sort")
		self._name=name
		self.store = parent.store
		self.external_id = ID
		
		#Beschreibung
		self.description=kwargs.get("description")
		#Datum
		self.date=kwargs.get("date", " ")
		#Genre
		self.genres=kwargs.get("genres")
		#wenn Bild eine URL ist
		self.imageurl=kwargs.get("imageurl")
		#wenn Bild statisch ist
		self.cover=kwargs.get("cover")
		self.serverurlbase=kwargs.get("serverurlbase")
		
	def get_children(self, start=0, end=0):
		if self.mysorted=='name':
			self.children=sorted(self.children, key=lambda x: x.name.lower())
		elif self.mysorted=='freesort':
			self.children=sorted(self.children, key=lambda x: x.freesort, reverse=True)
		if end != 0:
			return self.children[start:end]
		return self.children[start:]

	def get_item(self):
		if self.item is None:
			self.item = DIDLLite.Container(self.storage_id, self.parent_id, self.name)
			
			self.item.date = self.date
			if self.description:
				self.item.description=convertString(self.description)
				
			if self.imageurl:
				self.item.albumArtURI=str(self.imageurl)
			elif self.cover and self.serverurlbase:
				_, ext = os.path.splitext(self.cover)
				self.item.albumArtURI=''.join((self.serverurlbase+"/", str(self.storage_id), '?cover', str(ext)))
		self.item.childCount = len(self.children)
		return self.item

class myLazyContainer(LazyContainer):
	def __init__(self, parent, name, refresh=None, getContainerItemList=None, **kwargs):
		LazyContainer.__init__(self, parent, convertString(name), None, refresh, getContainerItemList, kwargs=kwargs)
		self._name=name
		self.freesort=0
		#Sortierung
		Container.get_children = _getchildren
		Container.mysorted = kwargs.get("sort")
		#Beschreibung
		self.description=kwargs.get("description")
		#Datum
		self.date=kwargs.get("date", " ")
		#Genre
		self.genre=kwargs.get("genre")
		#wenn Bild eine URL ist
		self.imageurl=kwargs.get("imageurl")
		#wenn Bild statisch ist
		self.cover=kwargs.get("cover")
		self.serverurlbase=kwargs.get("serverurlbase")

	def get_item(self):
		if self.item is None:
			self.item = DIDLLite.Container(self.get_id(), self.parent.get_id(), self._name, restricted=True)
			if self.description:
				self.item.description=convertString(self.description)
			if self.genre:
				self.item.genre = self.genre
			self.item.date=self.date

			if self.imageurl:
				self.item.albumArtURI=str(self.imageurl)
			elif self.cover and self.serverurlbase:
				_, ext = os.path.splitext(self.cover)
				self.item.albumArtURI=''.join((self.serverurlbase+"/", str(self.storage_id), '?cover', str(ext)))

		return self.item

	def update_children(self, new_children, old_children):#Routine nicht bei Cohen3
		children_to_be_removed = {}
		children_to_be_replaced = {}
		children_to_be_added = {}

		# Phase 1
		# let's classify the item between items to be removed,
		# to be updated or to be added
		for id, item in list(old_children.items()):
			children_to_be_removed[id] = item
		for id, item in list(new_children.items()):
			if id in old_children:
				# print(id, 'already there')
				children_to_be_replaced[id] = old_children[id]
				del children_to_be_removed[id]
			else:
				children_to_be_added[id] = new_children[id]

		# Phase 2
		# Now, we remove, update or add the relevant items
		# to the list of items
		
		# Remove relevant items from Container children
		for id, item in list(children_to_be_removed.items()):
			self.remove_child(item, external_id=id, update=False)
		# Update relevant items from Container children
		for id, item in list(children_to_be_replaced.items()):
			old_item = item
			new_item = new_children[id]
			replaced = False
			if hasattr(old_item, 'replace_by'):
				replaced = old_item.replace_by(new_item)
			if replaced is False:
				# print('No replacement possible:
				#       we remove and add the item again')
				self.remove_child(old_item, external_id=id, update=False)
				self.add_child(new_item, external_id=id, update=False)
		# Add relevant items to COntainer children
		for id, item in list(children_to_be_added.items()):
			self.add_child(item, external_id=id, update=False)

		self.update_id += 1

	def get_children(self, start=0, request_count=0):#Routine nicht bei Cohen3
		current_time = time.time()
		delay_since_last_updated = current_time - self.last_updated
		period = self.refresh
		if (period > 0) and (delay_since_last_updated > period):
			Log.i("Last update is older than %d s -> update data" % period)
			self.childrenRetrievingNeeded = True

		if self.childrenRetrievingNeeded is True:
			return self.retrieve_all_children(start, request_count)
		return Container.get_children(self, start, request_count)

#-----------------------------------Item---------------------------------

class myBackendItem(BackendItem):
	def __init__(self, parent, name, url, mimetype, **kwargs):
		BackendItem.__init__(self)
		self.parent = parent
		self.name = name
		self.stream_url = url
		self.mimetype = mimetype
		self.item = None

		self.freesort = kwargs.get("freesort",0)
		self.date=kwargs.get("date", " ")
		self.description=kwargs.get("description")
		self.genre=kwargs.get("genre")
		self.imageurl=kwargs.get("imageurl")
		self.type=kwargs.get("typ")
		self.proxy=kwargs.get("proxy")
		self.serverurlbase=kwargs.get("serverurlbase")
		self.proxyUrlFunction=kwargs.get("proxyUrlFunction")

		if self.proxy and self.serverurlbase:
			self.location = self.proxy(url,parent,mimetype,kwargs)

	def get_item(self):
		#Log.e()
		if self.item is None:
			if self.mimetype.startswith('video/'):
				self.item = DIDLLite.VideoItem(self.storage_id, self.parent.get_id(), self.name, restricted=True)
			else:
				self.item = DIDLLite.AudioItem(self.storage_id, self.parent.get_id(), self.name, restricted=True)

			protocol = 'http-get'
			#if self.stream_url.startswith('rtsp://'):
			#	protocol = 'rtsp-rtp-udp'

			if self.proxy and self.serverurlbase:#wenn es einen Proxy gibt
				url=self.serverurlbase +"/" + str(self.storage_id)
				res = DIDLLite.Resource(url, '%s:*:%s:*' %(protocol,self.mimetype))
			else:
				if self.proxyUrlFunction:#wenn nur die URL angepasst werden muss
					res = DIDLLite.Resource(self.proxyUrlFunction(self.stream_url), '%s:*:%s:*' %(protocol,self.mimetype))
				else:
					res = DIDLLite.Resource(self.stream_url, '%s:*:%s:*' %(protocol,self.mimetype))
			
			if self.imageurl:
				self.item.albumArtURI=str(self.imageurl)
			elif self.cover and self.serverurlbase:
				_, ext = os.path.splitext(self.cover)
				self.item.albumArtURI=''.join((self.serverurlbase+"/", str(self.storage_id), '?cover', str(ext)))
				
			if self.description:
				self.item.description=convertString(self.description)
				#self.item.longDescription=self.item.description
			if self.genre:
				self.item.genre = self.genre
			self.item.date=self.date
			
			#res.duration = self.duration
			res.size = 0 #None
			self.item.res.append(res)
		return self.item

#-----------------------------------Proxys---------------------------------

def myhelprender(self, request):
	if self.port == 80:
		host = self.host
	else:
		host = self.host + b':' + to_bytes(self.port)
	request.requestHeaders.setRawHeaders(b'host', [host])

	request.content.seek(0, 0)
	qs = urllib.parse.urlparse(request.uri)[4]
	if qs == '':
		qs = self.qs
	if qs:
		rest = self.path + '?' + qs
	else:
		rest = self.path
	#Log.e(request.uri)
	#print(request.getAllHeaders())
	clientFactory = self.proxyClientFactoryClass(request.method, rest, request.clientproto, request.getAllHeaders(), request.content.read(), request)
	self.reactor.connectTCP(self.host, self.port, clientFactory)
	return server.NOT_DONE_YET

class myProxyStream(utils.ReverseProxyUriResource):
	stream_url = None

	def __init__(self, uri, parent, mimetype, kwargs):
		self.connection=None
		self.parent = parent
		self.useragent=to_bytes(kwargs.get("useragent",""))
		self.mimetype=to_bytes(mimetype)
		self.proxyUrlFunction=kwargs.get("proxyUrlFunction")
		self.stream_url=None
		self._u=uri

	def requestFinished(self, result):
		if self.connection is not None:
			self.connection.transport.loseConnection()

	def render(self, request):
		if self.proxyUrlFunction and not self.stream_url:
			def __myParser(url):
				self.stream_url=to_bytes(self.proxyUrlFunction(url))
				utils.ReverseProxyUriResource.__init__(self, self.stream_url)
				if ENIGMA2FOUND:
					utils.ReverseProxyUriResource.render=myhelprender
				return self.render(request)
			
			dfr = defer.Deferred()
			dfr.addCallback(__myParser)
			dfr.callback(self._u)
			return server.NOT_DONE_YET

		if self.useragent:
			request.requestHeaders.setRawHeaders(b'user-agent',[self.useragent])
		if self.mimetype:
			request.requestHeaders.setRawHeaders(b'Content-Type', [self.mimetype])

		if request.clientproto == 'HTTP/1.1':
			try:
				self.connection = request.getHeader('connection')
				if self.connection:
					tokens = list(map(str.lower, self.connection.split(' ')))
					if 'close' in tokens:
						d = request.notifyFinish()
						d.addBoth(self.requestFinished)
			except Exception as e:
				Log.e(e)
		else:
			d = request.notifyFinish()
			d.addBoth(self.requestFinished)
		#Log.e(request)
		#Log.i(request.getAllHeaders())
		return utils.ReverseProxyUriResource.render(self, request)

class StreamlinkProxy(Resource):
	def __init__(self, uri, parent, mimetype, kwargs):
		Resource.__init__(self)
		
		self.mimetype=to_bytes(mimetype)
		self._u=uri
		
		self.useragent=to_bytes(kwargs.get("useragent",""))
		self.stream_quali=kwargs.get("hlsquali",'best')
		self.stream_type=kwargs.get("hlstype","hlsvariant://")#/livestreamer/plugins/streams.py
		self.proxyUrlFunction=kwargs.get("proxyUrlFunction")
		
		self.stream_hls=kwargs.get("hlsstream")
		if self.proxyUrlFunction:
			self.stream_hls=None
		
	def requestFinished(self, result):
		if hasattr(self,'connection') and self.connection is not None:
			self.connection.transport.loseConnection()

	def render_GET(self, request):
		#Log.i(request)
		#Log.i(self.stream_hls)
		#Log.i(request.getAllHeaders())
		
		if not self.stream_hls:
			self.stream_hls=self.proxyUrlFunction(self._u)
		
		def got_error(error):
			Log.e(error)
			request.setResponseCode(http.NOT_FOUND)
			request.write(b'')
			return

		def stream_opened(fd):
			producer = NoRangeStaticProducer(request, fd)
			producer.start()

		def got_streams(streams):
			#Log.e(streams)
			quali=None
			for q,stream in streams.items():
				#print(q,stream)
				if self.stream_quali==str(q):
					quali=self.stream_quali
					break

			if not quali:
				Log.e("Stream not found")
				request.setResponseCode(http.NOT_FOUND)
				request.write(b'')
				return

			if self.mimetype:
				request.requestHeaders.setRawHeaders(b'Content-Type', [self.mimetype])
			if self.useragent:
				request.requestHeaders.setRawHeaders(b'user-agent',[self.useragent])
			request.setResponseCode(http.OK)

			if request.method == b'HEAD':
				request.write(b'')
				return

			Log.i("open streamquali %s" %quali)
			#streams[quali].duration=10
			d_get_streams = threads.deferToThread(streams[quali].open)
			d_get_streams.addCallback(stream_opened)
			#d_get_streams = request.notifyFinish()
			#d_get_streams.addBoth(self.requestFinished)
		
		#Log.e(self.stream_hls)
		cmd=self.stream_type + self.stream_hls
		#Log.e(cmd)

		d_get_streams = threads.deferToThread(livestreamer.streams,cmd)
		d_get_streams.addCallback(got_streams)
		d_get_streams.addErrback(got_error)
		return server.NOT_DONE_YET
