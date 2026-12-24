# -*- coding: utf-8 -*-
#def loadSkinHelpVariables(force=0):
#def CreateFile(path):
#def SetNewName(old,new):
#def getPermission(item):
#def SetPermission(path,val):
#def CreateSymlink(source, link):
#def GetUrlUri(path):
#def findhelpfiles(filelist):
#def CreateMovieSearchString(item)
#def FolderSize(start_path='.')
#def CheckEnigmaBrodcast(item)
#def getPackInfo(item):
#def getDirTree(path, sort="sortname_a_z", ssf=True, filefilter=None, onlyfiles=None, onlydirs=None):

#class CHidefile(object):	Auch für Fovaos
#class GcommanderThread(Thread):
#class UpnpClient(object):

#-------------------Thread-Function----------------------------------
#def ThreadMakePlaylist(kwargs):
#def ThreadSearchMovies(kwargs):
#def ThreadDownloadMusicPicture(kwargs):
#def __rename_in_Del(kwargs):
#def ThreadDeleteFunc(kwargs):
#def ThreadMoveCopyFunc(kwargs):
#def ThreadPackFunc(kwargs):
#def ThreadExtractFunc(kwargs):
#def ThreadSysCommand(kwargs):

from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _, ArchBox

from Tools.Directories import crawlDirectory, resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, SCOPE_CONFIG
from Tools import Notifications
from enigma import ePythonMessagePump
from random import shuffle
from Screens.MessageBox import MessageBox

GBROWSER_DEBUG=0
VIEWMAXSIZE = 150000
GBROWSER_CONFIG = resolveFilename(SCOPE_CONFIG, "geminibrowser.json")
GBROWSER_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminifilebrowser/")
GBROWSER_IMAGES = GBROWSER_PATH + "images/"
BROWSER_NOTIFICATIONID="geminibrowserid"

#Global aus localer skin.xml lesen
def loadSkinHelpVariables(force=0):
	_defskin = config.skin.primary_skin.getValue()
	if "Default-HD" in _defskin or "Default-FHD" in _defskin or "Default-WQHD" in _defskin or _defskin=="skin.xml" or force>0:
		for (path, skin) in dom_skins:
			if path==GBROWSER_PATH:
				for g in skin.findall("globals"):
					for value in g.findall("value"):
						#Log.e("Global skin value : %s" %(value.attrib,))
						skinGlobals[value.attrib["name"]] = value.attrib["value"]
	if 'gcommanderlist_tile_2_6' not in skinGlobals and force==0:
		loadSkinHelpVariables(force=force+1)
	
def RemoveCacheFiles(what):
	cachedir=gpconfset.geminiGlobal.cachedir.getValue()
	try:
		for x in crawlDirectory(gpconfset.geminiGlobal.cachedir.getValue(),what+"_*"):
			pathRemove(os.path.join(x[0],x[1]))
		return None
	except Exception as e:
		Log.e(e)
		return str(e)

def CreateFile(path):
	try:
		if pathExists(path)==False:
			open(path, 'w').close()
	except Exception as e:
		Log.e(e)
		return str(e)
	return None

def SetNewName(old,new):
	try:
		os.rename(old,new)
	except Exception as e:
		Log.e(e)
		return str(e)
	return None
	
def getPermission(item):
	try:
		if isinstance(item, CFileItem):
			return oct(stat.S_IMODE(os.lstat(item.fullname).st_mode))
		else:
			return oct(stat.S_IMODE(os.stat(item.fullname).st_mode))
	except Exception as e:
		Log.e(e)
	return ""
	
def SetPermission(path,val):
	try:
		os.system("chmod %s '%s'" %(val,path))
	except Exception as e:
		Log.e(e)
		return str(e)
	return None

def CreateSymlink(source, link):
	try:
		os.symlink(source, link)
	except Exception as e:
		Log.e(e)
		return str(e)
	return None
	
def GetUrlUri(path):
	try:
		file = open(path, 'r')
		lines = file.readlines()
		file.close()
		for x in lines:
			line=x.strip()
			if line.find("URL=")==0:
				return line[4:]
			elif line.find("URL = ")==0:
				return line[6:]
	except Exception as e:
		Log.e(e)
	return None
	
def findhelpfiles(filelist):#Suche nach Hilsdateien bei Filmen
	list = filelist[:]

	def _is_File_in_List(tfile):#Test ob die Datei nicht sowieso markiert war
		for x in filelist[:]:
			if tfile == x.fullname:
				return True
		return False
	
	try:
		ext0=(".info",".eit",".jpg",".srt",".txt",".nfo")
		ext1=(".meta", ".ap", ".cuts", ".sc", ".cutsr")
		for x in filelist[:]:
			if isinstance(x, CFileItem) and (x.mediatype=="movie" or x.mediatype=="iso"):
				smallname = cutExtension(x.fullname)
				for y in ext0:#suche nach Extension ext0
					file_n = smallname+y
					if pathExists(file_n) and _is_File_in_List(file_n)==False:
						list.append(CFileItem(file_n,os.path.basename(file_n)))
										
				for y in ext1:#suche nach Extension ext1
					file_n = x.fullname+y
					if pathExists(file_n) and _is_File_in_List(file_n)==False:
						list.append(CFileItem(file_n,os.path.basename(file_n)))
						#list.append(("", os.path.basename(file_n), file_n, FILTER_FILE, 0, 0, y[1:], "", 0))
	except Exception as e:
		Log.e(e)
	return list

def CreateMovieSearchString(item):
	name = cutExtension(item.name)
	if isinstance(item, CFileItem) and item.ext=="ts":
		splitlist = name.rsplit(" - ",1)
		if len(splitlist)==2:
			name=splitlist[1]
		else:
			splitlist = name.rsplit("_-_",1)
			if len(splitlist)==2:
				name=splitlist[1]
	return name

def FolderSize(start_path='.'):
	total_size = 0
	seen = {}
	filecount=0
	dircount=-1
	try:
		for dirpath, dirnames, filenames in os.walk(start_path):
			dircount += 1
			for f in filenames:
				fp = os.path.join(dirpath, f)
				try:
					stat = os.stat(fp)
					filecount += 1
				except OSError:
					continue
				try:
					seen[stat.st_ino]
				except KeyError:
					seen[stat.st_ino] = True
				else:
					continue

				total_size += stat.st_size
	except Exception as e:
		Log.e(e)
	return total_size, filecount, dircount
	
def getPackInfo(item):
	try:
		if item.ext == "zip":
			lines = os.popen("unzip -l '%s'" %item.fullname).readlines()
			if len(lines):
				lastline = lines[len(lines)-1]
				return int(lastline[0:9])#in unzip.c der busybox Zeile 686
		elif item.ext == "gz" or item.ext == "tgz" or item.ext == "bz2" or item.ext == "lzma":
			typ="z"
			if item.ext == "bz2":
				typ="j"
			elif item.ext == "lzma":
				typ="a"
		
			bytes=0
			debug = os.popen("tar -%stvf '%s'" %(typ,item.fullname))
			for line in debug:
				line = line.split(' ',2)
				if len(line)==3:
					bytes += int(line[2][0:10])
			return bytes
		elif item.ext == "rar":
			lines = os.popen("unrar v '%s'" %item.fullname).readlines()
			if len(lines):
				lastline = lines[len(lines)-2]
				return int(lastline[6:22])#in list.cpp von unrar Zeile 114
	except Exception as e:
		Log.e(e)
	return 0

def getDirTree(path, sort="sortname_a_z", ssf=True, filefilter=None, onlyfiles=None, onlydirs=None):

	try:
		if pathExists(path)==False:
			path="/"
		dirs = list()
		files = list()
		for name in os.listdir(path):
			full_name = os.path.join(path, name)
			if pathExists(full_name):
				if name[0]=='.' and ssf==False:
					continue
				if os.path.splitext(name)[-1]==".del":
					continue
				

				if os.path.isdir(full_name):
					if name in CHidefile.getHideFolder():
						continue
					dirs.append(CDirItem(full_name,name))
				else:
					if name in CHidefile.getHideFile():
						continue
					
					extension = os.path.splitext(name)
					if len(extension)>1:
						extension = extension[-1].lower()
						ext=extension[1:]
						if ext in CHidefile.getHideExt():
							continue
						fileitem=CFileItem(full_name,name)
						fileitem.ext=ext
						if extension in EXTENSIONS:
							fileitem.setMediaType(EXTENSIONS[extension],GBROWSER_IMAGES)
						else:
							fileitem.staticPicFolder=GBROWSER_IMAGES
						if fileitem.ext=="ts":
							fileitem.metadata["SmallTSName"]=CreateTSName(fileitem)
					else:
						fileitem=CFileItem(full_name,name)
					
					#Filtern wenn Filter gesetzt ist
					if filefilter and isinstance(filefilter,str) and filefilter.startswith("^.*\."):#pattern filter
						if re.compile(filefilter).match(fileitem.name) is not None:
							files.append(fileitem)
					elif filefilter and fileitem.mediatype and fileitem.mediatype in filefilter:
						files.append(fileitem)
					elif not filefilter:
						files.append(fileitem)
			else:
				if os.path.islink(full_name):
					target_path = os.readlink(full_name)
					if not os.path.isabs(target_path):
						target_path = os.path.join(os.path.dirname(path),target_path)
					if not os.path.exists(target_path):
						Log.e("broken link %s" %full_name)
						files.append(CFileItem(full_name,name,True))
		
		if sort=="sortsize_9_0":
			dirs.sort(key=lambda n: (n.name.lower()))
			files.sort(key=lambda n: (n.size), reverse=True)
		elif sort=="sortsize_0_9":
			dirs.sort(key=lambda n: (n.name.lower()))
			files.sort(key=lambda n: (n.size))
		elif sort=="sortdate_0_9":
			dirs.sort(key=lambda n: (n.date), reverse=True)
			files.sort(key=lambda n: (n.date), reverse=True)
		elif sort=="sortdate_9_0":
			dirs.sort(key=lambda n: (n.date))
			files.sort(key=lambda n: (n.date))
		elif sort=="sortname_z_a":
			dirs.sort(key=lambda n: (n.name.lower()), reverse=True)
			if not gpconfset.geminiGlobal.onlyTitlebyTS.getValue():
				files.sort(key=lambda n: (n.name.lower()), reverse=True)
			else:
				files.sort(key=lambda n: (n.metadata.get("SmallTSName",n.name).lower()), reverse=True)
		elif sort=="sort_random":
			dirs.sort(key=lambda n: (n.name.lower()))
			shuffle(files)
		else:
			dirs.sort(key=lambda n: (n.name.lower()))
			if not gpconfset.geminiGlobal.onlyTitlebyTS.getValue():
				files.sort(key=lambda n: (n.name.lower()))
			else:
				files.sort(key=lambda n: (n.metadata.get("SmallTSName",n.name).lower()))
	
		if onlydirs==None:#bei nur Ordner keine Dateien hinzufügen
			dirs.extend(files)
			
		if path!="/" and onlyfiles==None:#Goup an Position 0 hinzufügen
			dirs.insert(0,CBackItem(path))

	except Exception as e:
		Log.e(e)
		#Bei Fehler trotzdem Goup erstellen
		dirs = list()
		dirs.insert(0,CBackItem(path))
	return dirs

#-----------------Dateien Ordner verstecken------------------

class CHidefile(object):
	def __init__(self):
		self.__HideFolder=[]
		self.__HideFile=[]
		self.__HideExt=[]
		
		self.VideoFavo=[]
		self.MucicFavo=[]
		self.PictureFavo=[]
		self.UpnpFavo=[]
		
		self.loadHideEntrys()
	
	def getHideEntrys(self):
		return len(self.__HideFolder) + len(self.__HideFile) + len(self.__HideExt)
	
	#Folder
	def AddHideFolder(self, what):
		if what not in self.__HideFolder:
			self.__HideFolder.append(what)
			
	def RemoveHideFolder(self, what):
		if what in self.__HideFolder:
			self.__HideFolder.remove(what)
			
	def getHideFolder(self):
		return self.__HideFolder
	#Files
	def AddHideFile(self, what):
		if what not in self.__HideFile:
			self.__HideFile.append(what)
			
	def RemoveHideFile(self, what):
		if what in self.__HideFile:
			self.__HideFile.remove(what)
			
	def getHideFile(self):
		return self.__HideFile
	#Ext
	def AddHideExt(self, what):
		if what not in self.__HideExt:
			self.__HideExt.append(what)
			
	def RemoveHideExt(self, what):
		if what in self.__HideExt:
			self.__HideExt.remove(what)
			
	def getHideExt(self):
		return self.__HideExt
		
	#UpnpFavo
	def AddUpnpFavo(self, what):
		if what not in self.UpnpFavo:
			self.UpnpFavo.insert(0,what)
			
	def RemoveUpnpFavo(self, what):
		if what in self.UpnpFavo:
			self.UpnpFavo.remove(what)
		
	#VideoFavo
	def AddVideoFavo(self, what):
		if what not in self.VideoFavo:
			self.VideoFavo.insert(0,what)
			
	def RemoveVideoFavo(self, what):
		if what in self.VideoFavo:
			self.VideoFavo.remove(what)
			
	#MucicFavo
	def AddMucicFavo(self, what):
		if what not in self.MucicFavo:
			self.MucicFavo.insert(0,what)
			
	def RemoveMucicFavo(self, what):
		if what in self.MucicFavo:
			self.MucicFavo.remove(what)

	#PitureFavo
	def AddPictureFavo(self, what):
		if what not in self.PictureFavo:
			self.PictureFavo.insert(0,what)
			
	def RemovePictureFavo(self, what):
		if what in self.PictureFavo:
			self.PictureFavo.remove(what)
	
#------------------------------------------
	def saveHideEntrys(self):
		try:
			with open(GBROWSER_CONFIG, 'w') as cfile:
				cfile.write("{")
				#Folder
				llen=len(self.__HideFolder)
				lcount=0
				cfile.write("\n\t\"folder\": [")
				for x in self.__HideFolder:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#File
				llen=len(self.__HideFile)
				lcount=0
				cfile.write("\t\"file\": [")
				for x in self.__HideFile:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#ext
				llen=len(self.__HideExt)
				lcount=0
				cfile.write("\t\"ext\": [")
				for x in self.__HideExt:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#UpnpFavo
				llen=len(self.UpnpFavo)
				lcount=0
				cfile.write("\t\"UpnpFavo\": [")
				for x in self.UpnpFavo:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#VideoFavo
				llen=len(self.VideoFavo)
				lcount=0
				cfile.write("\t\"VideoFavo\": [")
				for x in self.VideoFavo:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#MucicFavo
				llen=len(self.MucicFavo)
				lcount=0
				cfile.write("\t\"MucicFavo\": [")
				for x in self.MucicFavo:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("],\n")
				#PitureFavo
				llen=len(self.PictureFavo)
				lcount=0
				cfile.write("\t\"PictureFavo\": [")
				for x in self.PictureFavo:
					lcount+=1
					cfile.write("\"%s\"" %x)
					if lcount!=llen:
						cfile.write(",")
				cfile.write("]\n")
				
				cfile.write("}\n")
		except Exception as e:
			Log.e(e)
			
	def loadHideEntrys(self):
		val=readjson(filename=GBROWSER_CONFIG)
		if val:
			for x in val.get('folder',[]):
				self.AddHideFolder(str(x))
			for x in val.get('file',[]):
				self.AddHideFile(str(x))
			for x in val.get('ext',[]):
				self.AddHideExt(str(x))
			for x in val.get('UpnpFavo',[]):
				self.AddUpnpFavo(str(x))
			for x in val.get('VideoFavo',[]):
				self.AddVideoFavo(str(x))
			for x in val.get('MucicFavo',[]):
				self.AddMucicFavo(str(x))
			for x in val.get('PictureFavo',[]):
				self.AddPictureFavo(str(x))
					
CHidefile=CHidefile()#Auch für Favos

#-------------------Thread-Function----------------------------------

def ThreadMakePlaylist(kwargs):
	directoryname = kwargs['dirname']
	dirlist=[]
	filelist=[]
	sublevel=gpconfset.gcommander.playlist_subfolder.getValue()
	readmeta=gpconfset.gcommander.playlist_readmeta.getValue()
	pathtyp=gpconfset.gcommander.playlist_pathtyp.getValue()
	indir=gpconfset.gcommander.playlist_indir.getValue()
	if indir=="data":
		pathtyp="full"
	if 'fileitem' in kwargs:
		sublevel="none"
		filelist.append(kwargs['fileitem'])
	
	if GBROWSER_DEBUG:
		Log.e("sublevel=%s readmeta=%r pathtyp=%s indir=%s dir=%s" %(sublevel,readmeta,pathtyp,indir,directoryname))
	
	def _getSubfolder(name,readsub=True):
		try:
			for x in getDirTree(name, ssf=False, onlydirs=True):
				if isinstance(x,CDirItem):
					dirlist.append(x.fullname)
					if readsub:
						_getSubfolder(x.fullname)
		except Exception as e:
			Log.e(e)
			return kwargs, False, str(e)
	#Subdirs einlesen
	dirlist.append(directoryname)
	if sublevel=="first":
		_getSubfolder(directoryname,False)
	elif sublevel=="all":
		_getSubfolder(directoryname)
	#Alle Dirs auslesen
	if sublevel!="none":
		for dirname in dirlist:
			for x in getDirTree(dirname,sort="sortname_a_z", ssf=False, filefilter=("music","movie","iso"), onlyfiles=True):
				if isinstance(x,CFileItem):
					print(x.name)
					filelist.append(x)
	#Check ob was gefunden
	found=len(filelist)
	if found==0:
		return kwargs, False, _("No files found.")
	#Playliste erstellen
	playlistfile=None
	createtyp="w"
	if kwargs['func']=="createnewplaylist":
		mess=_("Playlist created with %s entries.") %found
		if indir=="self":
			playlistfile = os.path.join(directoryname,gpconfset.gcommander.playlist_name.getValue()+".m3u")
		else:
			CreateDir("/data/playlists")
			playlistfile = os.path.join("/data/playlists",gpconfset.gcommander.playlist_name.getValue()+".m3u")
	else:
		mess=_("%d entries added to the playlist.") %found
		if sublevel=="none":
			mess=_("Entry added to the playlist.")
		createtyp="a"
		playlistfile = gpconfset.gcommander.playlist_lastplaylist.getValue()
		
	if playlistfile:
		dirnamelength=len(directoryname)+1
		with open(playlistfile, createtyp) as cfile:
			if readmeta and createtyp=="w":
				cfile.write("#EXTM3U\n\n")
			for x in filelist:
				if readmeta:
					getMovieSoundInfoData(x)
				if pathtyp=="relativ":
					filename = x.fullname[dirnamelength:]
				else:
					filename = x.fullname
					
				if "Title" in x.metadata:
					cfile.write("#EXTINF:%d,%s\n" %(x.metadata.get('Length',-1),x.metadata.get('Title')))
				if "Artist" in x.metadata:
					cfile.write("#EXTART:%s\n" %x.metadata.get('Artist'))
				if "Album" in x.metadata:
					cfile.write("#EXTALB:%s\n" %x.metadata.get('Album'))
				if "Genre" in x.metadata:
					cfile.write("#EXTGENRE:%s\n" %x.metadata.get('Genre'))
					
				cfile.write(filename+"\n\n")
		
	return kwargs, True, mess

def ThreadDownloadMusicPicture(kwargs):
	try:
		item = kwargs["item"]
		if len(item.metadata)==0:
			getMovieSoundInfoData(item)

		_sslContext = ssl._create_unverified_context()

		#suche bei musicbrainz, Amazon und Coverartarchive
		if 'Title' in item.metadata and 'Artist' in item.metadata:
			mbid=None
			asin=None
			
			url="http://musicbrainz.org/ws/2/recording/?limit=1&fmt=json&query=title:"
			url += urllib.parse.quote(item.metadata['Title'])
			url += urllib.parse.quote(" AND artist") + ":"
			url += urllib.parse.quote(item.metadata['Artist'])
			if 'Album' in item.metadata:
				url += urllib.parse.quote(" AND label") + ":"
				url += urllib.parse.quote(item.metadata['Album'])

			response = urllib.request.urlopen(url, timeout=5)
			tstr=response.read()
			jdata = readjson(tstr)
			if jdata:
				recordings = jdata.get('recordings')
				if recordings and len(recordings):
					mbid = recordings[0].get('id')
					asin = recordings[0].get('asin')
					releases = recordings[0].get('releases')
					if recordings and len(recordings):
						mbid = releases[0].get('id')
						asin = releases[0].get('asin')
			
			#Log.e("%s %s" %(mbid, asin))
			if asin or mbid:#Bei Sound Cachefile ermitteln
				if item.dynPicPath==None:
					md5 = CreateMD5(item.fullname)
					if md5:
						item.dynPicPath=GetGeminiCachdir() + "/sound_" + md5 + ".jpg"

			if asin and item.dynPicPath:#Bei Amazon suche
				url="http://images.amazon.com/images/P/"
				url+=str(asin)
				response = urllib.request.urlopen(url, timeout=5).read()
				if len(response)>1000:#Testen ob das Bild Schrott ist
					tempPicfile = RandomTempFile()
					with open(tempPicfile, "wb") as f:
						f.write(response)
					Log.i("found by Amazon")
					sh_move(tempPicfile, item.dynPicPath)
					return kwargs,True
			
			if mbid and item.dynPicPath:#Mit der ID bei coverartarchive suchen
				url="http://coverartarchive.org/release/"
				url+=str(mbid)
				request = urllib.request.Request(url, headers={"Accept" : "application/json"})
				tstr = urllib.request.urlopen(request, timeout = 5).read()
				jdata = readjson(tstr)
				#Log.e(tstr)
				if jdata:
					images = jdata.get('images')
					if images and len(images):
						url=images[0].get('thumbnails',{}).get('small')
						if url==None:
							url=images[0].get('image')
						
						if url:
							response = urllib.request.urlopen(url, timeout = 5).read()
							if len(response)>1000:#Testen ob das Bild Schrott ist
								tempPicfile = RandomTempFile()
								with open(tempPicfile, "wb") as f:
									f.write(response)
								Log.i("found by coverartarchive")
								sh_move(tempPicfile, item.dynPicPath)
								return kwargs,True
	except Exception as e:
		Log.e(e)
	return kwargs,False

def __rename_in_Del(kwargs):
	try:
		for x in kwargs["filelist"]:
			os.rename(x.fullname,x.fullname+".del")
	except Exception as e:
		Log.e(e)
		
def ThreadDeleteFunc(kwargs):
	datalist=[]
	errorlist=[]
	try:
		__rename_in_Del(kwargs)#alles in .DEL umbenennen

		for x in kwargs["filelist"]:
			if pathExists(x.fullname+".del"):
				if os.path.isdir(x.fullname+".del"):
					if os.path.islink(x.fullname+".del"):
						os.unlink(x.fullname+".del")
					else:
						rmtree(x.fullname+".del", True)
				else:
					if os.path.islink(x.fullname+".del"):
						os.unlink(x.fullname+".del")
					else:
						os.remove(x.fullname+".del")
			elif pathExists(x.fullname):#konnte nicht umbenannt werden, z.B. megafs
				if os.path.isdir(x.fullname):
					if os.path.islink(x.fullname):
						os.unlink(x.fullname)
					else:
						rmtree(x.fullname, True)
				else:
					if os.path.islink(x.fullname):
						os.unlink(x.fullname)
					else:
						os.remove(x.fullname)
			else:
				if isinstance(x, CFileItem) and x.badlink:
					os.system("rm -f '%s.del'" %x.fullname)
	except Exception as e:
		Log.e(e)
		errorlist.append(str(e))
	return kwargs, datalist, errorlist

def ThreadMoveCopyFunc(kwargs):
	stime=time.time()
	datalist=[]
	errorlist=[]

	try:
		if kwargs["func"]=="BGmove":
			__rename_in_Del(kwargs)#alles in .DEL umbenennen

		destdir = kwargs["destdir"]
		if pathExists(destdir):
			for x in kwargs["filelist"]:
				if kwargs["func"]=="BGmove":#Move
					if pathExists(x.fullname+".del"):
						sh_move(x.fullname+".del", destdir + "/" + x.name)
				else:#Copy
					if pathExists(x.fullname):
						if os.path.isdir(x.fullname):
							copytree(x.fullname, destdir + "/" + x.name)
						else:
							copyfile(x.fullname, destdir + "/" + x.name)
	except Exception as e:
		Log.e(e)
		errorlist.append(str(e))
		
	if time.time()-stime > 60:#Vorgang hat länger wie 1min gedauert. Meldung auf der Infobar ausgeben
		what=_("Copy")
		if kwargs["func"]=="BGmove":
			what=_("Move")
		text = "%s (%s)" %(_("Background process finished"), what)
		Notifications.AddNotificationWithID(BROWSER_NOTIFICATIONID, MessageBox, text, type = MessageBox.TYPE_INFO, timeout=20)
		
	return kwargs, datalist, errorlist

def ThreadPackFunc(kwargs):
	datalist=[]
	errorlist=[]
	try:
		package = kwargs['package']
		sourcedir = kwargs['sourcedir']
		typ = kwargs['type']
		filelist=kwargs['filelist']
		
		command=None
		if typ=="tar.gz":
			command = "cd '%s' && tar -zcf '%s.tar.gz'" %(sourcedir,package)
			for x in filelist:
				command += " '%s'" %x.name
		elif typ=="bz2":
			command = "cd '%s' && tar -jcf '%s.tar.bz2'" %(sourcedir,package)
			for x in filelist:
				command += " '%s'" %x.name
		elif typ=="lzma":
			command = "cd '%s' && tar -acf '%s.tar.lzma'" %(sourcedir,package)
			for x in filelist:
				command += " '%s'" %x.name
		elif typ=="zip":
			command = "cd '%s' && zip -r '%s.zip'" %(sourcedir,package)
			for x in filelist:
				command += " '%s'" %x.name
		
		if command is not None:
			os.system(command)
			
	except Exception as e:
		Log.e(e)
		errorlist.append(str(e))
	return kwargs, datalist, errorlist
	
def ThreadExtractFunc(kwargs):
	datalist=[]
	errorlist=[]
	try:
		destdir = kwargs['destdir']
		password = kwargs['password']

		for x in kwargs['filelist']:
			command=None
			if x.ext == "gz" or x.ext == "tgz":
				command="tar -zxf '%s' -C '%s'" %(x.fullname, destdir)
			elif x.ext == "bz2":
				command="tar -jxf '%s' -C '%s'" %(x.fullname, destdir)
			elif x.ext == "lzma":
				command="tar -axf '%s' -C '%s'" %(x.fullname, destdir)
			elif x.ext == "zip":
				command="unzip -o '%s' -d '%s'" %(x.fullname, destdir)
			elif x.ext == "rar":
				if password!="":
					command="unrar -p%s -y x '%s' '%s'"  %(password, x.fullname, destdir)
				else:
					command="unrar -p- -y x '%s' '%s'" %(x.fullname, destdir)

			if command is not None:
				os.system(command)

	except Exception as e:
		Log.e(e)
		errorlist.append(str(e))
	return kwargs, datalist, errorlist
	
def createSmallPic(kwargs):
	try:
		picpath = kwargs['path']
		cachpath = kwargs['cachpath']
		size = kwargs['size']
		im = PILImage.open(picpath).convert('RGB')
		im.thumbnail((size.width(),size.height()), PILImage.ANTIALIAS)
		im.save(cachpath, "JPEG")
		del im
		Log.i("create thrumbnail %s" %picpath)
	except Exception as e:
		Log.e(e)

def ThreadSysCommand(kwargs):
	try:
		val = subprocess.getstatusoutput(kwargs['command'])
		if val and len(val)>1 and val[0]==0:
			return kwargs,val[0],val[1]
	except Exception as e:
		Log.e(e)
	return kwargs, False

#-------------------BackgroundThread----------------------------------

class GcommanderThread(Thread):
	def __init__(self):
		Thread.__init__(self)
		Log.i("startet")
		self.__running=False
		self.__killThread=False
		self.__messages = ThreadQueue()
		self.__queue = ThreadQueue()
		self.__pump = ePythonMessagePump()
		self.__pump_recv_msg_conn = self.__pump.recv_msg.connect(self.startCallbackEvent)
		self.__gbrowserNotifier=[]
		
#---------------callbacks-------------------------------------

	def startCallbackEvent(self,msg):
		data = self.__messages.pop()
		for callback in self.__gbrowserNotifier:
			try:
				if callable(callback):
					callback(data[1])
			except Exception as e:
				Log.e("%s in %s"%(e,callback))
				self.removeCallback(callback)
				
	def addCallback(self,callback):
		self.__gbrowserNotifier.append(callback)
		
	def removeCallback(self,callback):
		try:
			self.__gbrowserNotifier.remove(callback)
		except Exception as e:
			Log.e("<%s> in %s"%(e,callback))

#--------------------------------------------------------------
	def stopThread(self):
		self.__killThread=True

	def getRunning(self):
		return self.__running

	def add(self, item):
		#Log.i("add to list")
		self.__queue.push(item)
		if not self.__running:
			gcommevent.startEvents(self.__class__.__name__,True)
			self.__running = True
			self.start()

	def stop(self):
		Log.i("stop")
		self.running = False
		self.__queue = ThreadQueue()
		
	def __threadStarter(self,kwargs):
		#Log.e(kwargs)
		if kwargs["func"]=="BGcopy" or kwargs["func"]=="BGmove":#Copy und Move
			return ThreadMoveCopyFunc(kwargs)
		elif kwargs["func"]=="BGdelete":#Löschen von Ordnern und Dateien
			return ThreadDeleteFunc(kwargs)
		elif kwargs["func"]=="BGextract":#Pakete entpacken
			return ThreadExtractFunc(kwargs)
		elif kwargs["func"]=="BGmakearch":#Pakete packen
			return ThreadPackFunc(kwargs)
		elif kwargs["func"]=="BGcommand":#System Kommando
			return ThreadSysCommand(kwargs)
		elif kwargs["func"]=="BGmusicpic":#Hole Bilder für Sound
			return ThreadDownloadMusicPicture(kwargs)
		elif kwargs["func"]=="BGcreateSmallPic":
			return createSmallPic(kwargs)
		elif kwargs["func"]=="createnewplaylist" or kwargs["func"]=="addtoplaylist":
			return ThreadMakePlaylist(kwargs)
		elif kwargs["func"]=="ThreadTest":
			time.sleep(5)
			return kwargs, True
		return None
	
	def run(self):
		while not self.__queue.empty():
			if not self.__running:
				break
			if self.__killThread:
				break

			item = self.__queue.pop()
			self.__messages.push((item.callback, self.__threadStarter(item.kwargs)))

			if self.__queue.empty():
				self.__running = False
			self.__pump.send(0)
		
		#Log.i("is emty, done")
		gcommevent.startEvents(self.__class__.__name__,False)
		
		if self.__killThread==False:
			Thread.__init__(self)
		
gcommanderthread = GcommanderThread()

#--------------------------upnp------------------------------------------

from coherence.base import Coherence
from coherence.upnp.devices.control_point import ControlPoint
from coherence.upnp.core import DIDLLite
from coherence.upnp.core.device import RootDevice

class UpnpClient(object):
	def __init__(self):
		self.__mediaDevices = {}
		self.onListReady = []
		self.DeviceFound = []
		self.onBrowseError = []
		self.currentDevice = None
		self.History=[]
		
		self.coherence = Coherence({'logmode':'none','logfile':None})
		self.controlpoint = ControlPoint(self.coherence,auto_client=[])
		self.coherence.connect(self.__device_found, 'Coherence.UPnP.RootDevice.detection_completed')
		self.coherence.connect(self.__device_removed, 'Coherence.UPnP.RootDevice.removed')
		for device in self.coherence.get_nonlocal_devices():
			self.__device_found(device)
		
		if self.coherence:
			Log.i("started")
		
	def exitUpnpclient(self):
		self.coherence.disconnect(self.__device_found, 'Coherence.UPnP.RootDevice.detection_completed')
		self.coherence.disconnect(self.__device_removed, 'Coherence.UPnP.RootDevice.removed')
		del self.coherence
		Log.i("stopped")
		
	def __device_found(self,device=None):
		usn = device.get_usn()
		if usn and usn.find("rootdevice")>0 and usn not in self.__mediaDevices:
			if gpconfset.gcommander.upnp_only_remote.getValue() and not device.is_remote():
				return
			
			for service in device.services:
				for action in service.get_actions().values():
					if action.name=="Browse":
						Log.i("new Upnp device %s name=%s" %(device.get_host(),device.get_friendly_name()))
						self.__mediaDevices[usn] = device
						break
					
			for fnc in self.DeviceFound:
				fnc()
		
	def __device_removed(self,usn=None):
		Log.i("%s" %usn)
		if self.__mediaDevices.get(usn, None) != None:
			del self.__mediaDevices[usn]
			
		for fnc in self.DeviceFound:
			fnc()

	def getServerList(self):
		self.currentDevice=None
		return self.__mediaDevices.values()
		
	def browse(self, item, ObjectID="0", sort_criteria="", StartingIndex="0", RequestedCount="1000", device=None):
		if device:
			service = device.get_service_by_type('ContentDirectory')
			if service:
				action = service.get_action('Browse')
				if action:
					d = action.call(ObjectID=ObjectID, BrowseFlag='BrowseDirectChildren', StartingIndex=StartingIndex, RequestedCount=RequestedCount, Filter='*',SortCriteria=sort_criteria)
					d.addCallback(self._onBrowseResult, item)
					d.addErrback(self._onBrowseError)
		
	def _onBrowseResult(self, result, what):
		list = []
		res = DIDLLite.DIDLElement.fromString(result['Result'].encode( "utf-8" ))
		for item in res.getItems():
			list.append(item)
		for fnc in self.onListReady:
			fnc(list,what)
			
	def _onBrowseError(self, err):
		Log.e(err)
		for fnc in self.onBrowseError:
			fnc(str(err))

upnpbrowser = UpnpClient()
