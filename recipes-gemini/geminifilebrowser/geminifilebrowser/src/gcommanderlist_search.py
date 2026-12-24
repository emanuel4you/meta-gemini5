# -*- coding: utf-8 -*-
from .gcommandertools import *
from .gcommandertools import _

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox, GeminiSetupSmall, GeminiSpinner
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiInfoScreen import GeminiInfoScreen

from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Tools.BoundFunction import boundFunction
from Components.Sources.StaticText import StaticText
from Components.ActionMap import ActionMap
from Components.ConfigList import ConfigListScreen
from Components.config import config, ConfigSubsection, getConfigListEntry, NoSave
		
class MovieSearchSetup(GeminiSetupSmall):
	def __init__(self, session, searchstr, path, isdir):
		self.__path=path
		self.__isdir=isdir
		self.__searchstr=searchstr
		
		self["actions"] = ActionMap(["GActions"],
		{
			"exit": self.close,
			"green": self.KeyGreen
		}, -1)
		
		GeminiSetupSmall.__init__(self, session, [], exLogo=myLoadPixmap("search.svg", GCOMM_IMAGES),exText=_("Start"),exTitle=_("search by"))
		self.onLayoutFinish.append(self.__layoutFinished)

	def __layoutFinished(self):
		gpconfset.gcommander.entry0 = NoSave(ConfigText(default = self.__searchstr, fixed_size=False))
		gpconfset.gcommander.entry1 = NoSave(ConfigInteger(default=0, limits=(0, 3000)))

		list = []
		list.append(getConfigListEntry(_("Name"), gpconfset.gcommander.entry0))
		list.append(getConfigListEntry(_("Year"), gpconfset.gcommander.entry1))
		list.append(getConfigListEntry(_("Create additional INFO file"), gpconfset.gcommander.plus_info))
		list.append(getConfigListEntry(" "))
		list.append(getConfigListEntry(_("Search data via %s") %"IMDb", gpconfset.gcommander.msearch_imdb))
		list.append(getConfigListEntry(_("Search data via %s") %"TMDb", gpconfset.gcommander.msearch_tmdb))
		#list.append(getConfigListEntry(_("Search data via %s") %"TVDB", gpconfset.gcommander.msearch_tvdb))
		list.append(getConfigListEntry(_("Use language...?"), gpconfset.gcommander.msearch_lang))
		self["config"].setList(list)
		
	def KeyGreen(self):
		ConfigListScreen.saveAll(self)
		entry={}
		entry['str']=gpconfset.gcommander.entry0.getValue()
		entry['year']=gpconfset.gcommander.entry1.getValue()
		entry['imdb']=gpconfset.gcommander.msearch_imdb.getValue()
		entry['tmdb']=gpconfset.gcommander.msearch_tmdb.getValue()
		entry['tvdb']=gpconfset.gcommander.msearch_tvdb.getValue()
		entry['lang']=gpconfset.gcommander.msearch_lang.getValue()
		entry['path']=self.__path
		entry['isdir']=self.__isdir
		self.close(entry)

#---------------------------------------------------------------------------

class GcommanderListSearch(GPTileListScreen,GeminiSpinner):
	def __init__(self, session,parameter):
		self.__parameter=parameter
		self.itemlist=[]
		self.__genrelist=None
		self.running=True
		GPTileListScreen.__init__(self, session, "gcommanderlist_tile_2_6")
		GeminiSpinner.__init__(self,self,myLoadPixmap("gpicon_movieplayer.svg", GBROWSER_IMAGES))
		
	def firstStart(self):
		self.TmpCacheDir=GEMINICACHEDIR+"/search"
		CreateDir(self.TmpCacheDir)
		self.PrevDownloadCounter=[0,0,0]
		
		self.__tmdbPic=myLoadPixmap("tmdb.svg", GBROWSER_IMAGES)
		self.__imdbPic=myLoadPixmap("imdb.svg", GBROWSER_IMAGES)
		
		self.setLCDWidgets("LabelLCDTitle",_("Search"))
		self.setSpinnerLogo()
		self.afterMakeScreen()
		self.WidgetList.clear()
		self.fillWidgetList()
		self["Icon0"].hide()
		self["Icon1"].instance.setPixmap(myLoadPixmap("add_green.svg", GCOMM_IMAGES))
		self["Icon2"].hide()
		self.StartSearch()
		
	def getRunning(self):
		return self.running
		
	def StartSearch(self):
		searchstr=self.__parameter.get('str')
		searchyear=self.__parameter.get('year')
		if self.__parameter.get('tmdb') and not self.__genrelist:#wenn TMDB, Genre liste laden
			url="https://api.themoviedb.org/3/genre/movie/list"
			url +="?api_key="+API_Key_TMDB()
			url +="&language="+self.__parameter.get('lang')
			self.PrevDownloadCounter[0]+=1
			gpDownloader().start(url,self.__LoadData,'genre')
		
		if self.__parameter.get('tmdb'):#In TMDB suchen
			url="https://api.themoviedb.org/3/search/movie?query=" + urllib.quote_plus(searchstr)
			url +="&include_adult=True&api_key="+API_Key_TMDB()
			url +="&language="+self.__parameter.get('lang')
			#Log.e(url)
			self.PrevDownloadCounter[0]+=1
			gpDownloader().start(url,self.__LoadData,'tmdb')
		if self.__parameter.get('imdb'):#In IMDB suchen
			url="https://www.omdbapi.com/?t=" + urllib.quote_plus(searchstr)
			url +="&r=json&page=5&apikey="+API_Key_OMDB()
			if searchyear:
				url +="&y="+str(searchyear)
			#Log.e(url)
			self.PrevDownloadCounter[0]+=1
			gpDownloader().start(url,self.__LoadData,'imdb')
		
	def __LoadData(self,data):
		self.PrevDownloadCounter[1]+=1
		if data[0]=="error":
			Log.e("%s" %data[1])
		else:
			if data[0]=='genre':
				self.__genrelist=readjson(data[1])
			elif data[0]=='imdb':
				#Log.e(data)
				jdata = readjson(data[1])
				if jdata:
					val = jdata.get("Title")
					if val:
						item=CStreamItem()
						item.fullname="imdb"
						item.staticPic="imdb.svg"
						item.staticCover="no_cover.svg"
						item.name=str(val)
						item.metadata['Title']=item.name
						val = jdata.get("Year")
						if val:
							item.metadata['Date']=str(val)
						val = jdata.get("Plot")
						if val:
							item.metadata['Description']=str(val)
						val = jdata.get("imdbRating")
						if val:
							item.metadata['Rating']=str(val)
						val = jdata.get("Country")
						if val:
							item.metadata['Country']=str(val)
						val = jdata.get("Genre")
						if val:
							item.metadata['Genre']=str(val)
						val = jdata.get("Poster")
						if val and val.startswith("http"):
							item.dynPicUrl=str(val)
							item.dynPicPath=self.TmpCacheDir+"/IMDB.jpg"
						
						self.itemlist.append(item)
			elif data[0]=='tmdb':
				#Log.e(data)
				jdata = readjson(data[1])
				if jdata:
					count=0
					for x in jdata['results']:
						count += 1
						if count>5:#Die ersten 5 laden
							break
						mid = x.get("id")
						if mid:
							item=CStreamItem()
							item.fullname=mid
							item.staticPic="tmdb.svg"
							item.staticCover="no_cover.svg"
							val = x.get("title")
							if val:
								item.name=str(val)
								item.metadata['Title']=item.name
							val = x.get("vote_average")
							if val:
								item.metadata['Rating']=str(val)
							val = x.get("release_date")
							if val:
								item.metadata['Date']=str(val)
							val = x.get("overview")
							if val:
								item.metadata['Description']=str(val)
							item.metadata['genre_ids']=x.get("genre_ids")
							
							val = x.get("poster_path")
							if val:#Bild holen
								item.dynPicUrl="https://image.tmdb.org/t/p/w500/" + str(val)
								item.dynPicPath=self.TmpCacheDir+str(val)
						
							self.itemlist.append(item)
			elif isinstance(data[0],CStreamItem):#Restlichen Infos von TMDB geladen
				item=data[0]
				jdata = readjson(data[1])
				if jdata:
					countrielist=[]
					for countries in jdata.get("production_countries",[]):
						name=countries.get('name')
						if name:
							if name=="United States of America":
								name="USA"
							countrielist.append(str(name))
					if len(countrielist):
						item.metadata['Country']=",".join(countrielist)
					else:
						item.metadata['Country']=""
						
					if item.metadata.get('genre_ids') and self.__genrelist:
						genrelist=[]
						for x in item.metadata.get('genre_ids'):
							for genre in self.__genrelist.get('genres'):
								if genre.get('id',-1)==x:
									genrelist.append(str(genre.get('name',"")))
						if len(genrelist):
							item.metadata['Genre']=",".join(genrelist)
						else:
							item.metadata['Genre']=""
				self.__CopyResults(item)
				return
			
		if self.PrevDownloadCounter[1]==self.PrevDownloadCounter[0]:
			self.running=False
			self.setSpinnerLogo()
			self.PrevDownloadCounter[2]=1
			self.WidgetList.clear()
			self.fillWidgetList()
		
	def InternExit(self,restart=False,force=False):
		del self.picLoads
		del self.picLoads_conn
		pathRemove(self.TmpCacheDir)
		self.close()
		#cleanModul("Plugins.GP5.geminifilebrowser.gcommanderhelp",GBROWSER_DEBUG)
		#cleanModul("Plugins.GP5.geminifilebrowser.gcommanderlist",GBROWSER_DEBUG)
		cleanModul(__name__,GBROWSER_DEBUG)

	def setScreenIcons(self,item):
		if item.staticPic and len(item.staticPic):
			self.setLCDWidgets("PictureLCD",myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
		else:
			self.setLCDWidgets("PictureLCD",myLoadPixmap("unknown.svg", GBROWSER_IMAGES))

	def ExternMenu(self,menu):
		menu.append((_("New search"), "newsearch"))

	def ExtMenuCallback(self, what=None):
		if what[1]=="newsearch":
			self.session.openWithCallback(self.CallbackMediaSearchString, MovieSearchSetup, self.__parameter['str'], self.__parameter['path'], self.__parameter['isdir'])
			
	def CallbackMediaSearchString(self, kwargs=None):
		if kwargs:
			self.__parameter=kwargs
			self.StartSearch()
		
	def KeyGreen(self):
		item=self.getCurrentEntry()
		if item:
			if item.staticPic=="tmdb.svg":
				#download restliche Infos
				url = "https://api.themoviedb.org/3/movie/" + str(item.fullname)#fullname ist hier ID
				url +="?include_adult=True&api_key="+API_Key_TMDB()
				url +="&language="+self.__parameter.get('lang')
				self.PrevDownloadCounter[0]+=1
				Log.e(url)
				gpDownloader().start(url,self.__LoadData,item)
			else:
				self.__CopyResults(item)
				
	def __CopyResults(self,item):
		picfile = None
		infofile = None
		nfofile = None
		fullname=self.__parameter['path']
		
		if self.__parameter['isdir']==False:
			nfofile = cutExtension(fullname)+".nfo"
			if gpconfset.gcommander.plus_info.getValue():
				infofile = cutExtension(fullname)+".info"
			if item.dynPicPath:
				picfile = cutExtension(fullname)+".jpg"
		else:
			infofile = fullname + "/folder.nfo"
			if gpconfset.gcommander.plus_info.getValue():
				infofile = fullname + "/folder.info"
			if item.dynPicPath:
				if getExtension(item.dynPicPath)==".jpg":
					picfile = fullname + "/folder.jpg"
				if getExtension(item.dynPicPath)==".png":
					picfile = fullname + "/folder.png"
		try:
			if picfile:
				sh_move(item.dynPicPath,picfile)
			
			if infofile:
				with open(infofile, 'w') as cfile:
					if "Country" in item.metadata:
						cfile.write("Country: %s\n" %item.metadata["Country"])
					if "Genre" in item.metadata:
						cfile.write("Genre: %s\n" %item.metadata["Genre"])
					if "Rating" in item.metadata:
						cfile.write("Rating: %s\n" %item.metadata["Rating"])
					if "Date" in item.metadata:
						cfile.write("Date: %s\n" %item.metadata["Date"])
					if "Description" in item.metadata:
						cfile.write("Description: %s\n" %item.metadata["Description"])
					if "Title" in item.metadata:
						cfile.write("Title: %s\n" %item.metadata["Title"])
			if nfofile:
				CreateNfoFile(nfofile,item)
		except Exception as e:
			Log.e(e)
			self.session.open(MessageBox, str(e), MessageBox.TYPE_ERROR, timeout=5)
		self.KeyExitUp()

	def setTitleListProgressSym(self,item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=True):
		if self.MAX_X>1:
			self["Rating_on"].hide()
			self["Rating_bg"].hide()

		if isinstance(item, CStreamItem):
			if widget_rating:
				if 'Rating' in item.metadata:
					try:
						prozvalue = int(10*round(float(item.metadata['Rating']),1))
					except:
						prozvalue = 0
					if prozvalue >= 0 and prozvalue <= 100:
						if self.MAX_X>1:
							self["Rating_on"].setValue(prozvalue)
							self["Rating_on"].show()
							self["Rating_bg"].show()
			if widget_title:
				self[widget_title].setText("%s %s" %(_("Result(s) for"),getBaseName(self.__parameter['path'])))
			if widget_info:
				self["IconInfo"].show()
				text=""
				if 'Description' in item.metadata:
					text=item.metadata['Description']
				self[widget_info].setText(text)
				self[widget_info].show()
			if widget_text_list:
				self[widget_text_list].setText(item.name)
				self[widget_text_list].show()
			if widget_pic:#Bilder in Warteschlange oder Icons zeichnen
				if item.dynPicPath and pathExists(item.dynPicPath):
					pass
				else:
					if item.PicLoaded==False:
						if item.dynPicUrl and item.dynPicPath:
							item.PicLoaded=True
							item.widget_name=widget_pic
							#Log.e("start Download url=%s file=%s" %(item.dynPicUrl, item.dynPicPath))
							self.DownloadCounter[0]+=1
							gpDownloader().start(item.dynPicUrl,self.ListPicDownloaded,item,item.dynPicPath)
				
				if not self.createPicPages(item,widget_pic):
					self[widget_pic].setPixmap(myLoadPixmap(item.staticPic, GBROWSER_IMAGES))
					self[widget_pic].show()
			if widget_symbol:
				if item.dynPicPath:
					if item.staticPic=="tmdb.svg":
						self[widget_symbol].setPixmap(self.__tmdbPic)
					else:
						self[widget_symbol].setPixmap(self.__imdbPic)
					self[widget_symbol].show()

	def KeyInfo(self):
		item=self.getCurrentEntry()
		if item:
			if item.metadata.get('genre_ids') and self.__genrelist:
				genrelist=[]
				for x in item.metadata.get('genre_ids'):
					for genre in self.__genrelist.get('genres'):
						if genre.get('id',-1)==x:
							genrelist.append(str(genre.get('name',"")))
				if len(genrelist):
					item.metadata['Genre']=",".join(genrelist)
				else:
					item.metadata['Genre']=""
			self.session.openWithCallback(self.SetBackPositionPath, GeminiInfoScreen, item, self.itemlist)
