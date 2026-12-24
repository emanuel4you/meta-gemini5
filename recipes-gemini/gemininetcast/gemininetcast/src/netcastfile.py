# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _
from Plugins.GP5.geminilocale.gLocale import ArchBox
from .netcasttools import *

FAVORITEFILEBIN="/etc/enigma2/netcastfavo.bin"
DREAMNETCASTFAVO="/etc/enigma2/netcastfavo.json"

def getMainlist():
	mlist=[]
	ditem=CDirItem(None,_("Favorites Live"))
	ditem.ID="favouriteslist_live"
	ditem.staticPic="folder_favo_live.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Favorites Video"))
	ditem.ID="favouriteslist_video"
	ditem.staticPic="folder_favo_video.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Favorites Music"))
	ditem.ID="favouriteslist_music"
	ditem.staticPic="folder_favo_music.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Favorites Series"))
	ditem.ID="favouriteslist_series"
	ditem.staticPic="folder_favo_serie.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Favorites Channels"))
	ditem.ID="favouriteslist_channels"
	ditem.staticPic="folder_favo_channel.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Favorites Genres"))
	ditem.ID="favouriteslist_genre"
	ditem.staticPic="folder_favo_genre.svg"
	mlist.append(ditem)
	
	ditem=CDirItem(None,_("Playlists"))
	ditem.ID="favouriteslist_playlists"
	ditem.staticPic="folder_favo_playlist.svg"
	ditem.metadata["Description"]=_("Your playlists from folder '/data/Netcast'")
	mlist.append(ditem)

	return mlist
#--------------------Playlist-------------

def readPlaylistFolder():
	#Log.e()
	plist=[]
	for x in crawlDirectory(NETCASTPLAYLISTFOLDER,".*\.m3u*"):
		filename=os.path.join(x[0],x[1])
		if not os.path.isdir(filename):
			item=CFileItem(filename,cutExtension(x[1]))
			item.ID="playlist"
			item.metadata['Description']=_("From playlist folder loaded")
			item.mediatype=item.ID
			item.staticPicFolder=GNETCAST_IMAGES
			item.staticPic="playlist.svg"
			img_jpg=NETCASTPLAYLISTFOLDER+"/"+item.name+".jpg"
			img_png=NETCASTPLAYLISTFOLDER+"/"+item.name+".png"
			if pathExists(img_jpg):
				item.dynPicPath=img_jpg
			elif pathExists(img_png):
				item.dynPicPath=img_png
			plist.append(item)
	return plist

#--------------------Server-Liste-------------

def readServerList():
	cachedir=GetGeminiCachdir()

	def _parseServerEntrys(jdata,Setserverid,Setmediatype=None):
		name=jdata.get('name')
		
		username=jdata.get('Username')
		password=jdata.get('Password')
		
		url=jdata.get('mainUrl')
		attachurl=jdata.get('AttachUrl')
		urltype=jdata.get('StreamUrlType')
		useragent=jdata.get('UserAgent')
		
		tvservicetyp=jdata.get('TVServiceType',0)
		radioservicetyp=jdata.get('RadioServiceType',0)
		
		mediatype=jdata.get('mediatype')
		updatetime=jdata.get('UpdateTime',12)
		epgUpdate=jdata.get('epgUpdate')
		desc=jdata.get("desc")
		pic=jdata.get('pic')
		serverid=CleanString(jdata.get('id'))

		if ArchBox=="aarch64":
			if tvservicetyp!=eServiceReference.idDVB and tvservicetyp!=eServiceReference.idGST and tvservicetyp!=8739:#idStream
				tvservicetyp=0
		else:
			if tvservicetyp!=eServiceReference.idDVB and tvservicetyp!=eServiceReference.idGST:
				tvservicetyp=0
		
		#Server ID
		if serverid:
			serverid="netcastserver_"+serverid
		elif Setserverid:
			serverid=Setserverid
		#MediaType auslesen oder vorgeben
		if not mediatype and Setmediatype:
			mediatype=Setmediatype
		if name and mediatype and serverid:
			item=CDirItem(None,str(name))
			item.ID=str(serverid)
			item.metadata["Server-ID"]=item.ID
			item.metadata["apitype"]=jdata.get("apitype",0)
			item.items=[]
			if mediatype:
				item.mediatype=str(mediatype)
				if item.mediatype=="api":
					item.metadata["Symbol"]="state_api.svg"
				elif item.mediatype.startswith("playlist"):
					item.metadata["Symbol"]="state_pl.svg"
			if epgUpdate:
				item.metadata["epgUpdate"]=int(epgUpdate)*3600
			if desc:
				item.metadata["Description"]=str(desc)
			if url:
				item.url=str(url)
				item.metadata["StreamUrlType"]=urllib.parse.urlparse(item.url).scheme
				if urltype:
					item.metadata["StreamUrlType"]=str(urltype)
			if useragent:
				item.metadata["UserAgent"]=str(useragent)
			if tvservicetyp:
				item.metadata["TVServiceType"]=tvservicetyp
			if radioservicetyp:
				item.metadata["RadioServiceType"]=radioservicetyp
			#Pic
			if pic:
				if pic.startswith("http"):
					item.dynPicUrl=str(pic)
					picext=getUrlExtension(item.dynPicUrl)
					item.dynPicPath=cachedir + CreateMD5(md5str=item.dynPicUrl) + (picext if(picext!="") else "")
				#else:
				#	item.staticPic=str(pic)
			if item.mediatype=="api" and len(item.ID)>14:
				api=item.ID.split("_")[1]
				picfile=EXTRALIBPATH+"%s_logo.svg" %api
				if pathExists(picfile):
					if not item.dynPicPath:
						item.dynPicPath=picfile
					item.staticPic="%s_logo.svg" %api
					item.staticPicFolder=EXTRALIBPATH
				else:
					picfile=EXTRALIBPATH+"%s_logo.png" %api
					if pathExists(picfile):
						if not item.dynPicPath:
							item.dynPicPath=picfile
						item.staticPic="%s_logo.png" %api
						item.staticPicFolder=EXTRALIBPATH
						
				
			if attachurl:
				item.metadata["AttachURL"]=str(attachurl)
			if username:
				item.metadata["Username"]=str(username)
			if password:
				item.metadata["Password"]=str(password)
			if updatetime:
				item.metadata["UpdateTime"]=3600*updatetime

			#Playlisten
			if item.mediatype.startswith("playlist"):
				ext=getUrlExtension(str(url))
				if ext!=".m3u" or ext!=".m3u8" or ext!=".pls":
					ext=".m3u"
				if ext and len(ext)>3:
					item.ext=ext[1:]#Punkt abschneiden
					if item.ID:
						item.fullname=NETCASTPLAYLISTFOLDER+"/server/playlist_"+item.ID
			return item
		return None

	NETCASTSERVER.clear()
	for ndir,nfile in crawlDirectory(resolveFilename(SCOPE_CONFIG, ""),"netcastserver_"):
		fdata=readjson(filename=os.path.join(ndir,nfile))
		if fdata:
			for x in fdata.get('serverlist'):
				try:
					val=_parseServerEntrys(x,nfile.replace(".json",""))
					if val:
						NETCASTSERVER[val.ID]=val
				except Exception as e:
					Log.e(e)
	if GNETCASTDEBUG:
		Log.e("Anzahl=%d" %len(NETCASTSERVER))
		#for x in NETCASTSERVER:
		#	Log.e(x)

#--------------------Favo-Liste-------------

def readNetcastFavolist():
	del NETCASTFAVORITELIST[:]
	try:
		flist=[]
		if pathExists(FAVORITEFILEBIN):
			with open(FAVORITEFILEBIN, 'rb') as inp:
				flist=pickle.load(inp)
				
		if pathExists(DREAMNETCASTFAVO):
			tstr=readjson(filename=DREAMNETCASTFAVO)
			if tstr:
				for x in tstr.get('entrys',[]):
					if 'url' in x and 'name' in x and 'mediatype' in x:
						titem=CStreamItem()
						titem.name=str(x.get('name'))
						titem.url = str(x.get('url'))
						titem.mediatype=str(x.get('mediatype'))
						titem.metadata["Description"]=_("personal favourites")
						titem.metadata['UserFavo']=True
						titem.metadata['Live']=True
						titem.sortPara=1000+int(x.get('sort',0))
						
						if titem.mediatype.find("music")==0:
							titem.mediatype="musicbroadcast"
						if titem.mediatype.find("video")==0:
							titem.mediatype="videobroadcast"
							
						serverid=x.get('server-id')
						if serverid:
							titem.metadata["Server-ID"]=str(serverid)
						
						imageurl=x.get('imageurl')
						if imageurl and len(imageurl):
							titem.dynPicUrl = str(imageurl)
							titem.dynPicPath="/data/piconpool/netcastpicon/%s%s" %(getTVGID2Service(titem.name,asPicon=True),getUrlExtension(titem.dynPicUrl))
							
						enigmaref=x.get('enigmaref')
						if enigmaref:
							titem.EnigmaService=str(enigmaref)
						tvgid=x.get('tvg-id')
						if tvgid:
							titem.metadata["TVG-ID"]=str(tvgid)
							titem.dynPicPath="/data/piconpool/netcastpicon/%s" %(getTVGID2Service(titem.metadata["TVG-ID"],asPicon=True))
						flist.append(titem)
		
		for x in flist:
			#if GNETCASTDEBUG:
			#	Log.e(x.name)
			if x.staticPic==None:
				x.staticPic="gpicon_netcast.svg"
				if x.mediatype.startswith("videobroadcast")>=0:
					x.staticPic="iptv.svg"
					x.staticCover="iptv.svg"
			if x.dynPicPath and not pathExists(x.dynPicPath):
				x.PicLoaded=False
			
			if "Server-ID" in x.metadata:
				server=NETCASTSERVER.get(x.metadata["Server-ID"])
				if server:
					x.metadata["Provider"]=server.name
			if x.url:
				NETCASTFAVORITELIST.append(x)
		Log.i("load=%s len=%d" %(FAVORITEFILEBIN,len(NETCASTFAVORITELIST)))
		
		NETCASTFAVORITELIST.sort()
		#for x in NETCASTFAVORITELIST:
		#	print x.name
		
	except Exception as e:
		Log.e(e)

def writeNetcastFavolist():
	try:
		#Reinigen
		flist=[]
		for x in NETCASTFAVORITELIST:
			if x.metadata.get('UserFavo'):
				continue
			if isinstance(x,CDirItem) and hasattr(x,"items") and len(x.items):
				del x.items[:]
			#if isinstance(x,CStreamItem):
			#	if len(x.VideoStreams):
			#		del x.VideoStreams[:]
			#	if len(x.AudioStreams):
			#		del x.AudioStreams[:]
			if GNETCASTDEBUG:
				Log.e(x.name)
			flist.append(x)
		#Speichern
		with open(FAVORITEFILEBIN, 'wb') as outp:
			pickle.dump(flist, outp, pickle.HIGHEST_PROTOCOL)
		Log.i("save=%s len=%d" %(FAVORITEFILEBIN,len(flist)))
	except Exception as e:
		Log.e(e)

