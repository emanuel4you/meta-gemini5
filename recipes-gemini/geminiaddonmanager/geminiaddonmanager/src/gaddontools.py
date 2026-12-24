# -*- coding: utf-8 -*-
import os
import glob
import json
import subprocess

from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminilocale.gLocale import _, Log

from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, crawlDirectory, pathExists
from Components.config import config

GADDONDEBUG = 0
GADDON_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminiaddonmanager/")
GADDON_IMAGES = GADDON_PATH + "images/"
IMAGES_PATH = resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml", "/images/"))
GADDONSETUP = "/etc/enigma2/AddonConfig.json"
OPKGCONFFILE = "/etc/opkg/opkg.conf"

# Kommandos
IPKG_INSTALL = 1
IPKG_LIST = 2
IPKG_REMOVE = 3
IPKG_UPDATE = 4
IPKG_UPGRADE = 5
IPKG_INSTALL_LOCAL = 10
IPKG_AUTOREMOVE = 11
IPKG_REPAIR = 12

# Sortierung
ADDONS_SORT_BY_NAME = 1
ADDONS_SORT_BY_INST = 2
ADDONS_SORT_BY_NOINST = 3
ADDONS_SORT_BY_UPDATE = 4
ADDONS_SORT_BY_HOLD = 5

def NewAptConf(newValue):
    try:
        Log.i("write new opkg FeedTimeout %s" % newValue)
        newdata = ""
        if pathExists(OPKGCONFFILE):
            with open(OPKGCONFFILE, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip().startswith("option connect_timeout"):
                        newdata += line
        if newValue != "off":
            newdata += "option connect_timeout %s\n" % newValue
        with open(OPKGCONFFILE, "w", encoding="utf-8") as f:
            f.write(newdata)
    except Exception as e:
        Log.e(e)

def getSources():
    sources = []
    try:
        for conf in sorted(glob.glob("/etc/opkg/*.conf")):
            with open(conf, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("src"):
                        parts = line.split()
                        if len(parts) >= 3:
                            sources.append("%s (%s)" % (parts[2], parts[1]))
    except Exception as e:
        Log.e(e)
    return "\n".join(sources)

def PackageHold(package, what):
    try:
        flag = "hold" if what == "hold" else "ok"
        rc, out = subprocess.getstatusoutput("opkg flag %s '%s'" % (flag, package))
        if rc == 0:
            return None
        return out
    except Exception as e:
        Log.e(e)
        return str(e)

def getMetaInfo(item):
    if item.dynPicPath and pathExists(item.dynPicPath):
        return
    try:
        from Components.DreamInfoHandler import DreamInfoHandler
        def __dummy(status, progress):
            pass
        dlist = DreamInfoHandler(__dummy).getPackageDetails()
        if dlist:
            for x in dlist:
                attributes = x[0].get('attributes', {})
                if "package" in attributes:
                    a = attributes["package"][0]
                    if a.get("name") == item.name:
                        if 'screenshot' in attributes:
                            item.dynPicUrl = str(attributes['screenshot'])
                            ext = getUrlExtension(item.dynPicUrl)
                            item.dynPicPath = GetGeminiCachdir() + "/package_%s%s" % (item.name, ext)
    except Exception as e:
        Log.e(e)

def getPackageInfo(item):
    try:
        rc, out = subprocess.getstatusoutput("opkg info '%s'" % item.name)
        if rc == 0 and out:
            for line in out.split("\n"):
                a = line.split(": ", 1)
                if len(a) == 2 and a[0] and a[1]:
                    if a[0] == "Description":
                        item.metadata[a[0]] = _(a[1])
                    else:
                        item.metadata[a[0]] = a[1]
    except Exception as e:
        Log.e(e)

def ReadFilterConfig(JsonSortList):
    mlist = []

    ditem = CDirItem(name=_("Search"))
    ditem.staticPic = "search.svg"
    ditem.ID = "gaddon_search"
    ditem.metadata['sortbye'] = -2
    ditem.sortPara = -2
    mlist.append(ditem)

    ditem = CDirItem(name=_("Tasks"))
    ditem.staticPic = "folder.svg"
    ditem.ID = "gaddon_task"
    ditem.metadata["Description"] = _("Delete, install or update packages")
    ditem.metadata['sortbye'] = -1
    ditem.sortPara = -1
    ditem.filter = []
    ditem.items = []
    mlist.append(ditem)

    def _parseentry(val, extra=False):
        ditem = CDirItem(None, str(val['name']))
        ditem.ID = "gaddon_category"
        ditem.metadata["Description"] = _(str(val['desc']))
        ditem.hide = val.get('hide', 0)
        ditem.items = []
        ditem.filter = []
        ditem.metadata['sortbye'] = 1
        if ditem.name in JsonSortList:
            ditem.sortPara = JsonSortList[ditem.name]['listsort']
            ditem.metadata['sortbye'] = JsonSortList[ditem.name]['sortbye']
        for x in str(val['filter']).split(','):
            if x == "*":
                ditem.filter.append("")
            else:
                ditem.filter.append(str(x))
        return ditem

    fdata = readjson(filename=GADDON_PATH + "AddonFilterlist.json")
    if fdata:
        for x in fdata['entrys']:
            mlist.append(_parseentry(x))

    for path, nfile in crawlDirectory("/etc/enigma2", "AddonFilterlist_"):
        fdata = readjson(filename=os.path.join(path, nfile))
        if fdata:
            for x in fdata['entrys']:
                mlist.append(_parseentry(x, True))

    mlist.sort(key=lambda x: x.sortPara)
    return mlist

def _getHoldSet():
    holds = set()
    try:
        if pathExists("/var/lib/opkg/status"):
            cur_pkg = ""
            with open("/var/lib/opkg/status", "r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.startswith("Package: "):
                        cur_pkg = line.split(": ", 1)[1].strip()
                    elif line.startswith("Status: ") and "hold" in line and cur_pkg:
                        holds.add(cur_pkg)
    except Exception as e:
        Log.e(e)
    return holds

def createPackageLists(pump, messages, item):
    FullList = []
    PreviewList = {}

    try:
        result = simpleDownloadnoThread("http://blue-panel.com")
        if result:
            for x in result.split("\n"):
                if x.strip():
                    PreviewList[cutExtension(x.strip())] = x.strip()

        if not GADDONDEBUG:
            Log.i("opkg update")
            subprocess.getstatusoutput("opkg update")

        hold_set = _getHoldSet()

        # Installierte Pakete einlesen: "pkg - ver"
        installed_map = {}
        rc_i, out_i = subprocess.getstatusoutput("opkg list-installed")
        if rc_i == 0 and out_i:
            for line in out_i.split("\n"):
                parts = line.split(" - ", 2)
                if len(parts) >= 2:
                    installed_map[parts[0].strip()] = parts[1].strip()

        # Upgradable Pakete einlesen: "pkg - old_ver - new_ver"
        upgradable_map = {}
        rc_u, out_u = subprocess.getstatusoutput("opkg list-upgradable")
        if rc_u == 0 and out_u:
            for line in out_u.split("\n"):
                parts = line.split(" - ")
                if len(parts) >= 3:
                    upgradable_map[parts[0].strip()] = (parts[1].strip(), parts[2].strip())

        # Alle Pakete aus den Feeds einlesen: "pkg - ver - desc"
        seen = set()
        rc_a, out_a = subprocess.getstatusoutput("opkg list")
        if rc_a == 0 and out_a:
            for line in out_a.split("\n"):
                parts = line.split(" - ", 2)
                if len(parts) < 2:
                    continue
                pkgname = parts[0].strip()
                if not pkgname or pkgname in seen:
                    continue
                if pkgname.endswith(("-staticdev", "-dev", "-dbg", "-doc", "-meta")):
                    continue
                seen.add(pkgname)

                ver = parts[1].strip()
                desc = parts[2].strip() if len(parts) >= 3 else ""

                pitem = CStreamItem()
                pitem.staticPic = "addon.svg"
                pitem.staticCover = "addon.svg"
                pitem.staticPicFolder = GADDON_IMAGES
                pitem.mediatype = "package"
                pitem.name = pkgname
                pitem.metadata["Version"] = ver
                if desc:
                    pitem.metadata["Description"] = _(desc)

                if pkgname in PreviewList:
                    filename = PreviewList[pkgname]
                    pitem.dynPicUrl = "http://blue-panel.com" % filename
                    pitem.dynPicPath = GetGeminiCachdir() + "/package_" + filename

                if pkgname in installed_map:
                    pitem.metadata["Installed"] = True
                    pitem.metadata["Version"] = installed_map[pkgname]

                if pkgname in upgradable_map:
                    old_v, new_v = upgradable_map[pkgname]
                    pitem.metadata["Installed"] = True
                    pitem.metadata["Update"] = True
                    pitem.metadata["action"] = IPKG_UPDATE
                    pitem.metadata["oldVersion"] = old_v
                    pitem.metadata["Version"] = new_v

                if pkgname in hold_set:
                    pitem.staticPic = "addon_hold.svg"
                    pitem.metadata["hold"] = True

                FullList.append(pitem)

    except Exception as e:
        Log.e(str(e))
    Log.i("PackageList=%d" % len(FullList))
    PreviewList.clear()
    return item.kwargs, FullList

def cleanTasklist(tlist, item):
    what = item.metadata['action']
    found = False
    for i, o in enumerate(tlist):
        if o.name == item.name:
            if what == 0:
                del tlist[i]
            found = True
            break
    if not found and what != 0:
        tlist.append(item)
