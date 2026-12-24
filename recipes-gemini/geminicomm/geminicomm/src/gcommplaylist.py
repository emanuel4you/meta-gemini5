# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminicomm.gcommtools import _
from Plugins.GP5.geminilocale.gLocale import Log

#--------------------Hilfsroutinen-------------

def _check_stream(s):
	if s.lower().find("http://")==0 or s.lower().find("https://")==0 or s.lower().find("rtsp://")==0 or s.lower().find("rtp://")==0:
		return True
	return False
	
def _getExtAndTyp(s):
	extension = os.path.splitext(s)
	if len(extension)>1:
		extension = extension[-1].lower()
		ext=extension[1:]
		mediatype=""
		if extension in EXTENSIONS:
			mediatype=EXTENSIONS[extension]
		return ext,mediatype
	return None,None
		
#BANDWIDTH=3806250,CODECS="mp4a.40.2,avc1.4d4020",RESOLUTION=1280x720
def _getEXTXINF(item,extinf):
	#Log.e(extinf)
	if not extinf:
		return
	try:
		bitrate=IsContentPresent(r"BANDWIDTH=(\d+)",extinf)
		if bitrate!="":
			item.bitrate=int(bitrate)
		codec=IsContentPresent(r"CODECS=\"(.*?)\"",extinf)
		if codec!="":
			item.codec=str(codec)
		resolution=IsContentPresent(r"RESOLUTION=(\d+)x(\d+)",extinf,True)
		if resolution and len(resolution):
			#Log.e(resolution)
			item.width=int(resolution[0][0])
			item.height=int(resolution[0][1])
	except Exception as e:
		Log.e(e)

def _getEXTINF(item,extinf):
	try:
		if extinf:
			extlist=extinf.rsplit(",",1)
			if len(extlist)==1:#Hinter EXTINF nur ein Eintrag
				item.name=extlist[0]
				item.metadata['Title']=item.name
			if len(extlist)>=2:
				item.name=extlist[1]
				item.metadata['Title']=item.name
				
				#Erster Eintrag vor dem Komma
				extinf0=extlist[0].split(" ",1)
				if extinf0:
					if extinf0[0].isdigit():#Ist es eine Zahl
						item.metadata['Length']=int(extinf0[0])
						item.metadata['Duration']=getHumanDate(item.metadata['Length'],4)
					if len(extinf0)==2:#Ist dort noch mehr wie eine Zahl z.B. TVGs
						title=IsContentPresent(r"tvg-name=\"(.*?)\"",extinf0[1])#Test mit "
						if title=="":
							title=IsContentPresent(r"tvg-name=(.*?) ",extinf0[1])#Test ohne "
						if title!="":
							item.metadata['Title']=title
							item.metadata['TVG-Name']=title
						
						#tvg-country

						#ID
						tvgid=IsContentPresent(r"tvg-id=\"(.*?)\"",extinf0[1])
						if tvgid=="":
							if tvgid.lower()!="none":
								tvgid=IsContentPresent(r"tvg-id=(.*?) ",extinf0[1])
						if tvgid  and tvgid!="\"\"" and tvgid.lower()!="none":
							item.metadata['TVG-ID']=tvgid
						if not item.metadata.get('TVG-ID') and isinstance(item,CStreamItem):
							item.metadata['TVG-ID']=CreateMD5(md5str=item.url)
						
						#Language
						language=IsContentPresent(r"tvg-language=\"(.*?)\"",extinf0[1])
						if language=="":
							language=IsContentPresent(r"tvg-language=(.*?) ",extinf0[1])
						if language!="" and len(language)>2:
							item.metadata['Language']=language

						#Gruppe / Bouquet
						group=IsContentPresent(r"group-title=\"(.*?)\"",extinf0[1])
						if group=="":
							group=IsContentPresent(r"group-title=(.*?) ",extinf0[1])
						if group!="" and len(group)>2:
							item.metadata['TVG-Group']=group
						#Logo
						logourl=IsContentPresent(r"tvg-logo=\"(.*?)\"",extinf0[1])
						if logourl=="":
							logourl=IsContentPresent(r"tvg-logo=(.*?) ",extinf0[1])
						if logourl!="" and len(logourl)>2:
							item.metadata['TVG-Logo']=True
							item.dynPicUrl=logourl
							item.dynPicPath="/data/piconpool/netcastpicon/%s%s" %(getTVGID2Service(item.metadata.get('TVG-ID'),asPicon=True),getUrlExtension(item.dynPicUrl))
	except Exception as e:
		Log.e(e)
		
	if not item.name:
		item.name=_("unknown")

def _getExtGenre(item,extgenre):
	if extgenre:
		item.metadata['Genre']=extgenre

def _getExtArtist(item,extartist):
	if extartist:
		item.metadata['Artist']=extartist

def _getExtAlbum(item,extalbum):
	if extalbum:
		item.metadata['Album']=extalbum

def _checkIsVideostream(item):
	if item.url:
		start=item.url.find("1:0:",1)
		if start<0:
			start=item.url.find("1:256:",1)
			if start<0:
				start=item.url.find("4097:0:",1)
				if start<0:
					start=item.url.find("4097:256:",1)
		if start>0:
			item.mediatype="videobroadcast_enigma"
		elif item.metadata and ('TVG-ID' in item.metadata or 'TVG-Group' in item.metadata or 'TVG-Name' in item.metadata or 'TVG-Logo' in item.metadata):
			item.mediatype="videobroadcast"
		elif item.url.lower().startswith("rtsp://") or item.url.lower().startswith("rts://"):
			item.mediatype="videobroadcast"
		elif item.url.lower().endswith(".m3u8"):
			item.mediatype="videobroadcast"

#--------------------Bei Playlisten mit TVG-Group-------------

def createPlaylistMenu(item, streamlist, sortbyname=False):
	retlist=[]
	singlelist=[]
	grouplist={}
	count=0
	
	for x in streamlist:
		groupname=x.metadata.get('TVG-Group')
		if groupname:
			if groupname not in grouplist:
				ditem=CDirItem(name=groupname)
				ditem.fullname=ditem.name
				if not item.fullname:
					ditem.ID=str(uuid.uuid4())+"_"+groupname
				else:
					ditem.ID=item.fullname+"_"+groupname
				ditem.items=[]
				ditem.sortPara=count
				ditem.metadata['TVGGroupDir']=True
				
				count+=1
				grouplist[groupname]=ditem
			if groupname in grouplist:
				grouplist[groupname].items.append(x)
		else:
			singlelist.append(x)
	if GCOMM_DEBUG:
		Log.e("singlelist=%d grouplist=%d sortbyname=%r" %(len(singlelist),len(grouplist),sortbyname))
	try:
		for name, data in sorted(grouplist.items(), key=lambda x: x[1].sortPara, reverse=False):
			if sortbyname:
				data.items.sort(key=lambda n: (n.name.lower()))
			else:
				data.items.sort()
			retlist.append(data)
			
		#if sortbyname:
		#	singlelist.sort(key=lambda n: (n.name.lower()))
		retlist+=singlelist
	except Exception as e:
		Log.e(e)
	return retlist
#-----------------------------Playlisten--------------------

def ParseHLSPlaylist(text, mainurl=None):
	Streams=[]
	try:
		extinf=None
		lines=text.split("\n")
		if not lines:
			return Streams
		count=0
		for x in lines:
			line=x.strip()
			if line.find('#EXT-X-STREAM-INF:')==0 and len(line)>18:
				extinf=line[18:]
			
			if line and line[0]!='#':
				stream=CSubStreams()
				if _check_stream(line):#ist Stream
					stream.url=str(line)
				else:
					if mainurl:#url voransetzen
						try:
							#url_parse = urlparse.urlparse(mainurl)
							end = mainurl.rfind("/",1)
							if end>8:#wegen http-zeugs
								stream.url=mainurl[0:end+1]+str(line)
						except Exception as e:
							Log.e(e)
				
				if stream.url:
					_getEXTXINF(stream,extinf)
					stream.id=count
					Streams.append(stream)
					count+=1
			
				extinf=None

	except Exception as e:
		Log.e(e)
	
	if GCOMM_DEBUG:
		Log.e("Streams %d" %len(Streams))
	return Streams

def ParsePLSPlaylist(data, mainurl=None, directory=None, onlymediatype=None, serverID=None, onlySubstreams=False):
	plylist=[]
	try:
		count=0
		for lineraw in data.splitlines():
			line=lineraw.strip()
			if len(line) and line[0]!='#' and line.find("File")==0:
				val = line.split('=',1)
				if len(val)==2:
					line = val[1]
					if directory:#Ist ein File
						if pathExists(line) and getFileSize(line)>0:
							ext, mediatyp = _getExtAndTyp(line)
							if onlymediatype==None or mediatyp in onlymediatype:
								item=CFileItem(line,getBaseName(line))
								item.ext=ext
								item.setMediaType(mediatyp)
								plylist.append(item)
					elif _check_stream(line):#Streams
						if onlySubstreams:
							stream=CSubStreams()
							stream.url=str(line)
							stream.id=count
							#try:
								#url_parse = urlparse.urlparse(mainurl)
							#	end = mainurl.rfind("/",1)
							#	if end>8:
							#		stream.url=mainurl[0:end+1]+str(line)
							#except Exception as e:
							#	Log.e(e)
							plylist.append(stream)
							count+=1
						else:
							item=CStreamItem()
							item.url=str(line)
							item.metadata['Live']=True
							ext, mediatyp = _getExtAndTyp(item.url)
							#if setmediatype:
							#	item.mediatype=setmediatype
							if not item.mediatype:
								item.mediatype="music"
							if onlymediatype==None or item.mediatype in onlymediatype:
								if item.mediatype.find("videobroadcast")==0:
									item.staticCover="no_iptv.svg"
									item.staticPic="no_iptv.svg"
								plylist.append(item)
	except Exception as e:
		Log.e(e)
	if GCOMM_DEBUG:
		#cleanModul(__name__,GCOMM_DEBUG)
		Log.e("Playlistlen=%d" %len(plylist))

	return plylist


def ParseM3UPlaylist(data, mainurl=None, directory=None, onlymediatype=None, serverID=None, onlySubstreams=False):
	plylist=[]
	GroupTitleFound=False
	if not data:
		return plylist, GroupTitleFound
	try:
		count=0
		extinf=None
		extgenre=None
		extalbum=None
		extartist=None
		extstreaminf=False
		playlisttype=None
		
		for lineraw in data.splitlines():
			line=lineraw.strip()
			if len(line)==0:
				continue
				
			if line.startswith('#EXT-X-PLAYLIST-TYPE:VOD'):
				playlisttype="VOD"
			elif line.startswith('#EXT-X-PLAYLIST-TYPE:EVENT'):
				playlisttype="EVENT"
			
			if line.find('#EXTINF:')==0 and len(line)>8:
				extinf=line[8:]
			elif line.find('#EXT-X-STREAM-INF:')==0 and len(line)>8:
				extinf=line[18:]
				extstreaminf=True
			elif line.find('#EXTGENRE:')==0 and len(line)>10:
				extgenre=line[10:]
			elif line.find('#EXTART:')==0 and len(line)>8:
				extartist=line[8:]
			elif line.find('#EXTALB:')==0 and len(line)>8:
				extalbum=line[8:]
			
			if line[0]!='#':
				if line.find("file://")==0:#local aber mit file://
					line=line[7:]
				
				if line[0]=='/' and not extstreaminf:#local
					if pathExists(line) and getFileSize(line)>0:
						ext, mediatyp = _getExtAndTyp(line)
						if onlymediatype==None or mediatyp in onlymediatype:
							item=CFileItem(line,getBaseName(line))
							item.ext=ext
							item.setMediaType(mediatyp)
							_getEXTINF(item,extinf)
							_getExtGenre(item,extgenre)
							_getExtArtist(item,extartist)
							_getExtAlbum(item,extalbum)
							plylist.append(item)
				elif _check_stream(line) or extstreaminf:#ist Stream
					if onlySubstreams:
						stream=CSubStreams()
						try:
							rlist=IsContentPresent(r"RESOLUTION=(\d+)x(\d+)",extinf,getList=True)[0]#RESOLUTION=1920x1080,bla
							if len(rlist)==2:
								stream.width=int(rlist[0])
								stream.height=int(rlist[1])
						except:
							pass
						if mainurl and line.lower().startswith("http")==False:
							stream.url=mainurl+str(line)
						else:
							stream.url=str(line)
						stream.id=count
						plylist.append(stream)
						count+=1
					else:
						item=CStreamItem()
						item.url=line
						if ArchBox=="aarch64" and getUrlExtension(item.url)==".m3u8":
							item.metadata["dashManifestUrl"]=item.url
						item.metadata['Live']=True
						_getEXTINF(item,extinf)
						_getExtGenre(item,extgenre)
						_getExtArtist(item,extartist)
						_getExtAlbum(item,extalbum)
						if serverID:
							item.metadata["Server-ID"]=serverID
						#if setmediatype:
						#	item.mediatype=setmediatype
						_checkIsVideostream(item)#Checken ob es ein Enigma- oder TVG-Video- Stream ist
						if not item.mediatype:
							if playlisttype=="VOD" or onlymediatype=="videobroadcast_vod":
								item.mediatype="videobroadcast"
								item.metadata['Live']=False
							elif playlisttype=="EVENT" or onlymediatype=="videobroadcast_live":
								item.mediatype="videobroadcast"
							else:
								item.mediatype="music"
						if onlymediatype==None or item.mediatype in onlymediatype or item.mediatype.startswith("videobroadcast"):
							if item.mediatype.startswith("videobroadcast"):
								if playlisttype=="VOD" or onlymediatype=="videobroadcast_vod":
									item.staticCover="no_cover.svg"
									item.staticPic="no_cover.svg"
								else:
									item.staticCover="no_iptv.svg"
									item.staticPic="no_iptv.svg"
							elif item.mediatype=="movie":
								item.staticCover="no_cover.svg"
								item.staticPic="no_cover.svg"
							elif item.mediatype=="music":
								item.staticCover="no_picture.svg"
								item.staticPic="no_picture.svg"
							
							if item.metadata.get('TVG-Group'):#Testen ob es Bouq gibt
								GroupTitleFound=True
							plylist.append(item)
						else:
							Log.e("no Stream found")
					
				elif directory:
					full_name=directory+"/"+line#local aber ohne Directory
					if pathExists(full_name) and getFileSize(full_name)>0:
						ext, mediatyp = _getExtAndTyp(full_name)
						if onlymediatype==None or mediatyp in onlymediatype:
							item=CFileItem(full_name,getBaseName(full_name))
							item.ext=ext
							item.setMediaType(mediatyp)
							_getEXTINF(item,extinf)
							_getExtGenre(item,extgenre)
							_getExtArtist(item,extartist)
							_getExtAlbum(item,extalbum)
							plylist.append(item)
					
				#Alle wieder zurück setzen
				extinf=None
				extgenre=None
				extalbum=None
				extartist=None
				StreamItem=None
						
	except Exception as e:
		Log.e(e)
		
	if onlySubstreams:#Substreams sortieren und ID neu setzen
		if len(plylist):
			plylist.sort()
		count=0
		for x in plylist:
			x.id=count
			count+=1
	if GCOMM_DEBUG:
		#cleanModul(__name__,GCOMM_DEBUG)
		Log.e("Playlistlen=%d GroupTitleFound=%r" %(len(plylist),GroupTitleFound))
		
	return plylist, GroupTitleFound

def PlayListParser(data, mainitem, onlymediatype=None):
	plylist=[]
	GroupTitleFound=False
	serverID=mainitem.metadata.get('Server-ID')

	if mainitem.ext=="pls":
		if isinstance(mainitem,CFileItem) or isinstance(mainitem,CDirItem):
			plylist=ParsePLSPlaylist(data, directory=getDirName(mainitem.fullname), serverID=serverID, onlymediatype=onlymediatype)
	elif mainitem.ext=="m3u" or mainitem.ext=="m3u8" or mainitem.mediatype.startswith("playlist"):
		if isinstance(mainitem,CFileItem) or isinstance(mainitem,CDirItem):
			plylist, GroupTitleFound=ParseM3UPlaylist(data, directory=getDirName(mainitem.fullname), serverID=serverID, onlymediatype=onlymediatype)

	return plylist, GroupTitleFound
	
