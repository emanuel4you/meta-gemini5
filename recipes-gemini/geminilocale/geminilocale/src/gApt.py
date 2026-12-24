from .gLocale import ArchBox, OEversion, isAIOImage, Log
from .gVersion import gVersion
from Tools.Directories import createDir, pathExists
from Tools.HardwareInfo import HardwareInfo
from Components.config import config


def _createFeedConf(version, url, typ):
	if not typ:
		return
	fname = f"/etc/opkg/{version}-{typ}-feed.conf"
	if not pathExists(fname):
		try:
			with open(fname, "w", encoding="utf-8") as wfile:
				wfile.write(f"src/gz {version}-{typ} {url}{typ}\n")
			Log.i(f"'{fname}' created")
		except Exception as e:
			Log.e(e)


def CheckGeminiFeed():
	if pathExists("/etc/issue.net"):
		try:
			with open("/etc/issue.net", "r", encoding="utf-8") as f:
				issue = f.read()
			if issue and "Gemini" not in issue:
				text = (
					"*****************************\n"
					"*                           *\n"
					"*   The Gemini Project 5.0  *\n"
					"*                           *\n"
					"*****************************\n"
				)
				with open("/etc/issue.net", "w", encoding="utf-8") as f:
					f.write(text)
		except Exception as e:
			Log.e(e)

	if not pathExists("/root/.profile"):
		try:
			text = 'TERM=xterm\nalias ls="ls --color"\n'
			with open("/root/.profile", "w", encoding="utf-8") as f:
				f.write(text)
		except Exception as e:
			Log.e(e)

	if hasattr(config.misc, "recording_allowed"):
		if not config.misc.recording_allowed.getValue():
			config.misc.recording_allowed.setValue(True)
			config.misc.recording_allowed.save()

	if not pathExists("/data"):
		createDir("/data")
	if not pathExists("/tmp/.cache/gemini"):
		createDir("/tmp/.cache/gemini", True)

	feedurl = f"http://blue-panel.com{OEversion}/"
	extraPlugins = "extraPluginsAarch64"
	if ArchBox == "armhf":
		extraPlugins = "extraPluginsArmhf"
	elif ArchBox == "mipsel":
		extraPlugins = "extraPluginsMipsel"

	if feedurl:
		v = gVersion.split(" ")[0]
		_createFeedConf(v, feedurl, ArchBox)
		_createFeedConf(v, feedurl, "all")
		_createFeedConf(v, feedurl, "allcodes")
		_createFeedConf(v, feedurl, extraPlugins)
		if isAIOImage:
			_createFeedConf(v, feedurl, "aio")
		else:
			_createFeedConf(v, feedurl, HardwareInfo().get_device_name())


CheckGeminiFeed()
