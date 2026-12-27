# -*- coding: utf-8 -*-

from __future__ import absolute_import, print_function
import os
import struct
from bisect import insort
from math import ceil as math_ceil, cos, radians, sin
from time import time
from Components.Renderer.Renderer import Renderer
from PIL import Image, ImageDraw
from enigma import eLabel, ePixmap, eWidget, loadPNG, ePicLoad
from skin import applySingleAttribute, parseColor
from io import BytesIO
from Components.AVSwitch import AVSwitch


class ExtCircleProgress(Renderer):
	GUI_WIDGET = eWidget

	def __init__(self):
		Renderer.__init__(self)
		self.__start = 0
		self.__end = 100
		self.__value = 0
		self.width = 100
		self.height = 100
		self.thickness = 25
		self.backgroundColor = parseColor('#666666').argb()
		self.valueColor = parseColor('#0385b5').argb()
		self.pointerColor = None
		self.pointerRadius = None
		self.image = None
		self.text = None
		self.itemName = ""
		self.circleType = "showValue"
		self.textType = "showValue"
		self.circleStartPosition = "bottom"
		self.circleFillDirection = "right"
		self.applySkinRunning = False
		self._last_value = None
		self._last_text = None
		self.picload = ePicLoad()
		self.picload_conn = self.picload.PictureData.connect(self.getPicData)
		self.scale = AVSwitch().getFramebufferScale()

	def GUIcreate(self, parent):
		self.instance = eWidget(parent)
		self.image = ePixmap(self.instance)
		self.text = eLabel(self.instance)
		self.createCircle()

	def GUIdelete(self):
		self.image = None
		self.text = None
		self.instance = None

	def applyAllAttributes(self, guiObject, desktop, attributes, scale):
		for attrib, value in attributes:
			try:
				applySingleAttribute(guiObject, desktop, attrib, value, scale)
			except Exception:
				pass
		return True

	def applySkin(self, desktop, parent):
		attribs = []
		textattribs = []
		imageattribs = []
		if self.skinAttributes:
			for attrib, value in self.skinAttributes:
				if attrib == 'size':
					attribs.append((attrib, value))
					imageattribs.append((attrib, value))
					textattribs.append((attrib, value))
					self.width = int(value.split(',')[0])
					self.height = int(value.split(',')[1])
				elif attrib == 'foregroundColor':
					textattribs.append((attrib, value))
				elif attrib == 'backgroundColor':
					attribs.append((attrib, value))
					textattribs.append((attrib, value))
				elif attrib == 'shadowBlur':
					textattribs.append((attrib, value))
				elif attrib == 'shadowColor':
					textattribs.append((attrib, value))
				elif attrib == 'circlebackgroundColor':
					self.backgroundColor = parseColor(value).argb()
				elif attrib == 'circlevalueColor':
					self.valueColor = parseColor(value).argb()
				elif attrib == 'circlepointerColor':
					self.pointerColor = parseColor(value).argb()
				elif attrib == 'pointerRadius':
					self.pointerRadius = int(value)
				elif attrib == 'borderthickness':
					self.thickness = int(value)
				elif attrib == 'font':
					textattribs.append((attrib, value))
				elif attrib == 'itemname':
					self.itemName = str(value)
				elif attrib == 'circleType':
					self.circleType = str(value)
				elif attrib == 'circleFillDirection':
					self.circleFillDirection = str(value)
				elif attrib == 'circleStartPosition':
					self.circleStartPosition = str(value)
				elif attrib == 'textType':
					self.textType = str(value)
				elif attrib == 'valign':
					textattribs.append((attrib, value))
				elif attrib == 'halign':
					textattribs.append((attrib, value))
				else:
					attribs.append((attrib, value))
			self.skinAttributes = attribs
		imageattribs.append(('position', '0,0'))
		textattribs.append(('position', '0,0'))
		textattribs.append(('transparent', '1'))
		self.applyAllAttributes(self.text, desktop, textattribs, parent.scale)
		self.applyAllAttributes(self.image, desktop, imageattribs, parent.scale)
		self.applyAllAttributes(self.instance, desktop, attribs, parent.scale)
		self.applySkinRunning = True
		self.picload.setPara((self.width, self.height, self.scale[0], self.scale[1], False, 1, "#FF000000"))
		return True

	def changed(self, what):
		if what[0] == self.CHANGED_CLEAR:
			self.value = 0
			self.range = (0, 1)
		else:
			if hasattr(self.source, "range"):
				range_value = self.source.range or 100
			else:
				range_value = 100
			if hasattr(self.source, "value"):
				value = self.source.value
			else:
				value = 0
			if value is None:
				value = 0
			self.value = value
			self.range = (0, range_value)

	def setRange(self, range_value):
		self.__start, self.__end = range_value
		self.createCircle()

	def getRange(self):
		return self.__start, self.__end

	def getPosition(self, seek):
		if seek is None:
			return None
		pos = seek.getPlayPosition()
		if pos[0]:
			return 0
		return pos[1]

	def getLength(self, seek):
		if seek is None:
			return None
		length = seek.getLength()
		if length[0]:
			return 0
		return length[1]

	def createCircle(self):
		try:
			if self.image is None:
				return
			if not self.applySkinRunning:
				return
			has_data = True
			circleText = ""
			if self.circleType in ("showLast", "showLastRest"):
				if hasattr(self.source, "source") and self.source.source:
					source = self.source.source
				else:
					source = self.source
				if source.service is None:
					return
				cuts = CutList(source.service.getPath() + ".cuts")
				last = cuts.getCutListLast()
				info = source.info
				durationtime = info.getLength(source.service)
				if durationtime < 0 and hasattr(source, "event") and hasattr(source.event, "getDuration"):
					durationtime = source.event.getDuration()
				if durationtime <= 0:
					has_data = False
					self.value = 0
				else:
					if last > 0:
						self.value = int(math_ceil(float(last) / float(durationtime) * 100.0))
					else:
						self.value = 0
				if has_data:
					if self.textType == "showValue":
						if self.circleType == "showLastRest":
							circleText = "+%d" % ((durationtime - last) // 60)
						else:
							circleText = "%d" % (last // 60)
					else:
						#showPercent
						if self.circleType == "showLastRest":
							circleText = "%d%%" % (100 - self.value)
						else:
							circleText = "%d%%" % self.value
					self.text.setText(circleText)
			elif hasattr(self.source, "source") and hasattr(self.source.source, "event") and hasattr(self.source.source.event, "getBeginTime"):
				#show circleText with event time
				event = self.source.source.event
				if not event or event.getDuration() <= 0:
					has_data = False
				else:
					navcore = getattr(self.source.source, "navcore", None)
					currentService = None
					if navcore is not None:
						currentService = navcore.getCurrentService()
					if currentService is not None and hasattr(currentService, "seek") and currentService.seek():
						sSeek = currentService.seek()
						position = self.getPosition(sSeek)
						length = self.getLength(sSeek)
						if position is not None and length:
							remain = (length - position) // 90000
							if self.textType == "showValue":
								self.value = int(math_ceil(float(position) / float(length) * float(self.__end)))
								circleText = "+%d" % (remain // 60)
					if not circleText:
						circleText = self.getRemaningTime(event)
					self.text.setText(circleText)
			else:
				if self.__end <= 0 or self.value <= 0:
					has_data = False
				else:
					#show circleText with normal value
					circleValue = self.value
					if self.circleType == "showRest":
						circleValue = self.__end - self.value
					if self.textType == "showPercent":
						circleText = "%d%%" % int(circleValue / float(self.__end) * 100)
					else:
						circleText = "%s" % circleValue
					self.text.setText(circleText)
			if not has_data:
				self.image.hide()
				self.text.hide()
				return
			self.image.show()
			self.text.show()
			if self.value == self._last_value and circleText == self._last_text:
				return
			self._last_value = self.value
			self._last_text = circleText
			if self.itemName:
				filename = "/tmp/circleprogress_%s.png" % self.itemName
			else:
				filename = "/tmp/circleprogress.png"
			im = Image.new('RGBA', (self.width * 2, self.height * 2), (0, 0, 0, 0))
			dr = ImageDraw.Draw(im)
			circleStartPosition = self.getCircleStartPosition()
			dr.ellipse((1, 1, self.width * 2 - 2, self.height * 2 - 2), fill=self.getRGBAfromARGBint(self.backgroundColor))
			extent = 0
			if self.__end > 0:
				extent = int((float(360) / float(self.__end)) * float(self.value))
			pointer_angle = None
			if extent > 0:
				if self.circleType in ("showValue", "showLast"):
					#show current value circle
					if self.circleFillDirection == "right":
						start_a = circleStartPosition
						end_a = circleStartPosition + extent
						pointer_angle = end_a
					else:
						start_a = (circleStartPosition - extent)
						end_a = circleStartPosition
						pointer_angle = start_a
				else:
					#show rest value circle
					if self.circleFillDirection == "right":
						start_a = (circleStartPosition + extent)
						end_a = circleStartPosition
						pointer_angle = start_a
					else:
						start_a = circleStartPosition
						end_a = (circleStartPosition + (360 - extent))
						pointer_angle = end_a
				dr.pieslice((1, 1, self.width * 2 - 2, self.height * 2 - 2), int(start_a), int(end_a), fill=self.getRGBAfromARGBint(self.valueColor))
				cx = self.width - 0.5
				cy = self.height - 0.5
				rm = (self.width - 1.5 - self.thickness)
				rc = self.thickness
				sx = (cx + rm * cos(radians(start_a)))
				sy = (cy + rm * sin(radians(start_a)))
				dr.ellipse((int(round(sx - rc)), int(round(sy - rc)), int(round(sx + rc)), int(round(sy + rc))), fill=self.getRGBAfromARGBint(self.valueColor))
				ex = (cx + rm * cos(radians(end_a)))
				ey = (cy + rm * sin(radians(end_a)))
				dr.ellipse((int(round(ex - rc)), int(round(ey - rc)), int(round(ex + rc)), int(round(ey + rc))), fill=self.getRGBAfromARGBint(self.valueColor))
			dr.ellipse((self.thickness * 2, self.thickness * 2, self.width * 2 - 2 - self.thickness * 2, self.height * 2 - 2 - self.thickness * 2), fill=(0, 0, 0, 0))
			if pointer_angle is not None and self.pointerColor is not None:
				cx = self.width - 0.5
				cy = self.height - 0.5
				rm = (self.width - 1.5 - self.thickness)
				if getattr(self, "pointerRadius", None) is not None and self.pointerRadius > 0:
					rp = self.pointerRadius * 2
				else:
					rp = self.thickness
				px = (cx + rm * cos(radians(pointer_angle)))
				py = (cy + rm * sin(radians(pointer_angle)))
				dr.ellipse((int(round(px - rp)), int(round(py - rp)), int(round(px + rp)), int(round(py + rp))), fill=self.getRGBAfromARGBint(self.pointerColor))
			im.thumbnail((self.width, self.height), Image.ANTIALIAS)
			if hasattr(self.picload, "startDecodeBuffer"):
				#use picload.startDecodeBuffer without save as png file
				buf = BytesIO()
				im.save(buf, 'PNG')
				data = buf.getvalue()
				self.picload.startDecodeBuffer(bytearray(data), len(data), False)
			else:
				#use loadPNG after save as png file")
				im.save(filename)
				ptr = loadPNG(filename)
				self.image.setPixmap(ptr)
		except Exception:
			import traceback
			traceback.print_exc()

	def getPicData(self, picInfo=None):
		ptr = self.picload.getData()
		if ptr != None:
			self.image.setPixmap(ptr)

	def getRGBAfromARGBint(self, RGBint):
		blue = RGBint & 255
		green = (RGBint >> 8) & 255
		red = (RGBint >> 16) & 255
		alpha = abs(((RGBint >> 24) & 255) - 255)
		return (red, green, blue, alpha)

	def getRemaningTime(self, event):
		now = int(time())
		start_time = event.getBeginTime()
		duration = event.getDuration()
		if duration <= 0:
			return ""
		end_time = start_time + duration
		if start_time <= now <= end_time:
			if self.textType == "showValue":
				return "+%d" % ((end_time - now) // 60)
			if self.circleType == "showValue":
				return "%d%%" % (((now - start_time) / float(duration)) * 100)
			return "%d%%" % (((end_time - now) / float(duration)) * 100)
		if self.textType == "showValue":
			return "+%d" % (duration // 60)
		if self.circleType == "showValue":
			return "0%"
		return "100%"

	def getCircleStartPosition(self):
		if self.circleStartPosition == "bottom":
			return 90
		if self.circleStartPosition == "right":
			return 0
		if self.circleStartPosition == "left":
			return 180
		if self.circleStartPosition == "top":
			return 270
		return 90

	def setValue(self, value):
		self.__value = value

	def getValue(self):
		return self.__value

	value = property(getValue, setValue)
	range = property(getRange, setRange)

#reduced CutListClass from Enhanced Movie Center (EMC)

class CutList(object):
	CUT_TYPE_LAST = 3
	INSORT_SCOPE = 45000

	def __init__(self, path=None):
		self.cut_file = path
		self.cut_mtime = 0
		self.cut_list = []
		self.__readCutFile(self.cut_file)

	def __insort(self, pts, what):
		if self.cut_list:
			for clpts, clwhat in self.cut_list[:]:
				if clwhat == what:
					if (clpts - self.INSORT_SCOPE < pts < clpts + self.INSORT_SCOPE):
						self.cut_list.remove((clpts, clwhat))
			insort(self.cut_list, (pts, what))
		else:
			insort(self.cut_list, (pts, what))

	def __ptsToSeconds(self, pts):
		return pts / 90 / 1000

	def getCutListLast(self):
		return self.__ptsToSeconds(self.__getCutListLast())

	def __getCutListLast(self):
		if self.cut_list:
			for pts, what in self.cut_list:
				if what == self.CUT_TYPE_LAST:
					return pts
		return 0

	def __readCutFile(self, path, update=False):
		data = ""
		if path and os.path.exists(path):
			mtime = os.path.getmtime(path)
			if self.cut_mtime != mtime:
				self.cut_mtime = mtime
				if not update:
					self.cut_list = []
				f = None
				try:
					f = open(path, 'rb')
					data = f.read()
				except Exception:
					pass
				finally:
					if f is not None:
						f.close()
				if data:
					pos = 0
					while pos + 12 <= len(data):
						pts, what = struct.unpack('>QI', data[pos:pos + 12])
						self.__insort(int(pts), what)
						pos += 12
		else:
			self.cut_list = []
