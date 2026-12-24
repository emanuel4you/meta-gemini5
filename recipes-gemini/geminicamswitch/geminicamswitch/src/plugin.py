# -*- coding: utf-8 -*-
from .gscamtools import *
from .gscamtools import _
from Plugins.Plugin import PluginDescriptor
from Components.config import ConfigSubsection, ConfigText

gpconfset.gcammanager = ConfigSubsection()
gpconfset.gcammanager.currentbinary = ConfigText(default='none')

def backgroundstart(**kwargs):
    if kwargs['reason'] == 0:
        CheckRunningCamd()

def main(session, **kwargs):
    from .gscamScreen import Camswitch
    session.open(Camswitch)

def Plugins(**kwargs):
    list = []
    list.append(PluginDescriptor(where=PluginDescriptor.WHERE_AUTOSTART, fnc=backgroundstart))
    list.append(PluginDescriptor(name=_("Camd Manager"), description=_("start/stop Cam-Daemons"), where=PluginDescriptor.WHERE_PLUGINMENU, fnc=main, icon="images/icon_camd.svg", needsRestart=True))
    return list
