# -*- coding: utf-8 -*-
import os
import inspect

from .gbptools import *
from .gbptools import _
from .gVersion import gVersion
from Plugins.GP5.geminilocale.gVersion import gVersion as gpVersion

from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiSpinner, GeminiSetupSmall, GeminiCBox, GeminiTBox
from Plugins.GP5.geminicomm.SmallFileBrowser import SmallFileBrowser
from Plugins.GP5.geminicomm.GPTileListScreen import GPTileListScreen
from Plugins.GP5.geminicomm.GeminiMoveScreen import GeminiMoveScreen

from Screens.InputBox import InputBox
from Screens.MessageBox import MessageBox
from Components.Input import Input
from Components.ActionMap import ActionMap
from Components.config import getConfigListEntry
from Tools.BoundFunction import boundFunction
from enigma import eTimer

def _hasQButton():
	qdir = resolveFilename(SCOPE_PLUGINS, "GP5/geminiqbutton")
	return pathExists(os.path.join(qdir, "plugin.py")) or pathExists(os.path.join(qdir, "__pycache__"))

class HotKeyActionMap(ActionMap):
	def action(self, contexts, action):
		if action in HotKeysList and action in self.actions:
			res = self.actions[action](action)
			if res is not None:
				return res
			return 1
		else:
			return ActionMap.action(self, contexts, action)

class gBluePanel(GPTileListScreen, GeminiSpinner, gBPutils):
	def __init__(self, session):
		self.skinname = gpconfset.gbluepanel.skin_name.getValue()
		self.__quickkeyshow = gpconfset.gbluepanel.show_quickkeys.getValue()
		GPTileListScreen.__init__(self, session, self.skinname)
		GeminiSpinner.__init__(self, self, None)
		gBPutils.__init__(self)

		self.__newVersion = ""
		if gpVersion != "gp5-unstable 5.0":
			self.__newVersion = " (new GP)"

		self["hotactions"] = HotKeyActionMap(["GActions"],
		{
			"1": self.HotKey,
			"2": self.HotKey,
			"3": self.HotKey,
			"4": self.HotKey,
			"5": self.HotKey,
			"6": self.HotKey,
			"7": self.HotKey,
			"8": self.HotKey,
			"9": self.HotKey,
			"0": self.HotKey
		}, -1)

	def getRunning(self):
		return False

	def InternExit(self, restart=False, force=False):
		if self.menuLevel == "main":
			for x in self.mainlist:
				x.activ = 0
			item = self.getCurrentEntry()
			if item:
				item.activ = 1
		else:
			if isinstance(self.lastItem, BluePanelFolder):
				for x in self.lastItem.pluginlist:
					x.activ = 0
				item = self.getLastbeforExit()
				if item:
					item.activ = 1

			self.menuLevel = "main"
			self.itemlist = self.mainlist
			self.WidgetList.clear()
			self.fillWidgetList(False)
			self.SetBackPosition()
			return

		gpconfset.gbluepanel.save()
		self.saveJsonConfig()
		self.close(restart, self.session)
		cleanModul("Plugins.GP5.geminicomm.TileListScreen", GBLUEPANELDEBUG)
		cleanModul(__name__, GBLUEPANELDEBUG)

	def ExtSortCallback(self, what=None):
		if what and what[1].startswith("gcommanderlist_"):
			gpconfset.gbluepanel.skin_name.setValue(what[1])
			self.KeyExitUp(True)

	def firstStart(self):
		self.setSpinnerLogo()
		self["Icon2"].setPixmap(myLoadPixmap("skin_tile_yellow.svg" if (self.MAX_X == 1) else "skin_list_yellow.svg", GCOMM_IMAGES))
		self["Icon3"].setPixmap(myLoadPixmap("menu_neutral.svg", GCOMM_IMAGES))
		self["HighlightTitle"].setText("%s v%s    " % (_("BluePanel"), gVersion))
		self["Icon0"].hide()
		self["Icon1"].hide()

		self.itemlist = []

		self.Timer = eTimer()
		if hasattr(self.Timer, "callback"):
			self.Timer.callback.append(self.__pollNewPlugins)
		else:
			self.Timer_conn = self.Timer.timeout.connect(self.__pollNewPlugins)
		self.Timer.start(2000)

		self.__createMainList()
		self.WidgetList.clear()
		self.fillWidgetList(False)
		self.SetBackPosition()

	def SetBackPosition(self):
		for key, data in self.WidgetList.items():
			item = data["item"]
			if item.activ:
				self.NaviIndex = [key, data["p"], self.NaviIndex[2], self.NaviIndex[3]]
				self.fillScreen()
				return

		self.NaviIndex = [0, 0, 0, -1]
		self.fillScreen()

	def HotKey(self, key=None):
		if key is not None:
			Log.i(key)
			for x in self.mainlist:
				x.activ = 0
			for x in self.mainlist:
				if x.hotkey == key:
					x.activ = 1
					self.SetBackPosition()
					self.KeyOk()
					break

	def KeyInfo(self):
		item = self.getCurrentEntry()
		if isinstance(item, BluePanelItem) and PLUGINASSIFOUND:
			helppath = os.path.join(item.plugin.path, "jsonhelp/text.json")
			if pathExists(helppath):
				try:
					directOpenPluginAssistance(self, SetExtern=os.path.join(item.plugin.path, 'jsonhelp'))
				except Exception as e:
					Log.e(e)

	def KeyNull(self):
		self.HotKey("0")

	def KeyRed(self):
		self.HotKey("red")

	def KeyGreen(self):
		self.HotKey("green")

	def KeyBlue(self):
		self.HotKey("blue")

	def KeyMenu(self):
		menu = []
		self.ExternMenu(menu)
		if len(menu):
			skinname = self.getMenueButtonSkin() % "blue"
			self.session.openWithCallback(self.menuCallback, GeminiCBox, list=menu, BorderColor="blue", SelectionPicture="cursor_blue.svg", extraExit="blue", skinname=skinname, custom_animation=searchAnimation(skinname))

	def __createMainList(self):
		if pathExists(GEMINICACHEDIR + "/bluepaneldesktop.json"):
			self.readJsonConfig(GEMINICACHEDIR + "/bluepaneldesktop.json")
			self.ChecknewGeminiPlugins()
		if len(self.mainlist) == 0 and pathExists(GBP_CONFIG):
			self.readJsonConfig(GBP_CONFIG)
			self.ChecknewGeminiPlugins()
		if len(self.mainlist) == 0:
			self.createJsonConfig()

		self.itemlist = self.mainlist

	def __pollNewPlugins(self):
		if self.shown:
			self.ChecknewGeminiPlugins()

	def setScreenIcons(self, item):
		pic = self.__GetIconPixmap(item)
		self.setLCDWidgets("PictureLCD", pic)

	def __GetIconPixmap(self, item):
		pic = None
		if isinstance(item, BluePanelFolder):
			if item.extpic != "":
				if pathExists(item.extpic):
					pic = myLoadPixmap(item.extpic, "/")
				else:
					item.extpic = ""
			if pic is None:
				pic = myLoadPixmap(item.staticPic, GBP_IMAGES)
		elif isinstance(item, BluePanelItem):
			if item.extpic != "":
				if pathExists(item.extpic):
					pic = myLoadPixmap(item.extpic, "/")
				else:
					item.extpic = ""
			if pic is None and hasattr(item.plugin, 'iconstr') and item.plugin.iconstr:
				if pic is None and gpconfset.geminiGlobal.iconpackages.value == "none":
					pic = myLoadPixmap(item.plugin.path + "/images/gp" + getBaseName(item.plugin.iconstr), GBP_IMAGES)
			if pic is None and hasattr(item.plugin, 'iconstr') and gpconfset.geminiGlobal.iconpackages.value != "none":
				pathname = getBaseName(item.plugin.path)
				ifile = getBaseName(item.plugin.iconstr)
				ifile = cutExtension(ifile)
				pic = myLoadPixmap("%s.%s.svg" % (pathname, ifile), "/")
			if pic is None and item.plugin.icon:
				pic = item.plugin.icon
			if pic is None:
				pic = myLoadPixmap(item.staticPic, GBP_IMAGES)

		return pic

	def setTitleListProgressSym(self, item, widget_title, widget_info, widget_text_list=None, widget_desc_list=None, widget_pic=None, widget_symbol=None, widget_rating=None):
		if widget_pic:
			pic = self.__GetIconPixmap(item)
			self[widget_pic].setPixmap(pic)
			self[widget_pic].show()

		if widget_title:
			text = item.getName()
			self.setLCDWidgets("LabelLCDTitle", text)
			if self.MAX_X > 1:
				if item.hotkey != "none" and self.__quickkeyshow:
					text += " (%s %s)" % (_("Key"), _(item.hotkey))
				text += self.__newVersion
				self[widget_title].setText(text)
				self[widget_title].show()

			if isinstance(item, BluePanelItem) and PLUGINASSIFOUND:
				helppath = os.path.join(item.plugin.path, "jsonhelp/text.json")
				if pathExists(helppath):
					self["IconInfo"].show()
				else:
					self["IconInfo"].hide()

		if widget_text_list:
			text = item.getName()
			if item.hotkey != "none" and self.__quickkeyshow:
				text += " (%s %s)" % (_("Key"), _(item.hotkey))
			self[widget_text_list].setText(text)
			self[widget_text_list].show()

		if widget_desc_list:
			text = ""
			if isinstance(item, BluePanelItem):
				text = item.plugin.description
			elif isinstance(item, BluePanelFolder):
				text = "%d %s" % (len(item.pluginlist), _("Entrie(s)"))
			self[widget_desc_list].setText(text)
			self[widget_desc_list].show()

		if widget_info and self.MAX_X > 1:
			text = ""
			if isinstance(item, BluePanelItem):
				text = item.plugin.description
			elif isinstance(item, BluePanelFolder):
				text = "%d %s" % (len(item.pluginlist), _("Entrie(s)"))
			self[widget_info].setText(text)
			self[widget_info].show()

	def KeyOk(self):
		item = self.getCurrentEntry()
		if item:
			if isinstance(item, BluePanelItem):
				args = inspect.getfullargspec(item.plugin.__call__).args
				if len(args) == 2 and 'servicelist' in args:
					import Screens.InfoBar
					item.plugin(session=self.session, servicelist=Screens.InfoBar.InfoBar.instance.servicelist)
				elif 'session' in args:
					item.plugin(session=self.session)
			elif isinstance(item, BluePanelFolder):
				for x in self.mainlist:
					x.activ = 0
				item.activ = 1

				self.lastItem = item
				self.menuLevel = item.name
				self.itemlist = item.pluginlist
				self.NaviIndex = [0, 0, 0, -1]
				self.WidgetList.clear()
				self.fillWidgetList(False)
				self.SetBackPosition()

	def ExternMenu(self, menu):
		item = self.getCurrentEntry()
		menu.append((_("move entries"), "moveentries", None))
		menu.append((" ", "----"))
		menu.append((_("add plugin"), "addplugin", None))
		if self.menuLevel == "main":
			menu.append((_("create folder"), "newdir", None))
		if isinstance(item, BluePanelFolder):
			menu.append((" ", "----"))
			menu.append((_("delete folder"), "removedir", item))
			menu.append((_("rename folder"), "renamedir", item))
		if isinstance(item, BluePanelItem):
			menu.append((" ", "----"))
			if self.menuLevel == "main":
				menu.append((_("move to folder"), "movetofolder", item))
			else:
				menu.append((_("move to mainmenu"), "movetomainmenu", item))
			menu.append((_("delete entry"), "deleteplugin", item))
			menu.append((_("rename plugin"), "renameplugin", item))
		if item:
			if item.extpic != "":
				menu.append((_("use default icon"), "defaulticon", item))
			else:
				menu.append((_("change icon"), "changeicon", item))
			if self.menuLevel == "main":
				if item.hotkey == "none":
					menu.append((_("new Quickkey"), "newquickkey", item))
				else:
					menu.append((_("remove Quickkey"), "removequickkey", item))
		if self.menuLevel == "main":
			menu.append((" ", "----"))
			menu.append((_("reset all (BP) settings"), "resetBP", None))
			menu.append((" ", "----"))
			menu.append((_("Pluginmenu sort"), "sortpluginmenu", None))
			menu.append((_("Settings"), "settings", None))

	def menuCallback(self, what=None):
		if what is None:
			return
		item = what[2]
		if what[1] == "moveentries":
			if self.menuLevel == "main":
				self.session.openWithCallback(self.__callbackMove, GeminiMoveScreen, self.mainlist, self.NaviIndex[0], custom_animation=searchAnimation("gcomm_move_screen"))
			else:
				self.session.openWithCallback(self.__callbackMove, GeminiMoveScreen, self.lastItem.pluginlist, self.NaviIndex[0], custom_animation=searchAnimation("gcomm_move_screen"))
		elif what[1] == "addplugin":
			menu = []
			for x in self.getAllPlugins():
				menu.append((x.name, x))
			self.session.openWithCallback(self.__addPluginsCallback, GeminiCBox, menu, text=_("Select a plugin"), custom_animation=searchAnimation("gcomm_menu_screen"))
		elif what[1] == "newdir":
			for x in self.mainlist:
				x.activ = 0

			self.mainlist.append(self.createBluePanelFolder(_("folder"), 1))
			self.itemlist = self.mainlist
			self.NaviIndex = [0, 0, 0, -1]
			self.WidgetList.clear()
			self.fillWidgetList(False)
			self.SetBackPosition()
		elif what[1] == "removedir" or what[1] == "deleteplugin":
			if self.menuLevel == "main":
				try:
					self.mainlist.remove(item)
					self.itemlist = self.mainlist
					self.setPositionUp()
				except Exception as e:
					Log.e(e)
			else:
				try:
					self.lastItem.pluginlist.remove(item)
					self.itemlist = self.lastItem.pluginlist
					if len(self.itemlist) == 0:
						self.WidgetList.clear()
						self.fillWidgetList()
					else:
						self.setPositionUp()
				except Exception as e:
					Log.e(e)
		elif what[1] == "renamedir" or what[1] == "renameplugin":
			self.session.openWithCallback(boundFunction(self.__CallbackRename, item), InputBox, title=_("Please enter a name."), text=item.getName(), maxSize=False, visible_width=56, type=Input.TEXT)
		elif what[1] == "newquickkey":
			freekey = []
			for key in HotKeysList:
				freekey.append(("%s %s" % (_("Key"), _(key)), key))

			try:
				for x in self.mainlist:
					if x.hotkey != "none":
						freekey.remove(("%s %s" % (_("Key"), _(x.hotkey)), x.hotkey))
			except Exception as e:
				Log.e(e)

			self.session.openWithCallback(boundFunction(self.__setHotKey, item), GeminiCBox, freekey, text=_("Select a key"), custom_animation=searchAnimation("gcomm_menu_screen"))
		elif what[1] == "removequickkey":
			item.hotkey = "none"
			pos = self.getCurrentPosition()
			if pos:
				self.setTitleListProgressSym(item, "HighlightTitle", "HighlightInfo", "List%dText%d" % (pos[1], pos[0]), None, None, None)
		elif what[1] == "sortpluginmenu":
			plugin_list = plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU)
			self.session.openWithCallback(self.__CallbackSortPlugins, GeminiMoveScreen, plugin_list, 0, custom_animation=searchAnimation("gcomm_move_screen"))
		elif what[1] == "resetBP":
			text = "%s... %s?" % (_("really"), _("reset all (BP) settings"))
			self.session.openWithCallback(self.__CallbackAsk, MessageBox, text)
		elif what[1] == "changeicon":
			self.session.openWithCallback(boundFunction(self.__callbackIconChange, item), SmallFileBrowser, gpconfset.gbluepanel.last_icon_path.getValue(), showFiles=True, matchingPattern=r"^.*\.(png|svg)", custom_animation=searchAnimation("gcomm_file_browser"))
		elif what[1] == "defaulticon":
			item.extpic = ""
			pos = self.getCurrentPosition()
			if pos:
				self.setTitleListProgressSym(item, None, None, None, None, "List%dPic%d" % (pos[1], pos[0]), None)
		elif what[1] == "movetofolder":
			menu = []
			for x in self.mainlist:
				if isinstance(x, BluePanelFolder):
					menu.append((x.getName(), x))
			if len(menu):
				self.session.openWithCallback(boundFunction(self.__movePluginToFolderCallback, item), GeminiCBox, menu, text=_("Select a folder"), custom_animation=searchAnimation("gcomm_menu_screen"))
		elif what[1] == "movetomainmenu":
			self.mainlist.append(item)
			try:
				self.lastItem.pluginlist.remove(item)
				self.itemlist = self.lastItem.pluginlist
				if len(self.itemlist) == 0:
					self.WidgetList.clear()
					self.fillWidgetList()
				else:
					self.setPositionUp()
			except Exception as e:
				Log.e(e)
		elif what[1] == "settings":
			title = _("Settings") + " v%s" % gVersion
			clist = []
			clist.append(getConfigListEntry(_("show Quickkeys"), gpconfset.gbluepanel.show_quickkeys))
			if not _hasQButton():
				clist.append(getConfigListEntry(_("Start BluePanel over blue key? (Restart Enigma)"), gpconfset.gbluepanel.bp_over_bluekey))
			self.session.openWithCallback(self.__CallbackSetup, GeminiSetupSmall, clist, exTitle=title, custom_animation=searchAnimation("gcomm_setup_screen"))

	def __CallbackSetup(self, val=None):
		if val:
			self.__quickkeyshow = gpconfset.gbluepanel.show_quickkeys.getValue()
			self.fillScreen()

	def __movePluginToFolderCallback(self, item=None, what=None):
		if what and item:
			selFolder = what[1]
			selFolder.pluginlist.append(item)
			try:
				self.mainlist.remove(item)
			except Exception as e:
				Log.e(e)

			for x in self.mainlist:
				x.activ = 0
				if x == selFolder:
					x.activ = 1

			self.itemlist = self.mainlist
			self.NaviIndex = [0, 0, 0, -1]
			self.WidgetList.clear()
			self.fillWidgetList(False)
			self.SetBackPosition()

	def __callbackIconChange(self, item=None, picture=None):
		if picture and item:
			gpconfset.gbluepanel.last_icon_path.setValue(picture)
			item.extpic = picture
			pos = self.getCurrentPosition()
			if pos:
				self.setTitleListProgressSym(item, None, None, None, None, "List%dPic%d" % (pos[1], pos[0]), None)

	def __CallbackAsk(self, isok=None):
		if isok is True:
			self.createJsonConfig()
			self.itemlist = self.mainlist
			self.NaviIndex = [0, 0, 0, -1]
			self.WidgetList.clear()
			self.fillWidgetList()

	def __setHotKey(self, item=None, val=None):
		if val:
			item.hotkey = val[1]
			pos = self.getCurrentPosition()
			if pos:
				self.setTitleListProgressSym(item, "HighlightTitle", "HighlightInfo", "List%dText%d" % (pos[1], pos[0]), None, None, None)

	def __CallbackRename(self, item=None, newstr=None):
		if newstr:
			item.extname = newstr
			pos = self.getCurrentPosition()
			if pos:
				self.setTitleListProgressSym(item, "HighlightTitle", "HighlightInfo", "List%dText%d" % (pos[1], pos[0]), None, None, None)

	def __addPluginsCallback(self, what=None):
		if what is None:
			return
		plugin = what[1]

		if self.menuLevel == "main":
			for x in self.mainlist:
				x.activ = 0

			self.mainlist.append(self.createBluePanelItem(plugin, 1))
			self.itemlist = self.mainlist
			self.NaviIndex = [0, 0, 0, -1]
			self.WidgetList.clear()
			self.fillWidgetList(False)
			self.SetBackPosition()
		else:
			for x in self.lastItem.pluginlist:
				x.activ = 0

			self.lastItem.pluginlist.append(self.createBluePanelItem(plugin, 1))
			self.itemlist = self.lastItem.pluginlist
			self.NaviIndex = [0, 0, 0, -1]
			self.WidgetList.clear()
			self.fillWidgetList(False)
			self.SetBackPosition()

	def __callbackMove(self, newlist=None):
		if newlist:
			if self.menuLevel == "main":
				self.mainlist = newlist[:]
				self.itemlist = self.mainlist
				self.WidgetList.clear()
				self.fillWidgetList()
			else:
				self.lastItem.pluginlist = newlist[:]
				self.itemlist = self.lastItem.pluginlist
				self.WidgetList.clear()
				self.fillWidgetList()

	def __CallbackSortPlugins(self, slist=None):
		if slist:
			count = 0
			for x in slist:
				x.weight = count
				count += 1
