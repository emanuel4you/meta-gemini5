# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

from __future__ import print_function
from Components.ActionMap import ActionMap, NumberActionMap
from Components.Label import Label
from Components.config import config, NoSave, ConfigText, ConfigSelection, getConfigListEntry
from Components.ConfigList import ConfigList, ConfigListScreen
from Components.Sources.List import List
from Screens.Screen import Screen
from Screens.MessageBox import MessageBox
from Screens.ChoiceBox import ChoiceBox
from re import sub as re_sub
import json, sqlite3
from .plugin import _, sz_w
from Components.Converter.DreamMediaInfo import getJsonLinksData, resetJsonLinksData
from .dmi_api import _db_get_select

class dmiDataManagerTMDBlinks(Screen):
	if sz_w >= 2560:
		skin = """
		<screen backgroundColor="#ff000000" flags="wfNoBorder" name="dmiDataManagerTMDBlinks" position="center,center" size="1920,1080">
			<eLabel backgroundColor="#41535c" cornerDia="40,top" position="0,0" size="1920,70" zPosition="-1"/>
			<eLabel backgroundColor="#28343b" cornerDia="40,bottom" position="0,70" size="1920,1010" zPosition="-3"/>
			<widget backgroundColor="#41535c" font="Regular;42" foregroundColor="white" position="60,12" render="Label" size="1280,48" source="Title"/>
			<widget backgroundColor="#41535c" font="Regular;40" foregroundColor="white" halign="right" position="1360,14" render="Label" size="500,40" source="global.CurrentTime">
				<convert type="ClockToText">Format:%a %d.%m.  %H:%M</convert>
			</widget>
			<eLabel backgroundColor="#13191c" cornerDia="40" position="20,100" size="1880,880" zPosition="-2"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="50,115" size="140,45" text="Title" transparent="1"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="850,115" size="220,45" text="content-Titel" transparent="1"/>
			<eLabel font="Regular;36" foregroundColor="#768b94" position="1610,115" size="270,45" text="Tmdb-ID / json" transparent="1"/>
			<eLabel backgroundColor="#41535c" position="40,170" size="1840,2" zPosition="1"/>
			<widget enableWrapAround="1" position="40,200" render="Listbox" scrollbarMode="showOnDemand" size="1840,754" source="list" transparent="1">
				<convert type="TemplatedMultiContent">
				{"template":[MultiContentEntryText(pos=(20,0),size=(780,58),flags=RT_VALIGN_CENTER,text=0),
				MultiContentEntryText(pos=(815,0),size=(30,58),flags=RT_VALIGN_CENTER,text=3),
				MultiContentEntryText(pos=(865,0),size=(740,58),flags=RT_VALIGN_CENTER,text=1),
				MultiContentEntryText(pos=(1660,0),size=(160,58),flags=RT_VALIGN_CENTER,text=2)],
				"fonts":[gFont("Regular",36)],"itemHeight":58}
				</convert>
			</widget>
			<eLabel backgroundColor="green" cornerDia="40,bottom" position="0,1062" size="640,18"/>
			<eLabel backgroundColor="blue" cornerDia="40,bottom" position="1280,1062" size="640,18"/>
			<eLabel backgroundColor="yellow" position="620,1062" size="680,18"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_green" position="0,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_yellow" position="640,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
			<widget backgroundColor="#28343b" font="Regular;36" foregroundColor="white" halign="center" name="key_blue" position="1280,1000" shadowBlur="5.0" shadowColor="black" size="640,44"/>
		</screen>"""
	elif sz_w >= 1920:
		skin = """
		<screen position="center,110" size="1800,930">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="20,90" size="750,40" text="EPG-Title"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="830,90" size="750,40" text="content-Titel"/>
			<eLabel font="Regular;32" foregroundColor="yellow" position="1620,90" size="150,40" text="Tmdb-id"/>
			<widget enableWrapAround="1" position="10,150" size="1780,765" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":[
				MultiContentEntryText(pos=(10,0),size=(730,45),flags=RT_VALIGN_CENTER,text=0),
				MultiContentEntryText(pos=(780,0),size=(30,45),flags=RT_VALIGN_CENTER,text=3),
				MultiContentEntryText(pos=(820,0),size=(730,45),flags=RT_VALIGN_CENTER,text=1),
				MultiContentEntryText(pos=(1620,0),size=(100,45),flags=RT_VALIGN_CENTER,text=2)],
				"fonts":[gFont("Regular",28)],"itemHeight":45}
				</convert>
			</widget>
		</screen>"""
	else:
		skin = """
		<screen position="center,80" size="1200,610">
			<layout name="Button_Big"/>
			<layout name="Button_Big_name"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="15,60" size="540,30" text="EPG-Title"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="580,60" size="540,30" text="content-Title"/>
			<eLabel font="Regular;24" foregroundColor="yellow" position="1070,60" size="100,30" text="Tmdb-id"/>
			<widget enableWrapAround="1" position="10,100" size="1180,504" render="Listbox" scrollbarMode="showOnDemand" source="list">
				<convert type="TemplatedMultiContent">
				{"template":
				[MultiContentEntryText(pos=(10,0),size=(530,28),flags=RT_VALIGN_CENTER,text=0),
				MultiContentEntryText(pos=(540,0),size=(30,28),flags=RT_VALIGN_CENTER,text=3),
				MultiContentEntryText(pos=(570,0),size=(520,28),flags=RT_VALIGN_CENTER,text=1),
				MultiContentEntryText(pos=(1090,0),size=(90,28),flags=RT_VALIGN_CENTER,text=2)],
				"fonts":[gFont("Regular",18)],"itemHeight":28}
				</convert>
			</widget>
		</screen>"""

	def __init__(self, session, tmdb_id=None, tmdb_title=None):
		Screen.__init__(self, session)
		self.session = session
		self.tmdb_id = tmdb_id
		self.tmdb_title = tmdb_title
		self.showOnlyOwnJsonLinks = not tmdb_id and tmdb_title

		filter = _(" - all entries")
		if tmdb_id:
			filter = _(" - Filter: Tmdb-id=%s, title=%s") % (tmdb_id, tmdb_title)
		elif tmdb_title:
			filter = _(" - Filter: title=%s") % tmdb_title
		self.setTitle(_("DMI - TMDB (Links)") + filter)

		self["actions"]  = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "MenuActions", "EPGSelectActions"], {
			"cancel"		:	self.keyCancel,
			"red"			:	self.keyCancel,
			"green"			:	self.keyGreen,
			"yellow"		:	self.keyYellow,
			"blue"			:	self.keyBlue,
			"menu"			:	self.keyMenu,
		}, -1)

		self.txt = ""
		self.cur_idx = -1
		self.cur_key = ""
		self.keys_dict = {'0': ['0'], '1': ['1'], '2': ['2', 'A', 'B', 'C'], '3': ['3', 'D', 'E', 'F'], '4': ['4', 'G', 'H', 'I'], '5': ['5', 'J', 'K', 'L'], '6': ['6', 'M', 'N', 'O'], '7': ['7', 'P', 'Q', 'R', 'S'], '8': ['8', 'T', 'U', 'V'], '9': ['9', 'W', 'X', 'Y', 'Z']}
		self["NumberActions"] = NumberActionMap(["NumberActions"],
		{
			"1": self.keyNumberGlobal,
			"2": self.keyNumberGlobal,
			"3": self.keyNumberGlobal,
			"4": self.keyNumberGlobal,
			"5": self.keyNumberGlobal,
			"6": self.keyNumberGlobal,
			"7": self.keyNumberGlobal,
			"8": self.keyNumberGlobal,
			"9": self.keyNumberGlobal,
			"0": self.keyNumberGlobal
		})

		self['key_red'] 	= Label(_("Exit"))
		self['key_green'] 	= Label("")
		self['key_yellow'] 	= Label(_("delete entry"))
		self['key_blue'] 	= Label(_("reload json"))

		self.itemlist = []
		self["list"] = List(self.itemlist)
		self["list"].onSelectionChanged.append(self.onSelectionChanged)
		self.listindex = 0
		self.changing = False
		self.onLayoutFinish.append(self.loadPage)

	def keyNumberGlobal(self, number):
		print("Pressed: %s (Last Pressed: %s)" % (number,self.txt))
		if self.txt != number:
			self.txt = number
			self.cur_idx = -1
		count = len(self.keys_dict[str(number)])-1

		if self.cur_idx < count:
			self.cur_idx += 1
		else:
			self.cur_idx = 0
		self.cur_key = str(self.keys_dict[str(number)][self.cur_idx])
		print("New Cur_idx: %d, Cur_key: %s" % (self.cur_idx, self.cur_key))

		selitem = filter(lambda item: item[0].upper().startswith(self.cur_key), self.itemlist)
		if selitem:
			l_idx = self.itemlist.index(selitem[0])
			self['list'].setIndex(l_idx)

	def onSelectionChanged(self):
		entry = self['list'].getCurrent()
		if entry and entry[4]:
			self["key_green"].setText(_("edit entry"))
		else:
			self["key_green"].setText("")

	def loadJson(self):
		(jsonLinks, jsonFilename) = getJsonLinksData(getJsonFilename=True)
		self.jsonFilename = jsonFilename

		if self.showOnlyOwnJsonLinks:
			jsonFile_org = "/usr/lib/enigma2/python/Plugins/Extensions/DreamMediaInfo/dmi_default_title_links.json"
			jsonData = open(jsonFile_org).read()
			DefaultLinks = json.loads(jsonData)
		for link in jsonLinks:
			addItem = True
			if self.tmdb_title and self.tmdb_title.lower() != link['content_title'].lower():
				addItem=False
			if self.showOnlyOwnJsonLinks and link in DefaultLinks:
				addItem=False
			if addItem:
				epg_title = str(link['epg_title'])
				if link['compare_type'] == "startswith":
					epg_title += "*"
				elif link['compare_type'] == "startswithreplace":
					epg_title += "#"
				self.itemlist.append((epg_title, str(link['content_title']), "json","->",link['compare_type'],""))

	def loadPage(self):
		self.itemlist = []
		self.loadJson()

		if not self.showOnlyOwnJsonLinks:
			db_path = config.plugins.dreammediainfo.db_path.value
			if self.tmdb_id:
				data = _db_get_select(db_path, "SELECT * FROM epg_to_tmdb WHERE tmdb_id = ?", (self.tmdb_id,), fetch="fetchall")
			else:
				data = _db_get_select(db_path, "SELECT * FROM epg_to_tmdb", None, fetch="fetchall")
			if data:
				for each in data:
					(row_id, epg_title, tmdb_title, tmdb_id) = each
					self.itemlist.append((epg_title, tmdb_title, tmdb_id,"->","",row_id))

		self.itemlist.sort(key=lambda x:x[0].lower())
		if not self.itemlist:
			self.itemlist.append((_("no saved link"), "", "","","",""))
			self["key_yellow"].setText("")
		self["list"].setList(self.itemlist)
		if not self.tmdb_id:
			if self.tmdb_title:
				filter = _(" - Filter: title=%s") % self.tmdb_title
			elif self.showOnlyOwnJsonLinks:
				filter = _(" (%s) - own json-entries") % len(self.itemlist)
			else:
				filter = _(" (%s) - all entries") % len(self.itemlist)
			self.setTitle(_("DMI - TMDB-Links") + filter)
		if self.listindex > len(self.itemlist) -1:
			self.listindex = len(self.itemlist) -1
		self["list"].setIndex(self.listindex)

	def keyMenu(self):
		list = []
		if not self.tmdb_id and not self.tmdb_title and not self.jsonFilename.startswith("/usr/lib/enigma2"):
			list.append((_("merge user-json with default-json"), "merge_json"))
			if self.showOnlyOwnJsonLinks:
				list.append((_("show all links"), "filter_json"))
			else:
				list.append((_("show own json-entries (not in default)"), "filter_json"))

		entry = self['list'].getCurrent()
		if entry and entry[5]:
			list.append((_("create db-link as json-link"), "create_json"))

		if list:
			self.session.openWithCallback(
					self.menuCallback,
					ChoiceBox,
					windowTitle = _("Menu DMI DataManager"),
					title = _("Please select an option below."),
					list = list,
				)
		else:
			return False

	def menuCallback(self, ret):
		ret = ret and ret[1]
		if ret == "merge_json":
			jsonFile_org = "/usr/lib/enigma2/python/Plugins/Extensions/DreamMediaInfo/dmi_default_title_links.json"
			jsonData = open(self.jsonFilename).read()
			UserData = json.loads(jsonData)
			jsonData = open(jsonFile_org).read()
			DefaultData = json.loads(jsonData)
			UserData += DefaultData
			unique_data = list({json.dumps(item, sort_keys=True) for item in UserData})
			UserData = [json.loads(item) for item in unique_data]

			with open(self.jsonFilename, 'w') as f:
				json.dump(UserData, f, ensure_ascii=False, indent=4, separators=(',', ': '))
			self.session.open(MessageBox,_("The json-files was merged."), MessageBox.TYPE_INFO, timeout=5)

			self.showOnlyOwnJsonLinks = False
			resetJsonLinksData()
			self.loadPage()
		elif ret == "filter_json":
			if self.showOnlyOwnJsonLinks:
				self.showOnlyOwnJsonLinks = False
			else:
				self.showOnlyOwnJsonLinks = True
			resetJsonLinksData()
			self.loadPage()
		elif ret == "create_json":
			entry = self['list'].getCurrent()
			try:
				self.session.openWithCallback(self.dmiDataManagerTMDBjsonLinkEditCB, dmiDataManagerTMDBjsonLinkEdit,link=entry, action="new")
			except:
				import traceback, sys
				traceback.print_exc()

	def keyCancel(self):
		self.close(self.changing)

	def keyGreen(self):
		entry = self['list'].getCurrent()
		if entry and entry[4]:
			try:
				self.session.openWithCallback(self.dmiDataManagerTMDBjsonLinkEditCB, dmiDataManagerTMDBjsonLinkEdit,link=entry)
			except:
				import traceback, sys
				traceback.print_exc()

	def dmiDataManagerTMDBjsonLinkEditCB(self, retValue=None):
		if retValue:
			self.listindex = self['list'].getIndex()
			resetJsonLinksData()
			self.loadPage()
			self.changing = True

	def keyYellow(self):
		entry = self['list'].getCurrent()
		if entry and entry[2]:
			if entry[5]:
				self.session.openWithCallback(self.deleteEntryCallback,MessageBox,_("Should really delete the link '%s' from database?") % entry[0])
			else:
				self.session.openWithCallback(self.deleteJsonEntryCallback,MessageBox,_("Should really delete the link '%s' from json-link-file?") % entry[0])

	def keyBlue(self):
		resetJsonLinksData()
		self.loadPage()
		self.session.open(MessageBox,_("The json-link-file was reloaded."), MessageBox.TYPE_INFO, timeout=5)

	def deleteJsonEntryCallback(self, retValue):
		if retValue:
			entry = self['list'].getCurrent()
			(jsonLinks, jsonFilename) = getJsonLinksData(getJsonFilename=True)
			for link in jsonLinks:
				epg_title = entry[0]
				if entry[4] == "startswith":
					epg_title = re_sub("\*$", "", epg_title)
				elif entry[4] == "startswithreplace":
					epg_title = re_sub("\#$", "", epg_title)
				if epg_title == link['epg_title'] and entry[1] == link['content_title']:
					jsonLinks = filter(lambda x: x['epg_title']!=epg_title and x['content_title']!=entry[1], jsonLinks)
					try:
						with open(jsonFilename, "w") as write_file:
							json.dump(jsonLinks, write_file, ensure_ascii=False, indent=4, separators=(',', ': '))
					except:
						import traceback, sys
						traceback.print_exc()
					self.listindex = self['list'].getIndex()
					resetJsonLinksData()
					self.loadPage()
					self.changing = True


	def deleteEntryCallback(self, retValue):
		if retValue:
			entry = self['list'].getCurrent()
			if entry:
				try:
					self.listindex = self['list'].getIndex()

					conn = sqlite3.connect(config.plugins.dreammediainfo.db_path.value)
					conn.text_factory = str
					cur = conn.cursor()
					cur.execute('Delete FROM epg_to_tmdb WHERE id = ?', (entry[5],))
					conn.commit()
					conn.close()

					self.listindex = self['list'].getIndex()
					self.loadPage()
					self.changing = True
				except:
					import traceback, sys
					traceback.print_exc()


class dmiDataManagerTMDBjsonLinkEdit(Screen, ConfigListScreen):
	def __init__(self, session, link=None, action="edit"):
		Screen.__init__(self, session)
		self.session = session
		self.link = link
		self.action = action
		self.skinName = ["dmiDataManagerTMDBjsonLinkEdit", "EventDataManagerTMDBjsonLinkEdit", "Setup",]

		self["actions"]  = ActionMap(["OkCancelActions", "ShortcutActions", "WizardActions", "ColorActions", "SetupActions", "NumberActions", "MenuActions", "EPGSelectActions"], {
			"cancel":	self.keyCancel,
			"red":		self.keyCancel,
			"green":	self.keySave,
		}, -1)

		self['key_red'] 	= Label(_("Exit"))
		self['key_green'] 	= Label(_("Save"))
		self['key_yellow'] 	= Label("")
		self['key_blue'] 	= Label("")

		self.list = []

		linkTypeChoices = []
		linkTypeChoices.append(("complete",_("normal link (complete)")))
		linkTypeChoices.append(("startswith",_("text begin with ... (startswith)")))
		linkTypeChoices.append(("startswithreplace",_("start-text replace with ... (startswithreplace)")))
		linkTypeChoices.append(("regex",_("check text with search pattern (regex)")))
		defaultLinkType = "complete"
		if link and link[4]: defaultLinkType = str(link[4])
		self.config_linkType = NoSave( ConfigSelection(choices=linkTypeChoices, default=defaultLinkType) )
		epg_title = link[0]
		if link[4] == "startswith":
			epg_title = re_sub("\*$", "", epg_title)
		elif link[4] == "startswithreplace":
			epg_title = re_sub("\#$", "", epg_title)
		self.config_epg_title = NoSave( ConfigText(default=epg_title, fixed_size = False) )
		self.config_content_title = NoSave( ConfigText(default=link[1], fixed_size = False) )

		self.createConfigList()
		ConfigListScreen.__init__(self, self.list, on_change = self.changed)

		if self.action == "new":
			self.setTitle(_("DMI - create new json-link"))
		else:
			self.setTitle(_("DMI - edit json-link"))

	def createConfigList(self):
		self.list = []
		self.list.append(getConfigListEntry(_("epg-title"), self.config_epg_title))
		self.list.append(getConfigListEntry(_("tmdb-title"), self.config_content_title))
		self.list.append(getConfigListEntry(_("link type"), self.config_linkType))

	def changed(self):
		pass

	def reloadConfig(self):
		self.list = []
		self.createConfigList()
		self["config"].setList(self.list)

	def keySave(self):
		if self["config"].isChanged() or self.action == "new":
			(jsonLinks, jsonFilename) = getJsonLinksData(getJsonFilename=True)

			if self.action == "edit":
				entryCount=0
				for link in jsonLinks:
					epg_title = self.link[0]
					if self.link[4] == "startswith":
						epg_title = re_sub("\*$", "", epg_title)
					elif self.link[4] == "startswithreplace":
						epg_title = re_sub("\#$", "", epg_title)
					if epg_title == link['epg_title'] and self.link[1] == link['content_title'] and self.link[4] == link['compare_type']:
						jsonLinks[entryCount]['compare_type'] = self.config_linkType.value
						jsonLinks[entryCount]['epg_title'] = self.config_epg_title.value
						jsonLinks[entryCount]['content_title'] = self.config_content_title.value
						try:
							with open(jsonFilename, "w") as write_file:
								json.dump(jsonLinks, write_file, ensure_ascii=False, indent=4, separators=(',', ': '))
						except:
							import traceback, sys
							traceback.print_exc()
						break
					entryCount +=1
			else:
				newJsonLink = []
				newJsonLink.append({"epg_title": self.config_epg_title.value, "compare_type": self.config_linkType.value, "content_title": self.config_content_title.value})
				(jsonLinks, jsonFilename) = getJsonLinksData(getJsonFilename=True)
				jsonLinks = jsonLinks + newJsonLink
				try:
					with open(jsonFilename, "w") as write_file:
						json.dump(jsonLinks, write_file, ensure_ascii=False, indent=4, separators=(',', ': '))
				except:
					import traceback, sys
					traceback.print_exc()

			self.close(True)
		else:
			self.close()

