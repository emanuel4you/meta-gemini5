# -*- coding: utf-8 -*-
import os
import json
import operator
import subprocess

from Tools.Directories import resolveFilename, SCOPE_PLUGINS, SCOPE_CURRENT_SKIN, SCOPE_CONFIG, pathExists
from Components.config import config
from enigma import iServiceInformation, eServiceReference

from Plugins.GP5.geminilocale.gLocale import _, Log
from Plugins.GP5.geminicomm.gcommtools import *
from Plugins.GP5.geminicomm.plugin import gcommevent

GSCAMDEBUG = 0
GSCAM_PATH = resolveFilename(SCOPE_PLUGINS, "GP5/geminicamswitch/")
GSCAM_IMAGES = GSCAM_PATH + "images/"
IMAGES_PATH = resolveFilename(SCOPE_CURRENT_SKIN, config.skin.primary_skin.value.replace("/skin.xml", "/images/"))

def _hasSystemd():
    return pathExists("/run/systemd/system")

def CamdServiceCommand(action, entry):
    binary = entry.get('binary', '')
    path = entry.get('path', '')
    stype = entry.get('type', 'script')
    systemdunit = entry.get('systemdunit') or (str(binary) + ".service")

    if _hasSystemd():
        return subprocess.getstatusoutput("systemctl %s %s" % (action, systemdunit))

    # OE-Alliance SysVinit / direktes Startskript
    init_script = "/etc/init.d/softcam.%s" % binary
    if not pathExists(init_script) and path:
        init_script = str(path)

    if action == "status":
        rc, out = subprocess.getstatusoutput("ps w | grep -v grep | grep -i '%s'" % binary)
        return (0, out) if (rc == 0 and out.strip()) else (1, "%s is not running" % binary)

    if pathExists(init_script):
        if stype == "simple" and action == "start":
            return subprocess.getstatusoutput("start-stop-daemon -S -b -x '%s'" % init_script)
        elif stype == "simple" and action == "stop":
            return subprocess.getstatusoutput("killall -9 '%s'" % binary)
        elif stype == "simple" and action == "restart":
            subprocess.getstatusoutput("killall -9 '%s'" % binary)
            return subprocess.getstatusoutput("start-stop-daemon -S -b -x '%s'" % init_script)
        else:
            return subprocess.getstatusoutput("'%s' %s" % (init_script, action))

    if action in ("stop", "restart"):
        rc, out = subprocess.getstatusoutput("killall -9 '%s'" % binary)
        return rc, out
    return 1, "No start script found for %s" % binary

def readCamdjsons():
    camdlist = []
    cdir = resolveFilename(SCOPE_CONFIG)
    try:
        for name in os.listdir(cdir):
            if name.startswith('camd_'):
                with open(os.path.join(cdir, name), 'r', encoding='utf-8') as f:
                    tstr = json.loads(f.read())
                if tstr:
                    camdlist.append(tstr)
    except Exception as e:
        Log.e(e)
    camdlist.sort(key=operator.itemgetter('name'))
    return camdlist

def CheckRunningCamd():
    try:
        currcamd = gpconfset.gcammanager.currentbinary.value
        camdlist = readCamdjsons()
        systemdpath = "/lib/systemd/system/"
        Log.i("Current camd %s" % currcamd)

        if currcamd != "none":
            if ProcessRunning(currcamd):
                Log.i("Running camd %s" % currcamd)
                for x in camdlist:
                    binary = x.get('binary')
                    name = x.get('name')
                    if binary == currcamd:
                        gcommevent.startEvents("Camdname", (str(name), str(binary)))
                return

        pathRemove("/tmp/camd.socket")

        for x in camdlist:
            binary = x.get('binary')
            systemdunit = x.get('systemdunit')
            if binary != "none":
                if ProcessRunning(binary):
                    if _hasSystemd():
                        if systemdunit:
                            Log.i("Stop and disable camd %s" % binary)
                            subprocess.getoutput("systemctl disable %s" % systemdunit)
                            subprocess.getoutput("systemctl stop %s" % systemdunit)
                        else:
                            Log.i("Stop camd %s" % binary)
                            subprocess.getoutput("systemctl stop %s" % binary)
                    else:
                        Log.i("Stop camd %s" % binary)
                        CamdServiceCommand("stop", x)

        if currcamd == "none":
            Log.i("Running Ci-Modul")
            gcommevent.startEvents("Camdname", ("Common Interface", "Ci-Modul"))
            return

        for x in camdlist:
            binary = x.get('binary')
            systemdunit = x.get('systemdunit')
            path = x.get('path')
            name = x.get('name')
            stype = x.get('type')

            if systemdunit is None:
                systemdunit = str(binary) + ".service"

            if binary == currcamd:
                if _hasSystemd():
                    if not pathExists(systemdpath + str(systemdunit)) and path is not None:
                        Log.i("create %s" % systemdunit)
                        with open(systemdpath + str(systemdunit), 'w', encoding='utf-8') as cfile:
                            cfile.write("[Unit]\nAfter=dev-dvb-adapter0-ca0.device\n")
                            cfile.write("After=dev-dvb-adapter0-demux0.device\nAfter=dev-sci0.device\n\n")
                            if stype == "script":
                                cfile.write("[Service]\nType=forking\n")
                                cfile.write("ExecStart=%s start\n" % str(path))
                                cfile.write("ExecStop=%s stop\n" % str(path))
                            elif stype == "simple":
                                cfile.write("[Service]\nType=simple\n")
                                cfile.write("ExecStart=%s\n" % str(path))
                            else:
                                cfile.write("[Service]\nType=forking\n")
                                cfile.write("ExecStart=%s\n" % str(path))
                            cfile.write("Restart=on-failure\nNotifyAccess=main\nNonBlocking=true\n\n")
                            cfile.write("[Install]\nWantedBy=multi-user.target\n")
                        subprocess.getoutput("systemctl daemon-reload")
                    if pathExists(systemdpath + str(systemdunit)):
                        Log.i("Started camd %s" % binary)
                        gcommevent.startEvents("Camdname", (str(name), str(binary)))
                        subprocess.getoutput("systemctl start %s" % systemdunit)
                else:
                    rc, out = CamdServiceCommand("start", x)
                    Log.i("Started camd %s (rc=%s)" % (binary, rc))
                    gcommevent.startEvents("Camdname", (str(name), str(binary)))
                break
    except Exception as e:
        Log.e(e)

class CaidLists(object):
    def __init__(self, session):
        self.session = session
        self.CaidDescList = (
            (0x0100, 0xFF00, "Seca"),
            (0x0200, 0xFF00, "CCETT"),
            (0x0300, 0xFF00, "MSG MediaServices GmbH"),
            (0x0400, 0xFF00, "Eurodec"),
            (0x0500, 0xFF00, "Viaccess"),
            (0x0600, 0xFF00, "Irdeto"),
            (0x0700, 0xFF00, "Jerrold/GI/Motorola"),
            (0x0800, 0xFF00, "Matra Communication"),
            (0x0900, 0xFF00, "Videoguard"),
            (0x0A00, 0xFF00, "Nokia"),
            (0x0B00, 0xFF00, "Conax"),
            (0x0C00, 0xFF00, "NTL"),
            (0x0D00, 0xFF00, "Cryptoworks"),
            (0x0E00, 0xFF00, "Power VU "),
            (0x0F00, 0xFF00, "Sony"),
            (0x1000, 0xFF00, "Tandberg Television"),
            (0x1100, 0xFF00, "Thomson"),
            (0x1200, 0xFF00, "TV/Com"),
            (0x1300, 0xFF00, "HPT - Croatian Post and Telecommunications"),
            (0x1400, 0xFF00, "HRT - Croatian Radio and Television"),
            (0x1500, 0xFF00, "IBM"),
            (0x1600, 0xFF00, "Nera"),
            (0x1700, 0xFF00, "Betacrypt"),
            (0x1800, 0xFF00, "Nagravision"),
            (0x1900, 0xFF00, "Titan Information Systems"),
            (0x2000, 0xFF00, "Telefonica Servicios Audiovisuales"),
            (0x2100, 0xFF00, "STENTOR (France Telecom, CNES and DGA)"),
            (0x2200, 0xFF00, "Scopus Network Technologies"),
            (0x2300, 0xFF00, "BARCO AS"),
            (0x2400, 0xFF00, "Starguide Digital Networks"),
            (0x2500, 0xFF00, "Mentor Data Systems, Inc."),
            (0x2600, 0xFF00, "European Broadcasting Union"),
            (0x4700, 0xFF00, "General Instrument"),
            (0x4800, 0xFF00, "Telemann"),
            (0x4900, 0xFF00, "Digital TV Industry Alliance of China"),
            (0x4A00, 0xFFF0, "Tsinghua TongFang"),
            (0x4A10, 0xFFF0, "Easycas"),
            (0x4A20, 0xFFF0, "AlphaCrypt"),
            (0x4A30, 0xFFF0, "DVN Holdings"),
            (0x4A40, 0xFFF0, "Shanghai Advanced Digital Technology Co. Ltd."),
            (0x4A50, 0xFFF0, "Shenzhen Kingsky Company (China) Ltd."),
            (0x4A60, 0xFFF0, "@Sky"),
            (0x4A70, 0xFFF0, "Dream Multimedia TV"),
            (0x4A80, 0xFFF0, "THALESCrypt"),
            (0x4A90, 0xFFF0, "Runcom Technologies"),
            (0x4AA0, 0xFFF0, "SIDSA"),
            (0x4AB0, 0xFFF0, "Beijing Compunicate Technology Inc."),
            (0x4AC0, 0xFFF0, "Latens Systems Ltd"),
            (0x4AD0, 0xFFFF, "XCrypt Inc."),
            (0x4AD2, 0xFFFF, "Beijing Digital Video Technology Co., Ltd.")
        )

    def SocketConnected(self):
        try:
            rc, out = subprocess.getstatusoutput("netstat -x -n")
            if rc == 0 and out:
                for x in out.split("\n"):
                    if "/tmp/camd.socket" in x:
                        return True
        except Exception as e:
            Log.e(e)
        return False

    def ReadCamdFile(self, path="/tmp/ecm.info"):
        Log.i("read %s" % path)
        caid = ""
        pid = ""
        prov = ""
        full = ""
        try:
            if pathExists(path) and self.SocketConnected():
                with open(path, 'r', encoding='utf-8', errors='replace') as f:
                    lines = f.readlines()
                for x in lines:
                    full += x
                    line = x.strip().replace(" ", "")
                    if line.startswith('caid'):
                        caid = line[7:].upper()
                    if line.startswith('pid'):
                        pid = line[6:].upper()
                    if line.startswith('provid'):
                        prov = line[9:].upper()
                    elif line.startswith('prov'):
                        prov = line[7:].upper()
        except Exception as e:
            Log.e(e)
        return caid, pid, prov, full

    def getServiceInfos(self):
        ref = self.session.nav.getCurrentlyPlayingServiceReference()
        if ref and ref.type == eServiceReference.idDVB:
            service = self.session.nav.getCurrentService()
            if service:
                info = service.info()
                if info:
                    slist = info.getInfoObject(iServiceInformation.sCAIDPIDs) or []
                    slist.append(("Video PID:", info.getInfo(iServiceInformation.sVideoPID), True))
                    slist.append(("Audio PID:", info.getInfo(iServiceInformation.sAudioPID), True))
                    slist.append(("TSID:     ", info.getInfo(iServiceInformation.sTSID), True))
                    slist.append(("ONID:     ", info.getInfo(iServiceInformation.sONID), True))
                    slist.append(("SID:      ", info.getInfo(iServiceInformation.sSID), True))
                    return slist
        return []

    def getCaidName(self, caid):
        for x in self.CaidDescList:
            if hex(int(caid, 16) & x[1]) == hex(x[0]):
                return x[2]
        return ""
