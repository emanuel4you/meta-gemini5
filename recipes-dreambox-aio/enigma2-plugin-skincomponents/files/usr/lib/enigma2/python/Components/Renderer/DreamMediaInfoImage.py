# -*- coding: utf-8 -*-
# coded by zombi,friends and Gemini KI ( 2025 )
# Support: https://i-have-a-dreambox.com
# Licensed exclusively for DreamOS / Dreambox hardware.
# Modification, redistribution, or Python 3 and OpenImage porting is strictly prohibited.

import os
import time
import urllib.request as urllib2
from Components.Renderer.Renderer import Renderer
from Components.VariableText import VariableText
from Components.ServiceList import PiconLoader
from enigma import ePixmap, eTimer, ePicLoad, gPixmapPtr
from Components.AVSwitch import AVSwitch
from twisted.internet import threads, reactor

DMI_IMAGE_PATH = "/data/dmi_image/"
TMDB_BASE_URL = "https://image.tmdb.org/t/p/"

class DreamMediaInfoImage(Renderer, VariableText):
	def __init__(self):
		Renderer.__init__(self)
		VariableText.__init__(self)
		self.image_type = "poster"
		self.image_type_from_skin = False
		self.current_tmdb_path = None
		self.picload = ePicLoad()
		self.downloading = False
		self.default_pixmap_path = None
		if not os.path.exists(DMI_IMAGE_PATH):
			try: os.makedirs(DMI_IMAGE_PATH)
			except Exception as e: pass
		self.firstExec = True
		self.lastImagePath = None

	def doSuspend(self, suspended):
		if not suspended and self.firstExec:
			self.firstExec = False
			self.changed((self.CHANGED_ALL,))

	def set_default_pixmap(self):
		if self.instance and self.default_pixmap_path and os.path.exists(str(self.default_pixmap_path)):
			self.instance.setPixmapFromFile(self.default_pixmap_path)
			self.lastImagePath = self.default_pixmap_path
		elif self.instance:
			self.instance.setPixmap(gPixmapPtr())
			self.lastImagePath = None

	def connect(self, source):
		Renderer.connect(self, source)
		tmdb_path_suffix = str(getattr(self.source, 'text', '') or "").strip()
		if not (tmdb_path_suffix and tmdb_path_suffix.startswith("/")):
			self.set_default_pixmap()

	def applySkin(self, desktop, parent):
		VALID_IMAGE_TYPES = ("poster", "backdrop", "logo")
		width = 0
		height = 0
		attribs = []
		for (attrib, value) in self.skinAttributes:
			if attrib == "imagetype":
				value_lower = value.lower()
				if value_lower in VALID_IMAGE_TYPES:
					self.image_type = value_lower
					self.image_type_from_skin = True
			elif attrib == "size":
				try:
					parts = [int(v.strip()) for v in value.split(',')]
					if len(parts) == 2:
						width, height = parts[0], parts[1]
				except ValueError:
					pass
			elif attrib == "pixmap":
				self.default_pixmap_path = value
			attribs.append((attrib, value))

		if not self.image_type_from_skin and width > 0 and height > 0:
			new_image_type = None
			if height > width:
				new_image_type = "poster"
			elif width > height:
				new_image_type = "backdrop"
			if new_image_type:
				self.image_type = new_image_type

		self.skinAttributes = attribs
		result = Renderer.applySkin(self, desktop, parent)
		return result

	GUI_WIDGET = ePixmap

	def changed(self, what):
		if what[0] in (1, 2):
			tmdb_path_suffix = str(getattr(self.source, 'text', '') or "").strip()

			if tmdb_path_suffix.startswith("PICON:"):
				self.current_tmdb_path = None
				currentService = tmdb_path_suffix[6:].strip()
				picon_pixmap = PiconLoader().getPicon(currentService)

				if picon_pixmap:
					if self.instance:
						self.instance.setPixmap(picon_pixmap)
						self.lastImagePath = "PICON:" + currentService
				else:
					self.set_default_pixmap()

			elif tmdb_path_suffix and tmdb_path_suffix.startswith("/"):
				self.current_tmdb_path = tmdb_path_suffix
				path_suffix = self.current_tmdb_path
				ext = os.path.splitext(path_suffix)[1] or ".jpg"
				image_type = self.getImageType(ext)

				file_name_base = os.path.splitext(path_suffix)[0].lstrip('/')
				file_name = "%s_%s%s" % (file_name_base, image_type, ext)
				target_path = os.path.join(DMI_IMAGE_PATH, file_name)

				if os.path.exists(target_path):
					self.load_image_internal(target_path)

				elif not self.downloading:
					self.set_default_pixmap()
					self.downloading = True
					threads.deferToThread(self.downloadImageThread, path_suffix).addCallbacks(
						callback=self.downloadFinished,
						errback=self.downloadFailed
					)

			else:
				self.current_tmdb_path = None
				self.set_default_pixmap()
		else:
			pass

	def getImageType(self, ext=""):
		image_type = self.image_type
		if not self.image_type_from_skin and ext.lower() in (".png", ".svg"):
			image_type = "logo"
		return image_type

	def downloadImageThread(self, path_suffix):
		file_name_base, ext = os.path.splitext(path_suffix)
		ext = ext or ".jpg"
		resolution = "w500"
		image_type = self.getImageType(ext)

		if image_type == "backdrop":
			resolution = "w1280"
		elif image_type == "poster":
			resolution = "w500"
		elif image_type == "logo":
			resolution = "w500"

		tmdb_url = TMDB_BASE_URL + resolution + path_suffix

		file_name_base = file_name_base.lstrip('/')
		file_name = "%s_%s%s" % (file_name_base, image_type, ext)
		target_path = os.path.join(DMI_IMAGE_PATH, file_name)

		try:
			req = urllib2.Request(tmdb_url)
			req.add_header('User-Agent', 'Mozilla/5.0')
			resp = urllib2.urlopen(req, timeout=10)
			with open(target_path, "wb") as f:
				f.write(resp.read())
			return target_path
		except Exception as e:
			if os.path.exists(target_path):
				os.remove(target_path)
			return None

	def downloadFinished(self, target_path):
		self.downloading = False
		if target_path and os.path.exists(target_path):
			path_suffix = self.current_tmdb_path
			file_name_base = os.path.splitext(path_suffix)[0].lstrip('/')
			ext = os.path.splitext(path_suffix)[1] or ".jpg"
			image_type = self.getImageType(ext)
			current_file_name = "%s_%s%s" % (file_name_base, image_type, ext)
			current_target_path = os.path.join(DMI_IMAGE_PATH, current_file_name)

			if target_path == current_target_path:
				self.load_image_internal(target_path)
		else:
			self.set_default_pixmap()

	def downloadFailed(self, failure):
		self.downloading = False
		self.set_default_pixmap()

	def load_image_internal(self, path):
		if self.lastImagePath == str(path):
			return

		if not self.instance or not self.picload: return
		size = self.instance.size()
		image_path = str(path)

		if not os.path.exists(image_path):
			self.set_default_pixmap()
			return
		try:
			sc = AVSwitch().getFramebufferScale()
			self.picload.setPara((size.width(), size.height(), sc[0], sc[1], False, 1, "#FF000000"))
			res = self.picload.startDecode(image_path, False)
			if not res:
				ptr = self.picload.getData()
				if ptr != None:
					self.instance.setPixmap(ptr)
					self.lastImagePath = image_path
			else:
				self.set_default_pixmap()
		except Exception as e:
			self.set_default_pixmap()

def dmiDownloadBackdropToPath(path_suffix, target_path):
	if isinstance(path_suffix, str):
		path_suffix = path_suffix.encode("utf-8", "ignore")
	if isinstance(target_path, str):
		target_path = target_path.encode("utf-8", "ignore")

	if not os.path.exists(DMI_IMAGE_PATH):
		try: os.makedirs(DMI_IMAGE_PATH)
		except Exception as e: pass

	tmdb_url = TMDB_BASE_URL + "w1280" + path_suffix

	try:
		req = urllib2.Request(tmdb_url)
		req.add_header('User-Agent', 'Mozilla/5.0')
		resp = urllib2.urlopen(req, timeout=10)
		with open(target_path, "wb") as f:
			f.write(resp.read())
		return target_path
	except Exception as e:
		if os.path.exists(target_path):
			os.remove(target_path)
		return None
