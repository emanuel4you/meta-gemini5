# -*- coding: utf-8 -*-

from __future__ import absolute_import
from enigma import eTimer, eEPGCache, eServiceReference, iPlayableService
from Components.Converter.Converter import Converter
from Components.Renderer.Renderer import Renderer
import NavigationInstance
import sys
import time
import weakref

try:
	from Components.config import config
except Exception:
	config = None

STARTTIME = time.time()


class ExtEPGShowHide(Converter, object):
	POLLTIME = 5000
	POLLTIME_SCREEN = 250
	POLLTIME_WARMUP = 1000
	WARMUP = 120
	EVENTNAMES = ("Event", "ServiceEvent", "Event_Now", "EventNow", "Now")
	NEXTNAMES = ("Event_Next", "EventNext", "Next")

	def __init__(self, argstr):
		Converter.__init__(self, argstr)
		args = [str(x).strip() for x in str(argstr).split(',')]
		self.invert = "Invert" in args
		self.blink = "Blink" in args
		self.next = "Next" in args
		self.modeDesc = "Desc" in args
		self.modeTime = "Time" in args
		self.blinktime = 500
		self.blinking = False
		self.lastvis = None
		self.blinktimer = None
		self.blinktimer_conn = None
		self.navhooked = False
		self.hooked = []
		self.screenref = self.findScreen()
		self.curpoll = self.POLLTIME
		self.timer = eTimer()
		self.timer_conn = self.timer.timeout.connect(self.pollFunc)
		self.timer.start(self.curpoll)
		self.hookNavigation()
		self.hookEventSources()

	def __getattr__(self, name):
		if name.startswith("__") or name == "source":
			raise AttributeError(name)
		src = self.__dict__.get("source", None)
		if src is None:
			raise AttributeError(name)
		return getattr(src, name)

	def hookNavigation(self):
		try:
			if NavigationInstance.instance is not None and not self.navhooked:
				NavigationInstance.instance.event.append(self.navEvent)
				self.navhooked = True
		except Exception:
			self.navhooked = False

	def unhookNavigation(self):
		try:
			if self.navhooked and NavigationInstance.instance is not None:
				NavigationInstance.instance.event.remove(self.navEvent)
		except Exception:
			pass
		self.navhooked = False

	def hookEventSources(self):
		cands = []
		try:
			cands.append(self.getRootSource("event"))
		except Exception:
			pass
		try:
			cands.append(self.getScreenEventSource())
		except Exception:
			pass
		for s in cands:
			try:
				if s is None or s is self.source or s in self.hooked:
					continue
				if self in s.downstream_elements:
					continue
				s.downstream_elements.append(self)
				self.hooked.append(s)
			except Exception:
				pass

	def unhookEventSources(self):
		for s in self.hooked:
			try:
				s.downstream_elements.remove(self)
			except Exception:
				pass
		self.hooked = []

	def navEvent(self, ev):
		events = [iPlayableService.evStart, iPlayableService.evUpdatedEventInfo]
		newprog = getattr(iPlayableService, "evNewProgramInfo", None)
		if newprog is not None:
			events.append(newprog)
		if ev in events:
			try:
				self.update(False)
			except Exception:
				pass

	def inWarmup(self):
		return (time.time() - STARTTIME) < self.WARMUP

	def findScreen(self):
		try:
			f = sys._getframe(1)
		except Exception:
			return None
		for i in range(25):
			if f is None:
				break
			scr = f.f_locals.get("screen", None)
			if scr is not None and isinstance(scr, dict):
				try:
					return weakref.ref(scr)
				except Exception:
					return lambda: scr
			f = f.f_back
		return None

	def getScreenEventSource(self):
		if self.screenref is None:
			return None
		scr = self.screenref()
		if scr is None:
			return None
		if self.next:
			names = self.NEXTNAMES
		else:
			names = self.EVENTNAMES
		for n in names:
			try:
				src = scr[n]
			except Exception:
				continue
			if self.isEventSource(src):
				return src
		if not self.next:
			try:
				for n in scr.keys():
					if str(n).lower().find("next") >= 0:
						continue
					src = scr[n]
					if self.isEventSource(src):
						return src
			except Exception:
				pass
		return None

	def adjustPoll(self):
		if self.lastvis is None and self.inWarmup():
			wanted = self.POLLTIME_WARMUP
		elif self.getScreenEventSource() is not None:
			wanted = self.POLLTIME_SCREEN
		else:
			wanted = self.POLLTIME
		if wanted != self.curpoll:
			self.curpoll = wanted
			self.timer.start(self.curpoll)

	def pollFunc(self):
		self.hookNavigation()
		self.hookEventSources()
		self.adjustPoll()
		self.update(False)

	def blinkFunc(self):
		if self.blinking == True:
			for x in self.downstream_elements:
				if not x.canPulsate():
					x.visible = not x.visible

	def startBlinking(self):
		self.blinking = True
		if self.blinktimer:
			self.blinktimer.start(self.blinktime)
		for x in self.downstream_elements:
			if x.canPulsate():
				x.changed((Renderer.CHANGED_PULSATE, True))
				x.show()

	def stopBlinking(self):
		self.blinking = False
		if self.blinktimer:
			self.blinktimer.stop()
		for x in self.downstream_elements:
			if x.canPulsate():
				x.changed((Renderer.CHANGED_PULSATE, False))
			x.hide()

	def isEventSource(self, src):
		if src is None:
			return False
		try:
			if src.__class__.__name__.find("Event") < 0:
				return False
			return hasattr(src, "event")
		except Exception:
			return False

	def getRootSource(self, attr):
		s = self.source
		for i in range(10):
			if s is None:
				return None
			try:
				if attr == "event":
					if self.isEventSource(s):
						return s
				elif hasattr(s, attr):
					return s
				s = getattr(s, "source", None)
			except Exception:
				return None
		return None

	def isValidRef(self, ref):
		try:
			if not isinstance(ref, eServiceReference):
				return False
			return len(str(ref.toString()).strip()) > 0
		except Exception:
			return False

	def getLastServiceRef(self):
		try:
			if config is not None:
				val = str(config.tv.lastservice.value).strip()
				if len(val) > 0:
					ref = eServiceReference(val)
					if self.isValidRef(ref):
						return ref
		except Exception:
			pass
		return None

	def getServiceRef(self):
		try:
			root = self.getRootSource("service")
			ref = getattr(root, "service", None)
			if self.isValidRef(ref):
				return ref
		except Exception:
			pass
		try:
			if NavigationInstance.instance:
				ref = NavigationInstance.instance.getCurrentlyPlayingServiceReference()
				if self.isValidRef(ref):
					return ref
		except Exception:
			pass
		return self.getLastServiceRef()

	def lookupEvent(self, ref):
		try:
			epg = eEPGCache.getInstance()
			if self.next:
				return epg.lookupEventTime(ref, -1, 1)
			return epg.lookupEventTime(ref, -1)
		except Exception:
			return None

	def getEvent(self):
		root = self.getRootSource("event")
		if root is not None:
			try:
				ev = root.event
			except Exception:
				ev = None
			if ev is not None:
				return ev
		scrsrc = self.getScreenEventSource()
		if scrsrc is not None:
			try:
				ev = scrsrc.event
			except Exception:
				ev = None
			if ev is not None:
				return ev
		ref = self.getServiceRef()
		if ref is None:
			return None
		return self.lookupEvent(ref)

	def hasEPG(self):
		event = self.getEvent()
		if event is None:
			if self.lastvis is None and self.inWarmup():
				return None
			return False
		try:
			if self.modeDesc:
				short = event.getShortDescription() or ""
				ext = event.getExtendedDescription() or ""
				return len(short.strip()) > 0 or len(ext.strip()) > 0
			if self.modeTime:
				return event.getBeginTime() > 0 and event.getDuration() > 0
			name = event.getEventName() or ""
			return len(name.strip()) > 0
		except Exception:
			return False

	def calcVisibility(self):
		vis = self.hasEPG()
		if vis is None:
			return None
		vis ^= self.invert
		return vis

	def update(self, force):
		vis = self.calcVisibility()
		if vis is None:
			if self.lastvis is None and not self.blink:
				for x in self.downstream_elements:
					x.visible = False
			return
		if not force and vis == self.lastvis:
			return
		self.lastvis = vis
		if self.blink:
			if vis:
				self.startBlinking()
			else:
				self.stopBlinking()
		else:
			for x in self.downstream_elements:
				x.visible = vis
		self.adjustPoll()

	def changed(self, what=None, *args, **kwargs):
		self.update(True)
		if what is None:
			what = (Renderer.CHANGED_DEFAULT,)
		for x in self.downstream_elements:
			try:
				x.changed(what)
			except Exception:
				pass

	def connectDownstream(self, downstream):
		Converter.connectDownstream(self, downstream)
		if self.blink and self.blinktimer is None and not downstream.canPulsate():
			self.blinktimer = eTimer()
			self.blinktimer_conn = self.blinktimer.timeout.connect(self.blinkFunc)
		self.hookEventSources()
		self.adjustPoll()
		self.update(True)

	def destroy(self):
		self.unhookEventSources()
		self.unhookNavigation()
		if self.timer:
			self.timer.stop()
		if self.blinktimer:
			self.blinktimer.stop()
		self.timer_conn = None
		self.blinktimer_conn = None
		self.screenref = None
		Converter.destroy(self)
