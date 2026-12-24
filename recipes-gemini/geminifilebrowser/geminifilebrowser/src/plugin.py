# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.Plugin import PluginDescriptor
from Components.config import config, ConfigSubsection, ConfigText, ConfigSelection, ConfigOnOff, ConfigInteger, ConfigDirectory
from enigma import getDesktop, iPlayableService, iServiceInformation
from skin import loadSkin, colorNames
from Screens.Screen import Screen
from Plugins.GP5.geminilocale.gLocale import Log

if getDesktop(0).size().width() == 2560 and pathExists(GBROWSER_PATH + "skin_2560.xml") and isAIOImage:
	loadSkin(GBROWSER_PATH + "skin_2560.xml")
elif getDesktop(0).size().width() == 1920 and pathExists(GBROWSER_PATH + "skin_1920.xml"):
	loadSkin(GBROWSER_PATH + "skin_1920.xml")
else:
	loadSkin(GBROWSER_PATH + "skin.xml")
loadSkinHelpVariables()

#gComamnder
gpconfset.gcommander = ConfigSubsection()
gpconfset.gcommander.listl_path = ConfigText(default = '/')#letzter Pfad links
gpconfset.gcommander.listr_path = ConfigText(default = '/')#letzter Pfad rechts
gpconfset.gcommander.ssf = ConfigOnOff(default=True)#Show System-Dateien
gpconfset.gcommander.okisgreen = ConfigOnOff(default=False)#ok ist Grün
gpconfset.gcommander.ask = ConfigOnOff(default=True)#nachfragen vor delete, copy oder move
gpconfset.gcommander.sortItems=ConfigText(default="sortname_a_z")
gpconfset.gcommander.long_exit = ConfigOnOff(default=True)
#MediaSearch
gpconfset.gcommander.msearch_lang = ConfigText(default = 'de')
gpconfset.gcommander.msearch_imdb = ConfigOnOff(default=True)#suche in IMDB
gpconfset.gcommander.msearch_tmdb = ConfigOnOff(default=True)#suche in TMDB
gpconfset.gcommander.msearch_tvdb = ConfigOnOff(default=False)#suche in TVDB
gpconfset.gcommander.plus_info = ConfigOnOff(default=False)
#Movie
gpconfset.gcommander.movie_skinname=ConfigText(default="gcommanderlist_tile_2_6")
gpconfset.gcommander.movie_sort=ConfigText(default="sortname_a_z")
gpconfset.gcommander.movie_lastpath=ConfigText(default = '/media')
gpconfset.gcommander.movie_cut_ext = ConfigOnOff(default=False)
gpconfset.gcommander.movie_long_exit = ConfigOnOff(default=True)
#Bilder
gpconfset.gcommander.picture_skinname=ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gcommander.picture_sort=ConfigText(default="sortname_a_z")
gpconfset.gcommander.picture_lastpath=ConfigText(default = '/media')
gpconfset.gcommander.picture_cut_ext = ConfigOnOff(default=False)
gpconfset.gcommander.picture_read_metadata = ConfigOnOff(default=True)
gpconfset.gcommander.picture_long_exit = ConfigOnOff(default=True)
#Sound
gpconfset.gcommander.sound_skinname=ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gcommander.sound_sort=ConfigText(default="sortname_a_z")
gpconfset.gcommander.sound_lastpath=ConfigText(default = '/media')
gpconfset.gcommander.sound_cut_ext = ConfigOnOff(default=False)
gpconfset.gcommander.sound_load_inet = ConfigOnOff(default=False)
gpconfset.gcommander.sound_long_exit = ConfigOnOff(default=True)
#Upnp
gpconfset.gcommander.upnp_skinname = ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gcommander.upnp_ts_as_movie = ConfigOnOff(default=False)
gpconfset.gcommander.upnp_long_exit = ConfigOnOff(default=True)
gpconfset.gcommander.upnp_only_remote = ConfigOnOff(default=True)
gpconfset.gcommander.upnp_short_exit = ConfigOnOff(default=False)
#Files
gpconfset.gcommander.files_skinname=ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gcommander.files_sort=ConfigText(default="sortname_a_z")
gpconfset.gcommander.files_lastpath=ConfigText(default = '/media')
gpconfset.gcommander.files_ssf = ConfigOnOff(default=True)
#Playlist
menu = [("off",_("off")),("first",_("first level")),("all",_("all levels"))]
gpconfset.gcommander.playlist_subfolder = ConfigSelection(default="off", choices=menu)
gpconfset.gcommander.playlist_name = ConfigText("", fixed_size=False)
menu = [("full",_("full")),("relativ",_("relativ"))]
gpconfset.gcommander.playlist_pathtyp = ConfigSelection(default="full", choices=menu)
gpconfset.gcommander.playlist_readmeta = ConfigOnOff(default=True)
gpconfset.gcommander.playlist_lastplaylist = ConfigDirectory(default = "/tmp/test.m3u")
menu = [("self",_("same folder")),("data","/data/playlists")]
gpconfset.gcommander.playlist_indir = ConfigSelection(default="data", choices=menu)
menu = [("self",_("Bouquetname=Playlistname")),("edit",_("Enter the bouquetname")),("generate",_("Read bouquetname from playlist"))]
gpconfset.gcommander.playlist_inBouquet = ConfigSelection(default="self", choices=menu)
#-----------------------------------------------------------------

def backgroundstart(**kwargs):
	if kwargs['reason']==1:
		CHidefile.saveHideEntrys()
		gcommanderthread.stopThread()
		upnpbrowser.exitUpnpclient()
	else:
		CHidefile.loadHideEntrys()

def startGcommander(session, **kwargs):
	from .gcommander import Gcommander
	session.open(Gcommander)
	
def startFileBrowser(session, **kwargs):
	from .gcommanderlist_files import GcommanderListFile
	session.openWithCallback(Restart_startFileBrowser, GcommanderListFile)
	
def Restart_startFileBrowser(restart,session):
	if restart:
		from .gcommanderlist_files import GcommanderListFile
		session.openWithCallback(Restart_startFileBrowser, GcommanderListFile)
	
def startMovieThrumbView(session, **kwargs):
	from .gcommanderlist_movie import GcommanderListMovie
	session.openWithCallback(Restart_GcommanderListMovie, GcommanderListMovie)
	
def Restart_GcommanderListMovie(restart,session):
	if restart:
		from .gcommanderlist_movie import GcommanderListMovie
		session.openWithCallback(Restart_GcommanderListMovie, GcommanderListMovie)
	
def startPictureThrumbView(session, **kwargs):
	from .gcommanderlist_pic import GcommanderListPicture
	session.openWithCallback(Restart_GcommanderListPicture, GcommanderListPicture)
	
def Restart_GcommanderListPicture(restart,session):
	if restart:
		from .gcommanderlist_pic import GcommanderListPicture
		session.openWithCallback(Restart_GcommanderListPicture, GcommanderListPicture)
	
def startMusicThrumbView(session, **kwargs):
	from .gcommanderlist_sound import GcommanderListSound
	session.openWithCallback(Restart_GcommanderListSound, GcommanderListSound)

def Restart_GcommanderListSound(restart,session):
	if restart:
		from .gcommanderlist_sound import GcommanderListSound
		session.openWithCallback(Restart_GcommanderListSound, GcommanderListSound)
		
def startUpnpThrumbView(session, **kwargs):
	from .gcommanderlist_upnp import GcommanderListUpnp
	session.openWithCallback(Restart_GcommanderListUpnp, GcommanderListUpnp)

def Restart_GcommanderListUpnp(restart,session):
	if restart:
		from .gcommanderlist_upnp import GcommanderListUpnp
		session.openWithCallback(Restart_GcommanderListUpnp, GcommanderListUpnp)

def Plugins(**kwargs):
	list=[]
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART,fnc=backgroundstart, needsRestart = True))
	list.append(PluginDescriptor(name="gCommander", description=_("2 panels File-Commander"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startGcommander, icon="images/icon_ecommander.svg"))
	list.append(PluginDescriptor(name=_("Files"), description=_("Dreambox File Browser"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startFileBrowser, icon="images/icon_filebrowser.svg"))
	list.append(PluginDescriptor(name=_("Videos"), description=_("Dreambox Movie Browser"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startMovieThrumbView, icon="images/icon_movieplayer.svg"))
	list.append(PluginDescriptor(name=_("Pictures"), description=_("Dreambox Picture Browser"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startPictureThrumbView, icon="images/icon_picplayer.svg"))
	list.append(PluginDescriptor(name=_("Music"), description=_("Dreambox Music Browser"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startMusicThrumbView, icon="images/icon_musicplayer.svg"))
	list.append(PluginDescriptor(name=_("UPnP/DLNA"), description=_("Client for UPnP/DLNA-Server"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startUpnpThrumbView, icon="images/icon_upnpbrowser.svg"))
	return list
