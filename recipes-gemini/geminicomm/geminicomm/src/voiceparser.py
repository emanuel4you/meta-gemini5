# -*- coding: utf-8 -*-
from .gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _
from Tools.Directories import resolveFilename, SCOPE_PLUGINS

VOICEPARSER_DEBUG=0
VOICE_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminicomm/voice")
monthStr=(_("January"), _("February"), _("March"), _("April"), _("May"), _("June"), _("July"), _("August"), _("September"), _("October"), _("November"), _("December"))

def __SearchInt(searchstr):
	proz=False
	if str(searchstr).find("%")>0:
		proz=True
	val=re.findall('[0-9]+',searchstr)
	if val and len(val):
		return int(val[0]),proz
	return None,None

def VoiceParser(session,text,lang,volctrl):
	answertxt=""
	keyevent=None
	Log.i("'%s' '%s'" %(lang,text))
	filename="%s/%s.json" %(VOICE_PATH,lang)
	keywords = readjson(filename=filename)
	if not keywords:
		session.open(MessageBox, _("file '%s' was not found") %filename, MessageBox.TYPE_INFO, timeout=5)
	try:
		for x in keywords:
			event=str(x.get("event",""))
			answer=x.get("answer")
			match = re.search(x.get("key"), text)
			
			if match is not None:
				Log.e(event)
				if event=="test" and answer:
					if match.group(0).lower()=="ping":
						answertxt=str(answer[1])
					else:
						answertxt=str(answer[0])
					break
				elif event=="clock" and answer:
					ctime = time.localtime()
					if isinstance(answer,list):
						if ctime.tm_min==1:
							answertxt=str(answer[0] %(str(ctime.tm_hour),str(ctime.tm_min)))
						else:
							answertxt=str(answer[1] %(str(ctime.tm_hour),str(ctime.tm_min)))
					else:
						answertxt=str(answer %(str(ctime.tm_hour),str(ctime.tm_min)))
					break
				elif event=="date" and answer:
					ctime = time.localtime()
					answertxt=str(answer %(str(ctime.tm_mday),monthStr[ctime.tm_mon-1]))
					break
				elif event=="volume_up":
					offset,proz = __SearchInt(match.group(0))
					if offset:
						cvol=volctrl.getVolume()
						if VOICEPARSER_DEBUG:
							Log.e("Int=%d Proz=%r current=%d" %(offset,proz,cvol))
						volctrl.setVolume(cvol+offset, cvol+offset)
						if answer:
							answertxt=str(answer %str(volctrl.getVolume()))
					else:
						keyevent={"type":"key","text":"115"}
					break
				elif event=="volume_down":
					offset,proz = __SearchInt(match.group(0))
					if offset:
						cvol=volctrl.getVolume()
						if VOICEPARSER_DEBUG:
							Log.e("Int=-%d Proz=%r current=%d" %(offset,proz,cvol))
						volctrl.setVolume(cvol-offset, cvol-offset)
						if answer:
							answertxt=str(answer %str(volctrl.getVolume()))
					else:
						keyevent={"type":"key","text":"114"}
					
					break
				elif event=="volume_proz":
					offset,proz = __SearchInt(match.group(0))
					if offset:
						if VOICEPARSER_DEBUG:
							Log.e("Volume Proz=%d" %(offset))
						volctrl.setVolume(offset, offset)
					if answer:
						answertxt=str(answer %str(offset))
					break
					
	except Exception as e:
		Log.e(str(e))
	return answertxt,keyevent
