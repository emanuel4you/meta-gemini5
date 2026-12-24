# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminicomm.gcommplaylist import ParseM3UPlaylist
from Plugins.GP5.gemininetcast.netcastupnp import *

from Components.ResourceManager import resourcemanager
from Plugins.SystemPlugins.UPnP.UPnPCore import removeUPnPDevice

def UpnpStart(server):
	cp = resourcemanager.getResource("UPnPControlPoint")
	#from coherence.upnp.core.uuid import UUID
	hostname=getHostname()
	uuid='coherence_playlist_' + hostname
	if cp:
		removeUPnPDevice(uuid, cp)
		cp.registerServer(PlaylistStore, name="Playlist-"+hostname, uuid=uuid, netcastserver=server)
		
#def UpnpStop():
#	hostname=getHostname()
#	uuid='coherence_playlist_' + hostname
#	removeUPnPDevice()

class PlaylistStore(AbstractBackendStore):
	implements = ['MediaServer']

	def __init__(self, server, **kwargs):
		AbstractBackendStore.__init__(self, server, **kwargs)
		self.name = kwargs.get('name')
		self.netcastServer=kwargs.get('netcastserver')
		self.refresh=3600#1h
		self.init_completed()

	def __repr__(self):
		return self.__class__.__name__

	def upnp_init(self):
		self.current_connection_id = None
		if self.server:
			self.server.connection_manager_server.set_variable(
				0,
				'SourceProtocolInfo',
				sourceupnplist,
				default=True,
			)
			
			#Samsung TVs are special...
			self.server.content_directory_server.register_vendor_variable(
				'X_FeatureList',
				evented='no',
				data_type='string',
				default_value="")

			self.server.content_directory_server.register_vendor_action(
				'X_GetFeatureList', 'optional',
				(('FeatureList', 'out', 'X_FeatureList'),),
				needs_callback=False)

		root_item = Container(None,ROOT_CONTAINER_ID)
		self.set_root_item(root_item)
		self.retrieveList(root_item)
	
	def retrieveList(self, parent):
		for x in self.netcastServer:
			#Log.e(x.name)
			item = myLazyContainer(parent,x.name,self.refresh,self.retrieveContainers,
				suburl=x.url,
				imageurl=x.dynPicUrl
				)
			parent.add_child(item)
			
	def retrieveContainers(self, parent, kwargs=None):
		#Log.e(parent)
		dfr = defer.Deferred()
		dfr.addCallback(self.__parsePL)
		dfr.callback(parent)
		return dfr
		
	def __parsePL(self, parent):
		url=parent.childrenRetriever_params.get('kwargs',{}).get('suburl')

		data=None
		if url.startswith("file://"):#Statisches File
			data=CreateFileToBytes(url[7:])
		else:
			res=simpleDownloadnoThread(url)# Als Download
			if res:
				data=res.decode("utf-8", "replace")
		if data:
			try:
				plylist, GroupTitleFound=ParseM3UPlaylist(data,parent)
				Log.i(len(plylist))
				self.__createPlaylistMenu(plylist,parent)
			except Exception as e:
				Log.e(e)
			#Test
			#item = myBackendItem(parent,"teststream", "https://download.ted.com/products/167550.mp4?apikey=172BB350-0205", 'video/mp4',description="bla")
			#parent.add_child(item,external_id=10000)
		else:
			Log.e('no data')

	def __createPlaylistMenu(self, streamlist, parent):
		retlist=[]
		singlelist=[]
		grouplist={}
		count=0
		for x in streamlist:
			if gpconfset.gemininetcast.hls_render.getValue():
				pitem=myBackendItem(parent, x.name, x.url,'video/mp4',
					imageurl=x.dynPicUrl,
					proxy=StreamlinkProxy,
					serverurlbase=self.server.urlbase,
					hlsstream=x.url
				)
			else:
				pitem=myBackendItem(parent, x.name, x.url, "video/mp4",
					imageurl=x.dynPicUrl
				)

			groupname=x.metadata.get('TVG-Group')
			if groupname:
				if groupname not in grouplist:
					count+=1
					ditem = myContainer(parent, groupname, count, sort='name',
						cover=GCOMM_IMAGES + "folder_genre.svg",
						serverurlbase=self.server.urlbase
					)
					parent.add_child(ditem, external_id=ditem.external_id)
					grouplist[groupname]=ditem
				if groupname in grouplist:
					pitem.genres=[groupname,]
					grouplist[groupname].add_child(pitem)
			else:
				count+=1
				parent.add_child(pitem,external_id=str(count))
