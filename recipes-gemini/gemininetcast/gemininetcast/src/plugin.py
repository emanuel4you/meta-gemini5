# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _

from Plugins.Plugin import PluginDescriptor
from Components.config import ConfigSubsection, ConfigOnOff, ConfigSelection, ConfigInteger, ConfigText, ConfigDirectory, ConfigSet
try:
    from enigma import eUriResolver
except ImportError:
    eUriResolver = None

#netcast
gpconfset.gemininetcast = ConfigSubsection()
gpconfset.gemininetcast.upnp_playlist = ConfigOnOff(default=True)
gpconfset.gemininetcast.hls_render = ConfigOnOff(default=False)
gpconfset.gemininetcast.last_icon_path = ConfigText(default = '/data')#letzter Pfad für Iconauswahl
gpconfset.gemininetcast.read_playlist = ConfigOnOff(default=True)
gpconfset.gemininetcast.sort_playlist = ConfigOnOff(default=True)
gpconfset.gemininetcast.long_exit = ConfigOnOff(default=True)#Wenn ich in untermenüs bin nicht raus
gpconfset.gemininetcast.short_exit = ConfigOnOff(default=True)
gpconfset.gemininetcast.display_pics = ConfigOnOff(default=True)
gpconfset.gemininetcast.limit = ConfigInteger(default=50, limits=(10, 500))
menu = [("0", _("off"))]
for x in range(1, 10):
	menu.append((str((x)*64), str(x*64) + " kbps"))
gpconfset.gemininetcast.bitrate = ConfigSelection(default="128", choices=menu)
gpconfset.gemininetcast.onlympeg = ConfigOnOff(default=True)
#-----nur noch für web
menu = [("sorting_off",_("not sort"))]
menu.append(("sorting_bitrate",_("Bitrate")))
menu.append(("sorting_name_a_z",_("Name") + " (a-z)"))
menu.append(("sorting_name_z_a",_("Name") + " (z-a)"))
gpconfset.gemininetcast.sortNetcast = ConfigSelection(default="sorting_off", choices=menu)
#-----
gpconfset.gemininetcast.sort_netcast=ConfigText(default="")
gpconfset.gemininetcast.autostart_netcast=ConfigText(default="")
gpconfset.gemininetcast.search_netcast=ConfigSet(default=["","","","","","","","",""],choices=["","","","","","","","",""])
gpconfset.gemininetcast.skin_name=ConfigText(default="gcommanderlist_tile_3_7")
gpconfset.gemininetcast.remove_tmpdir = ConfigOnOff(default=False)
#ripper
gpconfset.gsripper = ConfigSubsection()
gpconfset.gsripper.destdir = ConfigDirectory(default = "/media/hdd")
gpconfset.gsripper.conststream = ConfigOnOff(default=False)
gpconfset.gsripper.endbyMB = ConfigInteger(default=0, limits=(0, 10000))
menu = [("none",_("off"))]
menu.append(("FreeAmp/2.1", "FreeAmp/2.1"))
menu.append(("Streamripper", "Streamripper"))
menu.append(("Dreambox", "Dreambox"))
gpconfset.gsripper.useragent = ConfigSelection(default="none", choices = menu)
menu = [("none",_("off"))]
menu.append(("always", _("always")))
menu.append(("never", _("never")))
menu.append(("larger", _("larger")))
gpconfset.gsripper.overwrite = ConfigSelection(default="none", choices = menu)
#epg
#gpconfset.gemininetcast.epgupdatelast=ConfigSet(default=[],choices=[])
gpconfset.gemininetcast.showepgsymbol = ConfigOnOff(default=False)
gpconfset.gemininetcast.epgAutoUpdate = ConfigOnOff(default=False)

menu=[("dvb-tv",_("use a DVB-TV-Channel")),("dvb-radio",_("use a DVB-Radio-Channel")),("tvgid",_("use TVG-ID"))]
gpconfset.gemininetcast.epgchanneltyp = ConfigSelection(default="dvb-tv", choices=menu)

CreateDir(NETCASTPLAYLISTFOLDER+"/server")

from .netcastresolver import NetcastUriResolver
NetcastUriResolver.instance=None
def _NetcastStartResolver(schemas):
	NetcastUriResolver.instance = NetcastUriResolver(schemas)
	if eUriResolver is not None:
		eUriResolver.addResolver(NetcastUriResolver.instance)

def startnetcast(session, **kwargs):
	from .netcast import Netcast
	session.openWithCallback(Restart_startnetcast, Netcast)
	
def Restart_startnetcast(restart,session):
	if restart:
		from .netcast import Netcast
		session.openWithCallback(Restart_startnetcast, Netcast)
	
def startgsripper(session, **kwargs):
	from .ripper import GSripper
	session.open(GSripper)
	
def upnp_start(reason, **kwargs):
	if reason == 0:
		playlistServer=[]
		for ser,val in NETCASTSERVER.items():
			api=ser.split("_")[1]
			func=myImportModule("Plugins.GP5.lib.%s_static:UpnpStart" %api)
			if func:
				func(val)
				#Log.e(ser)
			if val.mediatype=="playlist":
				playlistServer.append(val)
		
		if gpconfset.gemininetcast.upnp_playlist.getValue() and len(playlistServer):
			from .netcastplaylistupnp import UpnpStart
			UpnpStart(playlistServer)
	
def mainstart(**kwargs):
	if kwargs['reason']==0:
		ReadServicetype()
		ReadDVB2TVGid()
		from .netcastfile import readServerList
		readServerList()
		from .netcastepg import gpepgloader
		#Resolver
		serverList=[]
		for ser,val in NETCASTSERVER.items():
			serverList.append(val.ID)
			if val.mediatype=="api":#LibInit bei APIs
				api=ser.split("_")[1]
				func=myImportModule("Plugins.GP5.lib.%s_static:LibInit" %api)
				if func:
					func()

		_NetcastStartResolver(serverList)
	else:
		WriteServicetype()
		WriteDVB2TVGid()
		from .netcastepg import gpepgloader
		gdownloadthread.stopThread()
		gpepgloader.stopThread()
		#LibDel bei APIs
		for ser,val in NETCASTSERVER.items():
			if val.mediatype=="api":
				func=myImportModule("Plugins.GP5.lib.%s_static:LibDel" %ser[14:])
				if func:
					func()
		#if gpconfset.gemininetcast.upnp_playlist.getValue():
		#	from netcastplaylistupnp import UpnpStop
		#	UpnpStop()

#--------------------------------

def _isBouquetAndOrRoot(csel):
	if csel.movemode:
		return (False, False)
	inBouquet = csel.getMutableList() is not None
	current_root = csel.getRoot()
	current_root_path = current_root and current_root.getPath()
	inBouquetRootList = current_root_path and current_root_path.find('FROM BOUQUET "bouquets.') != -1 #FIXME HACK
	Log.w("inBouquet: %s, current_root_path %s, inBouquetRootList %s" %(inBouquet, current_root_path, inBouquetRootList))
	return (inBouquet, inBouquetRootList)
		
def check_is_netcastchannel(csel):#Menue wird nur angezeigt bei netcast oder idURI
	if not csel.getCurrentSelection().getPath().startswith("netcast") or csel.getCurrentSelection().type!=eServiceReference.idURI:
		return False
	inBouquet, inBouquetRootList = _isBouquetAndOrRoot(csel)
	return  inBouquet and not inBouquetRootList
	
def check_is_dvbchannel(csel):
	if csel.getCurrentSelection().type!=eServiceReference.idDVB:
		return False
	inBouquet, inBouquetRootList = _isBouquetAndOrRoot(csel)
	return  inBouquet and not inBouquetRootList

def changeonlineepg(session, ref, csel, **kwargs):
	from .netcastdvbonline import ChangeEPGOnlineAssign
	ChangeEPGOnlineAssign(session,ref,csel)

def changeepgassign(session, ref, csel, **kwargs):
	from .netcastsetepg import ChangeEPGAssign
	session.open(ChangeEPGAssign,ref, csel)
	
def changeservicetype(session, ref, csel, **kwargs):
	from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox
	from Plugins.GP5.geminicomm.GeminiBouquetClass import ServiceTypMenue
	menu=[]
	service=ref.toString()
	try:
		reftyp = GetServicetype(CreateNeutralRef(service)[0])
		if not reftyp:
			reftyp = int(service.split(":", 1)[0])
	except:
		reftyp = 1
	ServiceTypMenue(menu, reftyp, service, _("Set Servicetype"))
	session.open(GeminiCBox, list=menu, ExternExit=ExternCboxExit, custom_animation=searchAnimation("gcomm_menu_screen"))
	
def changelogo(session, ref, csel, **kwargs):
	from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
	from Tools.BoundFunction import boundFunction
	session.openWithCallback(boundFunction(__callbackLogoChange, ref), SmallFileBrowser, gpconfset.gemininetcast.last_icon_path.getValue(), showFiles=True, matchingPattern="^.*\.(png|jpg)", custom_animation=searchAnimation("gcomm_file_browser"))
	
def __callbackLogoChange(ref=None, picture=None):
	if picture and ref:
		gpconfset.gemininetcast.last_icon_path.setValue(picture)
		refname,channelname = CreateNeutralRef(ref.toString())
		if refname:
			filename="%s/%s%s" %(GNETCAST_PICONPOOL,refname,getExtension(picture))
			copyfile(picture,filename)
	
def ExternCboxExit(session,what=None):
	if not what:
		return
	#Log.e(what)
	name, func, service, reftyp = what
	SetServicetype(CreateNeutralRef(service)[0],reftyp)
	if session:
		ref=session.nav.getCurrentlyPlayingServiceReference()
		session.nav.playService(ref,forceRestart=True)

#--------------------------------

def Plugins(**kwargs):
	list=[]
	list.append(PluginDescriptor(name=_("Dreamnetcast"), description=_("Video-Streams, Audio-Streams and EPG-Loader"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startnetcast, icon="images/icon_netcast.svg", needsRestart=True))
	list.append(PluginDescriptor(name=_("Streamripper"), description=_("record Internet-Audio-Streams"), where = PluginDescriptor.WHERE_PLUGINMENU, fnc=startgsripper, icon="images/icon_gsripper.svg", needsRestart=True))
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART,fnc=mainstart))
	list.append(PluginDescriptor(where=PluginDescriptor.WHERE_UPNP, fnc=upnp_start))
	list.append(PluginDescriptor(name=_("Set EPG reference"), description=_("Set EPG reference"), where = PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, fnc=changeepgassign, helperfnc=check_is_netcastchannel))
	list.append(PluginDescriptor(name=_("Set Servicetype"), description=_("Set Servicetype"), where = PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, fnc=changeservicetype, helperfnc=check_is_netcastchannel))
	list.append(PluginDescriptor(name=_("change logo"), description=_("change logo (Restart Enigma required)"), where = PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, fnc=changelogo, helperfnc=check_is_netcastchannel))
	list.append(PluginDescriptor(name=_("Set Online-EPG"), description=_("Set Online-EPG"), where = PluginDescriptor.WHERE_CHANNEL_CONTEXT_MENU, fnc=changeonlineepg, helperfnc=check_is_dvbchannel))
	return list
