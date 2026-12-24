# -*- coding: utf-8 -*-
from Plugins.GP5.geminicomm.gcommtools import *
from enigma import addFont
from skin import dom_skins
from Plugins.GP5.geminilocale.gLocale import Log
import xml.etree.cElementTree

lcdskin = """<screen name="%s" position="0,0" size="132,64" id="1">
		<widget source="global.CurrentTime" render="Label" position="6,2" size="120,60" font="GLCD;54" halign="center" valign="center" zPosition="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
		<widget source="session.RecordState" render="FixedLabel" position="6,0" zPosition="2" size="120,64" text=" ">
			<convert type="ConfigEntryTest">config.usage.blinking_display_clock_during_recording,True,CheckSourceBoolean</convert>
			<convert type="ConditionalShowHide">Blink</convert>
		</widget>
	</screen>"""

lcdskinstandby = """<screen name="%s" position="0,0" size="132,64" id="1">
		<widget source="global.CurrentTime" render="Label" position="6,2" size="120,60" font="GLCD;54" halign="center" valign="center" zPosition="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
		<eLabel position="4,0" size="124,64" backgroundColor="#00ffffff" />
		<widget source="session.RecordState" render="FixedLabel" position="6,0" zPosition="2" size="120,64" text=" ">
			<convert type="ConfigEntryTest">config.usage.blinking_display_clock_during_recording,True,CheckSourceBoolean</convert>
			<convert type="ConditionalShowHide">Blink</convert>
		</widget>
	</screen>"""
	
oledskin = """<screen name="%s" position="0,0" size="96,64" id="2">
		<widget source="global.CurrentTime" render="Label" position="2,2" size="92,60" font="GLCD;41" halign="center" valign="center" zPosition="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
		<eLabel position="0,0" size="96,64" backgroundColor="#0000ff00" />
		<widget source="session.RecordState" render="FixedLabel" position="0,0" zPosition="2" size="96,64" text=" ">
			<convert type="ConfigEntryTest">config.usage.blinking_display_clock_during_recording,True,CheckSourceBoolean</convert>
			<convert type="ConditionalShowHide">Blink</convert>
		</widget>
	</screen>"""
	
oledskinstandby = """<screen name="%s" position="0,0" size="96,64" id="2">
		<widget source="global.CurrentTime" render="Label" position="2,2" size="92,60" font="GLCD;41" halign="center" valign="center" zPosition="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
		<eLabel position="0,0" size="96,64" backgroundColor="#00ff0000" />
		<widget source="session.RecordState" render="FixedLabel" position="0,0" zPosition="2" size="96,64" text=" ">
			<convert type="ConfigEntryTest">config.usage.blinking_display_clock_during_recording,True,CheckSourceBoolean</convert>
			<convert type="ConditionalShowHide">Blink</convert>
		</widget>
	</screen>"""

dm900lcdskin = """<screen name="%s" position="0,0" size="400,240" id="3">
		<widget source="global.CurrentTime" render="Label" position="0,0" size="400,240" font="Display;160" halign="center" valign="center" transparent="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
	</screen>"""
	
dm900lcdskinstandby = """<screen name="%s" position="0,0" size="400,240" id="3">
		<widget source="global.CurrentTime" render="Label" position="0,0" size="400,240" font="Display;160" halign="center" valign="center" transparent="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
	</screen>"""

twolcdskin = """<screen name="%s" position="0,0" size="240,80" id="100">
		<widget source="global.CurrentTime" render="Label" position="0,0" size="240,80" font="Display;80" halign="center" valign="center" transparent="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
	</screen>"""
	
twolcdskinstandby = """<screen name="%s" position="0,0" size="240,80" id="100">
		<widget source="global.CurrentTime" render="Label" position="0,0" size="240,80" font="Display;80" halign="center" valign="center" transparent="1">
			<convert type="ClockToText">Format:%s</convert>
		</widget>
	</screen>"""

	
def DisplayAsClock():
	if gpconfset.gwidgets.display_as_clock.getValue()==False:
		return
	try:
		Log.i("start")
		addFont("/usr/share/fonts/lcd.ttf", "GLCD", 100, False)
		for (path, skin) in dom_skins:
			count = 0
			for x in skin.iter():
				if len(skin) > count:
					name = skin[count].attrib.get('name')
					if name is not None and name.find('ummary') > 0:
						id  = skin[count].attrib.get('id')
						#Log.e("id=%s" %id)
						if id=="1" or id==None:
							if name=="StandbySummary":
								skin[count] = xml.etree.cElementTree.fromstring(lcdskinstandby %(name,"%H:%M"))
							else:
								skin[count] = xml.etree.cElementTree.fromstring(lcdskin %(name,"%H:%M"))
						elif id=="2":
							if name=="StandbySummary":
								skin[count] = xml.etree.cElementTree.fromstring(oledskinstandby %(name,"%H:%M"))
							else:
								skin[count] = xml.etree.cElementTree.fromstring(oledskin %(name,"%H:%M"))
						elif id=="3":
							if name=="StandbySummary":
								skin[count] = xml.etree.cElementTree.fromstring(dm900lcdskinstandby %(name,"%H:%M"))
							else:
								skin[count] = xml.etree.cElementTree.fromstring(dm900lcdskin %(name,"%H:%M"))
						elif id=="100":
							if name=="StandbySummary":
								skin[count] = xml.etree.cElementTree.fromstring(twolcdskinstandby %(name,"%H:%M"))
							else:
								skin[count] = xml.etree.cElementTree.fromstring(twolcdskin %(name,"%H:%M"))
								
					elif name is not None and name.find('LCDScreen') > 0:
						id  = skin[count].attrib.get('id')
						if id=="1" or id==None:
							skin[count] = xml.etree.cElementTree.fromstring(lcdskin %(name,"%H:%M"))
						elif id=="2":
							skin[count] = xml.etree.cElementTree.fromstring(oledskin %(name,"%H:%M"))
						elif id=="3":
							skin[count] = xml.etree.cElementTree.fromstring(dm900lcdskin %(name,"%H:%M"))
						elif id=="100":
							skin[count] = xml.etree.cElementTree.fromstring(twolcdskin %(name,"%H:%M"))
							
				count +=1
	except Exception as e:
		Log.e(e)
