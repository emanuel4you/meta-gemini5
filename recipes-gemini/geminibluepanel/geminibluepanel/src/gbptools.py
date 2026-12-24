# -*- coding: utf-8 -*-
import os
import json
import inspect

from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _, Log

from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, SCOPE_CONFIG, pathExists
from Components.config import config
from Components.PluginComponent import plugins
from Plugins.Plugin import PluginDescriptor

GBLUEPANELDEBUG = 0
HotKeysList = ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9", "red", "green", "blue")

# Sortierungposition
SORT_PATH = 0
SORT_NAME = 1
SORT_WEIGHT = 2

# Pfade
GP4_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/")
GBP_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminibluepanel/")
GBP_CONFIG = resolveFilename(SCOPE_CONFIG, "bluepaneldesktop.json")
GBP_IMAGES = GBP_PATH + "images/"
IMAGES_PATH = resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml", "/images/"))
GEMINICACHEDIR = "/tmp/.cache/gemini"

def CopyFile(source, dest, checktime=False):
	try:
		if checktime:
			sourcetime = getFileTime(source)
			desttime = getFileTime(dest)
			if sourcetime - desttime > 0:
				copyfile(source, dest)
			else:
				Log.i("2old not copy")
		else:
			copyfile(source, dest)
	except Exception as e:
		Log.e(e)

def readSortConfig():
	Log.i("read JSON sort")
	sortlist = []
	try:
		with open(GEMINICACHEDIR + "/bluepaneldesktop.json", "r", encoding="utf-8") as f:
			tstr = json.loads(f.read())
		if tstr and tstr.get('sort'):
			data = tstr['sort']
			for x in data:
				entry = (str(x.get('path')), str(x.get('name')), x.get('weight'))
				sortlist.append(entry)
	except Exception as e:
		Log.e(e)
	return sortlist

class BluePanelItem(object):
	def __init__(self):
		self.name = ""
		self.staticPic = "icon_plugins.svg"
		self.activ = 0
		self.extname = ""
		self.extpic = ""
		self.hotkey = "none"
		self.plugin = None

	def getName(self):
		if self.extname:
			return self.extname
		return self.name

class BluePanelFolder(object):
	def __init__(self):
		self.name = ""
		self.staticPic = "folder.svg"
		self.activ = 0
		self.extname = ""
		self.extpic = ""
		self.hotkey = "none"
		self.pluginlist = []

	def getName(self):
		if self.extname:
			return self.extname
		return self.name

class gBPutils(object):
	def __init__(self):
		self.hidelist = []
		self.mainlist = []

	def getAllPlugins(self):
		plist = plugins.plugins.get(PluginDescriptor.WHERE_PLUGINMENU, [])[:]
		for p in plugins.plugins.get(PluginDescriptor.WHERE_EXTENSIONSMENU, []):
			if p in plist:
				continue
			if p.path:
				plist.append(p)
		return plist

	def createBluePanelItem(self, plugin, activ=0):
		item = BluePanelItem()
		item.name = plugin.name
		item.plugin = plugin
		item.activ = activ
		return item

	def createBluePanelFolder(self, name, activ=0):
		item = BluePanelFolder()
		item.name = name
		item.activ = activ
		return item

	def createJsonConfig(self):
		Log.i("create JSON")
		self.mainlist = []
		self.hidelist = []

		for p in plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU):
			if p.path and p.path.find(GP4_PATH) == 0:
				self.mainlist.append(self.createBluePanelItem(p))

		ext_item = self.createBluePanelFolder("Extensions-%s" % _("Folder"))
		for p in plugins.getPlugins(PluginDescriptor.WHERE_EXTENSIONSMENU):
			if p.name:
				if p.path and p.path.find(GP4_PATH) == 0:
					continue
				ext_item.pluginlist.append(self.createBluePanelItem(p))
		self.mainlist.append(ext_item)

		plu_item = self.createBluePanelFolder("Plugin-%s" % _("Folder"))
		for p in plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU):
			if p.path and p.path.find(GP4_PATH) == 0:
				continue
			plu_item.pluginlist.append(self.createBluePanelItem(p))
		self.mainlist.append(plu_item)

	def readJsonConfig(self, jsonfile):
		self.mainlist = []
		try:
			with open(jsonfile, "r", encoding="utf-8") as f:
				tstr = json.loads(f.read())
			if tstr:
				plist = self.getAllPlugins()

				def _foundPlugin(path, name):
					for x in plist:
						if x.path == path:
							if x.name == _(name) or x.name == name:
								return x
					return None

				data = tstr.get('entrys', [])
				for x in data:
					if x.get('type') and x.get('name') and x.get('path') and x.get('activ'):
						path = x.get('path')
						name = x.get('name')
						activ = x.get('activ')
						extname = x.get('extname', "")
						extpic = x.get('extpic', "")
						hotkey = x.get('hotkey', "none")

						if x['type'] == "plugin":
							plugin = _foundPlugin(str(path), str(name))
							if plugin:
								item = BluePanelItem()
								item.name = plugin.name
								item.activ = int(activ)
								item.plugin = plugin
								item.extname = str(extname)
								item.extpic = str(extpic)
								item.hotkey = str(hotkey)
								self.mainlist.append(item)

						if x['type'] == "folder":
							item = BluePanelFolder()
							item.name = str(name)
							item.pluginlist = []
							item.activ = int(activ)
							item.extname = str(extname)
							item.extpic = str(extpic)
							item.hotkey = str(hotkey)

							for y in x.get('entrys', []):
								if y.get('type') and y.get('name') and y.get('path') and y.get('activ'):
									p_path = y.get('path')
									p_name = y.get('name')
									p_activ = y.get('activ')
									p_extname = y.get('extname', "")
									p_extpic = y.get('extpic', "")
									p_hotkey = y.get('hotkey', "none")

									p_plugin = _foundPlugin(str(p_path), str(p_name))
									if p_plugin:
										pitem = BluePanelItem()
										pitem.name = p_plugin.name
										pitem.activ = int(p_activ)
										pitem.plugin = p_plugin
										pitem.extname = str(p_extname)
										pitem.extpic = str(p_extpic)
										pitem.hotkey = str(p_hotkey)
										item.pluginlist.append(pitem)

							self.mainlist.append(item)

				data = tstr.get('hide', [])
				for x in data:
					if x.get('name') and x.get('path'):
						self.hidelist.append([str(x.get('path')), str(x.get('name'))])

		except Exception as e:
			Log.e(e)
		Log.e("read JSON %d" % len(self.mainlist))

	def ChecknewGeminiPlugins(self):
		def _foundInPluginList(path, name):
			for item in self.mainlist:
				if isinstance(item, BluePanelItem):
					if item.plugin.path == path and item.plugin.name == name:
						return True
				elif isinstance(item, BluePanelFolder):
					for y in item.pluginlist:
						if y.plugin.path == path and y.plugin.name == name:
							return True
			return False

		def _foundInHideList(path, name):
			for x in self.hidelist:
				if x[0] == path and x[1] == name:
					return True
			return False

		if pathExists("/var/.newgeminiplugin"):
			plugins.readPluginList(resolveFilename(SCOPE_PLUGINS))
			pathRemove("/var/.newgeminiplugin")
			Log.i("check new Gemini-Plugins")
			for p in self.getAllPlugins():
				if p.path and p.path.find(GP4_PATH) == 0:
					if not _foundInPluginList(p.path, p.name):
						if not _foundInHideList(p.path, p.name):
							item = BluePanelItem()
							item.name = p.name
							item.activ = 0
							item.plugin = p
							self.mainlist.append(item)

	def saveJsonConfig(self):
		Log.i("save JSON %s" % len(self.mainlist))
		try:
			with open(GEMINICACHEDIR + "/bluepaneldesktop.json", "w", encoding="utf-8") as cfile:
				cfile.write("{\n\t\"entrys\": [\n")
				llen = len(self.mainlist)
				lcount = 0
				for x in self.mainlist:
					lcount += 1
					if isinstance(x, BluePanelItem):
						cfile.write("\t{\"type\":\"plugin\",\"activ\":\"%d\",\"name\":\"%s\",\"extname\":\"%s\",\"extpic\":\"%s\",\"path\":\"%s\",\"hotkey\":\"%s\"}" % (x.activ, x.name, x.extname, x.extpic, x.plugin.path, x.hotkey))

					if isinstance(x, BluePanelFolder):
						cfile.write("\t{\"type\":\"folder\",\"activ\":\"%d\",\"name\":\"%s\",\"extname\":\"%s\",\"extpic\":\"%s\",\"path\":\" \",\"hotkey\":\"%s\"," % (x.activ, x.name, x.extname, x.extpic, x.hotkey))
						cfile.write("\n\t\t\"entrys\": [\n")
						elen = len(x.pluginlist)
						ecount = 0
						for y in x.pluginlist:
							ecount += 1
							cfile.write("\t\t{\"type\":\"plugin\",\"activ\":\"%d\",\"name\":\"%s\",\"extname\":\"%s\",\"extpic\":\"%s\",\"path\":\"%s\",\"hotkey\":\"%s\"}" % (y.activ, y.name, y.extname, y.extpic, y.plugin.path, y.hotkey))
							if ecount != elen:
								cfile.write(",\n")
							else:
								cfile.write("\n")
						cfile.write("\t\t]\n\t}")
					if lcount != llen:
						cfile.write(",\n")
					else:
						cfile.write("\n")
				cfile.write("\t],\n")

				plist = plugins.getPlugins(PluginDescriptor.WHERE_PLUGINMENU)
				llen = len(plist)
				lcount = 0
				cfile.write("\n\t\"sort\": [\n")
				for p in plist:
					lcount += 1
					cfile.write("\t{\"path\":\"%s\",\"name\":\"%s\",\"weight\":%d}" % (p.path, p.name, p.weight))
					if lcount != llen:
						cfile.write(",\n")
					else:
						cfile.write("\n")
				cfile.write("\t],\n")

				llen = len(self.hidelist)
				lcount = 0
				cfile.write("\n\t\"hide\": [\n")
				for x in self.hidelist:
					lcount += 1
					cfile.write("\t{\"path\":\"%s\",\"name\":\"%s\"}" % (x[0], x[1]))
					if lcount != llen:
						cfile.write(",\n")
					else:
						cfile.write("\n")
				cfile.write("\t]\n")
				cfile.write("}\n")
		except Exception as e:
			Log.e(e)
