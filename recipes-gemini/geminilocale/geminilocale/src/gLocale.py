from Components.Language import language
from Tools.Directories import resolveFilename, SCOPE_PLUGINS
from os import environ as os_environ
import gettext
import platform

try:
	from Tools.Log import Log
except ImportError:
	class Log:
		@staticmethod
		def i(msg):
			print(f"[GP5] INFO: {msg}")

		@staticmethod
		def e(msg):
			print(f"[GP5] ERROR: {msg}")


def _getArch():
	try:
		arch = platform.machine().lower()
		if "aarch64" in arch or "arm64" in arch:
			return "aarch64"
		elif "arm" in arch:
			return "armhf"
		elif "mips" in arch:
			return "mipsel"
	except Exception as e:
		Log.e(e)
	return "aarch64"


ArchBox = _getArch()


def _isAIOImage():
	try:
		from enigma import RT_NO_ELLIPSIS
		Log.i("AIO-Image found")
		return True
	except Exception:
		return False


isAIOImage = _isAIOImage()


def _getOEversion():
	try:
		with open("/etc/os-release", "r", encoding="utf-8") as f:
			for line in f:
				if line.startswith("VERSION_ID="):
					return line.split("=", 1)[1].strip().strip('"')
				elif line.startswith("VERSION="):
					return line[9:14].strip('"')
	except Exception as e:
		Log.e(e)
	return "6.0"


OEversion = _getOEversion()


def localeInit():
	lang = language.getLanguage()[:2]
	os_environ["LANGUAGE"] = lang
	gettext.bindtextdomain("geminilocale", resolveFilename(SCOPE_PLUGINS, "GP5/geminilocale/locale"))


def _(txt):
	t = gettext.dgettext("geminilocale", txt)
	if t == txt:
		t = gettext.gettext(txt)
	return t


localeInit()
language.addCallback(localeInit)
