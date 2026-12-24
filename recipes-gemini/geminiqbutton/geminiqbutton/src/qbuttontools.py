# -*- coding: utf-8 -*-
import os
import json
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _, Log

from Components.ActionMap import ActionMap
from Components.PluginComponent import plugins
from Plugins.Plugin import PluginDescriptor
from Tools.Directories import resolveFilename, SCOPE_CONFIG, SCOPE_CURRENT_SKIN, SCOPE_PLUGINS, pathExists

if not hasattr(Log, "w"):
    Log.w = Log.i

def _hasPlugin(relpath):
    pdir = resolveFilename(SCOPE_PLUGINS, relpath)
    return pathExists(os.path.join(pdir, "plugin.py")) or pathExists(os.path.join(pdir, "__pycache__"))

QBUTTONDEBUG = 0
QBUTTON_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminiqbutton/")
QBUTTON_IMAGES = QBUTTON_PATH + "images/"

QP_CONFIG = resolveFilename(SCOPE_CONFIG, "qbuttonconfig.json")
QP_CONFIG_FUNCTION = resolveFilename(SCOPE_CONFIG, "qbuttonfunction.json")
QP_CONFIG_USER = resolveFilename(SCOPE_CONFIG, "qbuttonconfiguser.json")
QP_CONFIG_MYPLUGIN1 = resolveFilename(SCOPE_CONFIG, "qbuttonpluginmenu1.json")
QP_CONFIG_MYPLUGIN2 = resolveFilename(SCOPE_CONFIG, "qbuttonpluginmenu2.json")
QP_OtherOkApplication = _hasPlugin("Extensions/VirtualZap") or _hasPlugin("Extensions/2IB") or _hasPlugin("Extensions/CCcamInfo")

try:
    from Components.Sources.HbbtvApplication import HbbtvApplication
    QP_HbbtvApplication = True
except Exception:
    QP_HbbtvApplication = False

def getAllEnigmaPlugins(path=None, name=None):
    plist = []
    for p in plugins.plugins.get(PluginDescriptor.WHERE_PLUGINMENU, []):
        if p.path:
            plist.append(p)
    for p in plugins.plugins.get(PluginDescriptor.WHERE_EXTENSIONSMENU, []):
        if p.path:
            plist.append(p)
    return plist

def selectEnigmaPlugin(path, name):
    for p in plugins.plugins.get(PluginDescriptor.WHERE_PLUGINMENU, []):
        if p.path and p.path == path and p.name == name:
            return p
    for p in plugins.plugins.get(PluginDescriptor.WHERE_EXTENSIONSMENU, []):
        if p.path and p.path == path and p.name == name:
            return p
    return None

def readQbuttonConfig(key=None, orgforce=False, loadfunction=False):
    qlist = []
    try:
        if loadfunction and pathExists(QP_CONFIG_FUNCTION):
            with open(QP_CONFIG_FUNCTION, "r", encoding="utf-8") as f:
                jstr = f.read()
        else:
            if pathExists(QP_CONFIG_USER) and not orgforce:
                with open(QP_CONFIG_USER, "r", encoding="utf-8") as f:
                    jstr = f.read()
            else:
                with open(QP_CONFIG, "r", encoding="utf-8") as f:
                    jstr = f.read()

        tstr = json.loads(jstr)
        if tstr and tstr.get('entrys'):
            for x in tstr['entrys']:
                if key is None or key == str(x.get('key')):
                    entry = {}
                    entry['func'] = str(x.get('func') or "")
                    entry['default'] = str(x.get('default') or "nothing")
                    entry['menu'] = int(x.get('menu') or 0)
                    entry['key'] = str(x.get('key') or "")
                    entry['neutrino'] = str(x.get('neutrino') or "")
                    entry['module'] = str(x.get('module') or "")
                    entry['screen'] = str(x.get('screen') or "")
                    entry['code'] = str(x.get('code') or "")
                    entry['path'] = str(x.get('path') or "")
                    qlist.append(entry.copy())
                    if key:
                        break
        else:
            pathRemove(QP_CONFIG_USER)
    except Exception as e:
        Log.e(e)
    return qlist

def writeQbuttonConfig(qlist):
    Log.i("save JSON")
    try:
        llen = len(qlist)
        lcount = 0
        with open(QP_CONFIG_USER, "w", encoding="utf-8") as cfile:
            cfile.write("{\n\t\"entrys\": [\n")
            for x in qlist:
                lcount += 1
                cfile.write("\t{\n")
                if x['neutrino'] != "":
                    cfile.write("\t\t\"neutrino\" :\"%s\",\n" % x['neutrino'])
                if x['screen'] != "" and x['module'] != "":
                    cfile.write("\t\t\"screen\" :\"%s\",\n" % x['screen'])
                    cfile.write("\t\t\"module\" :\"%s\",\n" % x['module'])
                if x['code'] != "":
                    code = x['code'].replace("\n", "\\n").replace("\t", "\\t")
                    cfile.write("\t\t\"code\" :\"%s\",\n" % code)
                if x['path'] != "":
                    cfile.write("\t\t\"path\" :\"%s\",\n" % x['path'])
                if x['func'] != "":
                    cfile.write("\t\t\"func\" :\"%s\",\n" % x['func'])
                if x['default'] != "" and x['default'] != "nothing":
                    cfile.write("\t\t\"default\" :\"%s\",\n" % x['default'])
                cfile.write("\t\t\"key\" :\"%s\"\n" % x['key'])
                if lcount != llen:
                    cfile.write("\t},\n")
                else:
                    cfile.write("\t}\n")
            cfile.write("\t]\n}\n")
    except Exception as e:
        Log.e(e)

def saveQbuttonMyPlugin(qlist, filename):
    Log.i("save JSON")
    try:
        llen = len(qlist)
        lcount = 0
        with open(filename, "w", encoding="utf-8") as cfile:
            cfile.write("{\n\t\"entrys\": [\n")
            for x in qlist:
                lcount += 1
                cfile.write("\t{\n")
                cfile.write("\t\t\"path\" :\"%s\",\n" % x.path)
                cfile.write("\t\t\"name\" :\"%s\"\n" % x.name)
                if lcount != llen:
                    cfile.write("\t},\n")
                else:
                    cfile.write("\t}\n")
            cfile.write("\t]\n}\n")
    except Exception as e:
        Log.e(e)

def readQbuttonMyPlugin(filename):
    retlist = []
    try:
        if pathExists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                tstr = json.loads(f.read())
            if tstr:
                plist = getAllEnigmaPlugins()

                def _foundPlugin(path, name):
                    for x in plist:
                        if x.name == name and x.path == path:
                            return x
                    return None

                for x in tstr['entrys']:
                    if x.get('name') and x.get('path'):
                        plugin = _foundPlugin(str(x.get('path')), str(x.get('name')))
                        if plugin:
                            retlist.append(plugin)
    except Exception as e:
        Log.e(e)
    return retlist

class MQBActionMap(ActionMap):
    def action(self, contexts, action):
        if action in self.actions:
            res = self.actions[action](action)
            if res is not None:
                return res
            return 1
        else:
            return ActionMap.action(self, contexts, action)

    def remove(self, action):
        if action in self.actions:
            del self.actions[action]
