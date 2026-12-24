# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, gUniSetup
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSetupSmall
from .gcommanderfilelist import gFileList

from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.config import getConfigListEntry

class CommanderHelpClass(object):
	
	def sortFiles(self):
		item=self.getCurrentEntry()
		if item:
			#lastentry=item.fullname
			if self.sortby=="sortsize_9_0":
				self.itemlist.sort(key=lambda n: (n.size), reverse=True)
			elif self.sortby=="sortsize_0_9":
				self.itemlist.sort(key=lambda n: (n.size))
			elif self.sortby=="sortdate_0_9":
				self.itemlist.sort(key=lambda n: (n.date), reverse=True)
			elif self.sortby=="sortdate_9_0":
				self.itemlist.sort(key=lambda n: (n.date))
			elif self.sortby=="sortname_z_a":
				if not gpconfset.geminiGlobal.onlyTitlebyTS.getValue():
					self.itemlist.sort(key=lambda n: (n.name.lower()), reverse=True)
				else:
					self.itemlist.sort(key=lambda n: (n.metadata.get("SmallTSName",n.name).lower()), reverse=True)
			else:
				if not gpconfset.geminiGlobal.onlyTitlebyTS.getValue():
					self.itemlist.sort(key=lambda n: (n.name.lower()))
				else:
					self.itemlist.sort(key=lambda n: (n.metadata.get("SmallTSName",n.name).lower()))
					
			#Nach ClassTyp sortieren
			self.itemlist.sort(key=lambda n: (n.simpleSort), reverse=False)

			self.fillWidgetList(setnew_fillScreen=False)
			self.SetBackPositionPath(item.fullname)

	def FavoMenu(self,FavoList,servername=None):
		item=self.getCurrentEntry()
		if item:
			menu=[]
			found=None
			startfolder=False
			for favo in FavoList:
				favoval=ast.literal_eval(favo)
				if len(favoval)==3:
					name=favoval.get('name')
					if favoval.get('start')==1:
						name+=" (*)"
						startfolder=True
					if 'server' in favoval:
						name+=" (%s)" %favoval['server']
						if isinstance(item, CDirItem) and (isinstance(item.upnpItem,DIDLLite.StorageFolder)or isinstance(item.upnpItem,DIDLLite.Container)):#Upnp
							if servername and servername==favoval['server'] and item.ID==favoval.get('id'):
								found=favo
					else:
						if item.fullname==favoval.get('path'):
							found=favo
					menu.append((name, "favo", favoval))
				
			if isinstance(item, CDirItem):
				if len(menu):
					menu.append((" ", "----"))
				if found:
					menu.append((_("Delete this favorit entry?"), "remove", found))
					try:
						if ast.literal_eval(found).get('start')==0:
							menu.append((_("Set as start folder"), "SetStartFolder", item))
					except:
						pass
					if startfolder:
						menu.append((_("Delete start folder"), "RemoveStartFolder", item))
				else:
					if isinstance(item.upnpItem,DIDLLite.StorageFolder)or isinstance(item.upnpItem,DIDLLite.Container):#Upnp
						 menu.append((_("Add to favorites"), "add", item))
					else:
						if item.fullname and not "'" in item.fullname:
							menu.append((_("Add to favorites"), "add", item))
				if len(FavoList):
					menu.append((_("Delete all favorites"), "removeall", FavoList))

			if len(menu):
				skinname="gcommanderlist_icon0"
				self.session.openWithCallback(self.FavoCallback, GeminiCBox, text=_("Favourites"), list=menu, BorderColor="red", SelectionPicture="cursor_red.svg", iconPic=self.bookmarkIcon, extraExit="red", skinname=skinname, custom_animation=searchAnimation(skinname))

	def FavoCallback(self, what=None):
		if what is None:
			return

		if what[1]=="favo":
			item=what[2]
			if 'path' in item:
				self.itemlist=getDirTree(item['path'], sort=self.sortby, ssf=self.ssf, filefilter=self.filefilter)
				self.setWatching(item['path'])
				self.WidgetList.clear()
				self.NaviIndex=[0,0,0,-1]#auf Position 0 da neuer Ordner
				self.fillWidgetList()
			if 'server' in item:
				self.ExtFavoCallback(what)
		else:
			self.ExtFavoCallback(what)
			
	def ExtFavoCallback(self,what):
		pass
		
	def getMarketList(self):
		if len(self.markedlist)==0:
			item=self.getCurrentEntry()
			if item and isinstance(item, CDirItem):
				return ([item],0,1)
			elif item and isinstance(item, CFileItem):
				return ([item],1,0)
		else:
			count_d=count_f=0
			for x in self.markedlist:
				if isinstance(x, CDirItem):
					count_d += 1
				elif isinstance(x, CFileItem):
					count_f += 1
			return (self.markedlist,count_f,count_d)
		return (None, 0, 0)

	def fillCommandList(self, item, menu, markedlist, skinname, minimal=False):
		if minimal==False:
			menu.append((_("mark all files"), "markallfiles",None))
		if minimal==False and isinstance(item, CFileItem) and item.ext!="":
			menu.append((_("mark all '*.%s' files") %item.ext, "markallext", item))
		if len(markedlist)>1:
			menu.append((_("remove all marks"), "removemarks",None))

		if isinstance(item, CDirItem):
			if self.filefilter and ("movie" in self.filefilter or "iso" in self.filefilter):
				menu.append((_("Search Media-Infos"), "createMediaInfo", item))
			if minimal==False:
				menu.append((_("Create package"), "createpackage",item))
			if self.filefilter and ("movie" in self.filefilter or "iso" in self.filefilter or "music" in self.filefilter):
				if len(menu):
					menu.append(("", "----"))
				menu.append((_("Create Playlist"), "createPlaylist", item))
				menu.append((_("Add to Playlist"), "add2Playlist", item))
		elif isinstance(item, CFileItem):
			if item.metadata and 'GPS-Altitude' in item.metadata:
				menu.append((_("Show GPS Position"), "showposition", item))
			if item.mediatype=="movie" or item.mediatype=="iso":
				if pathExists(cutExtension(item.fullname)+".jpg")==False or pathExists(cutExtension(item.fullname)+".nfo")==False:
					menu.append((_("Search Media-Infos"), "createMediaInfo", item))
				else:
					menu.append((_("Delete Media-Infos"), "deleteMediaInfo", item))
			if item.mediatype=="package":
				menu.append((_("Extract package"), "extractpackage", item))
				if item.ext=="rar":
					menu.append((_("Extract package with password"), "extractpackagepassword"))
			else:
				if minimal==False:
					menu.append((_("Create package"), "createpackage", item))
			
			if item.mediatype == "debpackage":
				menu.append((_("Install package"), "installDebPackage",item))
			if item.size < VIEWMAXSIZE:
				menu.append((_("View as Text"), "showfile",item))
			if item.mediatype=="movie" or item.mediatype=="iso" or item.mediatype=="music":
				if len(menu):
					menu.append(("", "----"))
				menu.append((_("Add to Playlist"), "add2Playlist", item))
			#if item.mediatype=="playlist" and config.usage.multibouquet.getValue():
			#	menu.append(("", "----"))
			#	menu.append((_("Add playliste to Bouquet?"), "Playlist2Bouquet", item))
			#	menu.append((_("Add playliste to new Bouquet?"), "Playlist2newBouquet", item))

		#menu.append(("Spinner test für 5 sec", "threadtest",None))
		
		SelectionPicture="cursor_green.svg"
		BorderColor="green"
		extraExit="green"
		iconPic=myLoadPixmap("command_green.svg", GCOMM_IMAGES)
		if skinname=="gcommander_key_red":
			extraExit="red"
			BorderColor="red"
			SelectionPicture="cursor_red.svg"
			iconPic=myLoadPixmap("question.svg", GCOMM_IMAGES)
		
		if len(menu):
			self.session.openWithCallback(self.commandCallback, GeminiCBox, text=_("Command"), list=menu, BorderColor=BorderColor, SelectionPicture=SelectionPicture, iconPic=iconPic, extraExit=extraExit, skinname=skinname, custom_animation=searchAnimation(skinname))
		
	def commandCallback(self, what=None):
		if what is None:
			return

		item=what[2]
		
		if what[1]=="threadtest":
			kwargs={'func': "ThreadTest"}
			gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
			
		elif what[1]=="createPlaylist":
			clist = []
			gpconfset.gcommander.playlist_name.setValue(item.name)
			clist.append(getConfigListEntry(_("Name (without .m3u)"), gpconfset.gcommander.playlist_name))
			clist.append(getConfigListEntry(_("Create in ..."), gpconfset.gcommander.playlist_indir))
			clist.append(getConfigListEntry(" "))
			#clist.append(getConfigListEntry(_("Path information"), gpconfset.gcommander.playlist_pathtyp))
			clist.append(getConfigListEntry(_("Subfolders"), gpconfset.gcommander.playlist_subfolder))
			clist.append(getConfigListEntry(_("Read metadata (e.g. MP3-Tags"), gpconfset.gcommander.playlist_readmeta))
			self.session.openWithCallback(boundFunction(self.__PlayListSetup,item,"createnewplaylist"), GeminiSetupSmall, clist,exText=_("Create") ,custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="add2Playlist":
			clist = []
			clist.append(getConfigListEntry(_("select a Playlist"), gpconfset.gcommander.playlist_lastplaylist, True, "^.*\.(m3u)"))
			clist.append(getConfigListEntry(" "))
			clist.append(getConfigListEntry(_("Path information"), gpconfset.gcommander.playlist_pathtyp))
			if isinstance(item, CDirItem):
				clist.append(getConfigListEntry(_("Subfolders"), gpconfset.gcommander.playlist_subfolder))
			clist.append(getConfigListEntry(_("Read metadata (e.g. MP3-Tags"), gpconfset.gcommander.playlist_readmeta))
			self.session.openWithCallback(boundFunction(self.__PlayListSetup,item, "addtoplaylist"), GeminiSetupSmall, clist,exText=_("Add") ,custom_animation=searchAnimation("gcomm_setup_screen"))
		elif what[1]=="delete":
			filelist, cfile, cdir = self.getMarketList()
			if filelist:
				kwargs={'func': "BGdelete", 'filelist': findhelpfiles(filelist)}
				if gpconfset.gcommander.ask.value:
					text = _("Are you sure?\n")
					if cfile>0:
						text += "\n" + _("Delete %d files(s)?") %cfile
					if cdir>0:
						text += "\n" + _("Delete %d directory(s)?") %cdir
					self.session.openWithCallback(boundFunction(self.StartDeleteCopyMove, kwargs), MessageBox, text)
				else:
					self.StartDeleteCopyMove(kwargs,True)
		elif what[1]=="newdir":
			self.session.openWithCallback(boundFunction(self.MakeNewDir,item), gUniSetup, title=what[0], entry0=(_("directory"), "dir"))
		elif what[1]=="newfile":
			self.session.openWithCallback(boundFunction(self.MakeNewFile,item), gUniSetup, title=what[0], entry0=(_("filename"), "file.txt"))
		elif what[1]=="symlink":
			self.session.openWithCallback(boundFunction(self.MakeNewSymlink,item), gUniSetup, title=what[0], entry0=(_("Name"), item.name))
		elif what[1]=="rename":
			self.session.openWithCallback(boundFunction(self.NewRename, item), gUniSetup, title=what[0], entry0=(_("Name"), cutExtension(item.name)))
		elif what[1]=="chmod":
			self.session.openWithCallback(boundFunction(self.NewChmod, item), gUniSetup, title=what[0], entry0=(_("new") + " "+ what[0], getPermission(item)), limits="0123456789", fixed_size=True)
		elif what[1]=="extractpackage":
			filelist, cfile, cdir = self.getMarketList()
			if filelist:
				kwargs={'func': "BGextract", 'filelist': filelist, 'destdir' : self.getPathOtherPage(), 'password' : ""}
				gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
				#Markierungen aufheben durch Update
				self.KeyUpdate()
		elif what[1]=="extractpackagepassword":
			self.session.openWithCallback(boundFunction(self.ExtractWithPassword, val), gUniSetup, title=what[0], entry0=(_("Password"), "secret"))
		elif what[1]=="createpackage":
			filelist, count_f, count_d = self.getMarketList()
			if len(filelist)==1:
				entry0=(_("Filename"), item.name)
			else:
				entry0=(_("Filename"), "pack")
			entry1=(_("Type"), "tar.gz", ["tar.gz", "bz2", "lzma", "zip"])
			self.session.openWithCallback(boundFunction(self.CreatePack,item), gUniSetup, title=what[0], entry0=entry0, entry1=entry1)
		elif what[1]=="createMediaInfo":
			from .gcommanderlist_search import MovieSearchSetup
			self.session.openWithCallback(self.CallbackMediaSearchString, MovieSearchSetup, CreateMovieSearchString(item), item.fullname, True if (isinstance(item, CDirItem)) else False)
		elif what[1]=="showfile":
			self.session.open(gFileList, item.fullname, titlename=item.name, skindef="big", custom_animation=searchAnimation("gcommander_file_info"))
		elif what[1]=="pythonscript":
			self.session.open(gFileList, cmdlist = ["python %s" %item.fullname], titlename=item.name, skindef="big", custom_animation=searchAnimation("gcommander_file_info"))
		elif what[1]=="shellscript":
			self.session.open(gFileList, cmdlist = ["sh %s" %item.fullname], titlename=item.name, skindef="big", custom_animation=searchAnimation("gcommander_file_info"))
		elif what[1]=="deleteMediaInfo":
			pathRemove(cutExtension(item.fullname)+".info")
			pathRemove(cutExtension(item.fullname)+".jpg")
			pathRemove(cutExtension(item.fullname)+".txt")
			pathRemove(cutExtension(item.fullname)+".nfo")
			self.UpdateCurrEntry()
		elif what[1]=="showkml":
			if GEMINIMAPSFOUND:
				from Plugins.GP5.geminigmaps.gmaps import geminiGmaps
				self.session.open(geminiGmaps, kmlfile=item.fullname)
			else:
				from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
				self.session.openWithCallback(boundFunction(startPackageInstall, self.session, GEMINIMAPSPACKAGE), MessageBox, _("Install package") + "\n%s?" %GEMINIMAPSNAME)
		elif what[1]=="showpdf":
			if GEMINIPDFFOUND:
				from Plugins.GP5.geminipdf.gpdf import PDFClass
				self.session.open(PDFClass,item)
			else:
				from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
				self.session.openWithCallback(boundFunction(startPackageInstall, self.session, GEMINIPDFPACKAGE), MessageBox, _("Install package") + "\n%s?" %GEMINIPDFNAME)
				
		elif what[1]=="starthtml":
			if ENIGMABROWSERFOUND:
				if item.ext=="html":
					self.session.open(EnigmaBrowser, url="file://"+item.fullname)
				elif item.ext=="url":
					uri=GetUrlUri(item.fullname)
					if uri:
						self.session.open(EnigmaBrowser, url=uri)
		elif what[1]=="installDebPackage":
			from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
			startPackageInstall(self.session,item.fullname,True,True)
		elif what[1]=="parsePlaylist":
			menu=((_("open in Video-Player"), "openvideobrowser",item),(_("open in Sound-Player"), "openmusikbrowser",item))
			skinname="playlist_select"
			self.session.openWithCallback(self.PlaylistCallback, GeminiCBox, list=menu, skinname=skinname, custom_animation=searchAnimation(skinname))
		elif what[1]=="showposition":
			if GEMINIMAPSFOUND:
				from Plugins.GP5.geminigmaps.gmaps import geminiGmaps
				self.session.open(geminiGmaps, posext=(what[2].metadata['GPS-Latitude'],what[2].metadata['GPS-Longitude']))
			else:
				from Plugins.GP5.geminicomm.GeminiHelpScreens import startPackageInstall
				self.session.openWithCallback(boundFunction(startPackageInstall, self.session, GEMINIMAPSPACKAGE), MessageBox, _("Install package") + "\n%s?" %GEMINIMAPSNAME)
		self.InternCommand(what,item)

#-----------------------
		
	def PlaylistCallback(self, what=None):
		if what is None:
			return
			
		mainitem=what[2]
		from Plugins.GP5.geminicomm.gcommplaylist import PlayListParser
		plist=[]

		if what[1]=="openvideobrowser":
			plist=PlayListParser(CreateFileToBytes(mainitem.fullname),mainitem,onlymediatype=("movie","iso"))[0]
		elif what[1]=="openmusikbrowser":
			plist=PlayListParser(CreateFileToBytes(mainitem.fullname),mainitem,onlymediatype=("music",))[0]

		if len(plist):
			#for x in plist:
			#	Log.i(x.name)
			#	CheckEnigmaBrodcast(x)
			if what[1]=="openvideobrowser":
				from Plugins.GP5.geminicomm.GeminiMoviePlayer import GeminiMoviePlayer
				self.session.openWithCallback(self.SetBackPositionPath, GeminiMoviePlayer, plist[0], plist, isPlayList=True)
			elif what[1]=="openmusikbrowser":
				from Plugins.GP5.geminicomm.GeminiSoundPlayer import GeminiSoundPlayer
				self.session.openWithCallback(self.SetBackPositionPath, GeminiSoundPlayer, plist[0], plist, isPlayList=True)
		else:
			self.session.open(MessageBox, _("No files or streams found."), MessageBox.TYPE_ERROR, timeout=5)

	def StartDeleteCopyMove(self, kwargs=None, isok=None):#nach Nachfrage delete,copy,move
		if isok and kwargs:
			gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
			#Markierungen aufheben durch Update
			if kwargs["func"]=="BGcopy":
				self.KeyUpdate()

	def MakeNewDir(self, currFolder, newDirName=None):#Neuer Ordner erstellen
		if newDirName:
			dirname = currFolder + "/" + newDirName
			err = CreateDir(dirname)
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
			else:
				self.setNewPath(dirname)

	def MakeNewFile(self, currFolder, newFileName=None):#neue Datei erstellen
		if newFileName:
			filename = currFolder + "/" + newFileName
			err = CreateFile(filename)
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
			else:
				self.setNewEntry(filename)
				
	def MakeNewSymlink(self, item=None, newSym=None):#Symlink erstellen
		if item and newSym:
			dirpath = self.getPathOtherPage()
			if dirpath:
				symname = dirpath + "/" + newSym
				err = CreateSymlink(item.fullname, symname)
				if err:
					self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)

	def NewRename(self, item=None, newfilename=None):#Umbenennen
		if newfilename and item:
			if isinstance(item, CFileItem) and item.ext!="":
				newfilename += "." + item.ext
				
			fullsymname=getDirName(item.fullname) + "/" + newfilename
			err=SetNewName(item.fullname, fullsymname)
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)
			else:
				self.setNewEntry(fullsymname)

	def NewChmod(self,item=None, perm=None):#Permission ändern
		if item and perm:
			err = SetPermission(item.fullname,perm)
			if err:
				self.session.open(MessageBox, err, MessageBox.TYPE_ERROR, timeout=5)

	def ExtractWithPassword(self, rarfile=None, passwd=None):
		if rarfile and passwd:
			kwargs={'func': "BGextract", 'filelist': [rarfile], 'destdir' : self.getPathOtherPage(), 'password' : passwd}
			gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
			
	def CreatePack(self, item=None, PackageName=None, typ=None):
		if item and PackageName and typ:
			filelist, count_f, count_d = self.getMarketList()
			kwargs={'func': 'BGmakearch', 'type' : typ, 'filelist': filelist, 'sourcedir' : getDirName(item.fullname), 'package' : PackageName }
			gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
			
	def CallbackMediaSearchString(self, kwargs=None):
		if kwargs:
			from .gcommanderlist_search import GcommanderListSearch
			self.session.open(GcommanderListSearch, kwargs)

	def __PlayListSetup(self, item, what, start=False):#Playlisten erstellen
		if start:
			if isinstance(item, CDirItem):
				kwargs={'func': what, 'dirname': item.fullname}
			elif isinstance(item, CFileItem):
				kwargs={'func': what, 'fileitem': item, 'dirname': getDirName(item.fullname)}
			gcommanderthread.add(ThreadItem(kwargs, self.nextSpinner()))
