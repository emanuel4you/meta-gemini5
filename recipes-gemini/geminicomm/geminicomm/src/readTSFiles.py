# -*- coding: utf-8 -*-
import os
import struct
import time
from bisect import insort
from datetime import datetime

def parseMJD(MJD):
    YY = int((MJD - 15078.2) / 365.25)
    MM = int((MJD - 14956.1 - int(YY * 365.25)) / 30.6001)
    D = MJD - 14956 - int(YY * 365.25) - int(MM * 30.6001)
    K = 0
    if MM == 14 or MM == 15:
        K = 1
    return (1900 + YY + K, MM - 1 - K * 12, D)

def unBCD(byte):
    return (byte >> 4) * 10 + (byte & 15)

class EitList:
    EIT_SHORT_EVENT_DESCRIPTOR = 77
    EIT_EXTENDED_EVENT_DESCRIPOR = 78
    
    def __init__(self, path = None):
        self.eit_file = None
        self.eit_mtime = 0
        self.eit = { }
        self.eit_file = path
        self.__readEitFile()

    def _EitList__mk_int(self, s):
        if s:
            return int(s)
        return 0
    
    def _EitList__toDate(self, d, t):
        if d and t:
            try:
                return datetime(int(d[0]), int(d[1]), int(d[2]), int(t[0]), int(t[1]))
            except ValueError:
                return None
        return None

    def getEitsid(self):
        return self.eit.get('service', '')

    def getEitTsId(self):
        return self.eit.get('transportstream', '')
    
    def getEitWhen(self):
        return self.eit.get('when', '')

    def getEitStartDate(self):
        return self.eit.get('startdate', '')

    def getEitStartTime(self):
        return self.eit.get('starttime', '')

    def getEitDuration(self):
        return self.eit.get('duration', '')

    def getEitName(self):
        return self.eit.get('name')

    def getEitDescription(self):
        return self.eit.get('description')

    def getEitShortDescription(self):
        return self.getEitName()

    def getEitExtendedDescription(self):
        return self.getEitDescription()

    def getEitLengthInSeconds(self):
        length = self.eit.get('duration', '')
        if len(length) > 2:
            return self._EitList__mk_int((length[0] * 60 + length[1]) * 60 + length[2])
        if len(length) > 1:
            return self._EitList__mk_int(length[0] * 60 + length[1])
        return self._EitList__mk_int(length)

    def getEitDate(self):
        return self._EitList__toDate(self.getEitStartDate(), self.getEitStartTime())

    def __readEitFile(self):
        if os.path.exists(self.eit_file):
            data = ''
            self.eit_mtime = os.path.getmtime(self.eit_file)
            f = None
            try:
                f = open(self.eit_file, 'rb')
                data = f.read()
            except Exception as e:
                pass
            finally:
                if f is not None:
                    f.close()

            if data and 12 <= len(data):
                pos = 0
                e = struct.unpack('>HHBBBBBBH', data[pos:pos + 12])
                event_id = e[0]
                date = parseMJD(e[1])
                time = (unBCD(e[2]), unBCD(e[3]), unBCD(e[4]))
                duration = (unBCD(e[5]), unBCD(e[6]), unBCD(e[7]))
                running_status = (e[8] & 57344) >> 13
                free_CA_mode = e[8] & 4096
                descriptors_len = e[8] & 4095
                if running_status in (1, 2):
                    self.eit['when'] = 'NEXT'
                elif running_status in (3, 4):
                    self.eit['when'] = 'NOW'
                    
                self.eit['startdate'] = date
                self.eit['starttime'] = time
                self.eit['duration'] = duration
                pos = pos + 12
                short_event_descriptor = []
                extended_event_descriptor = []
                component_descriptor = []
                content_descriptor = []
                linkage_descriptor = []
                parental_rating_descriptor = []

                while pos < len(data):
                    rec = ord(data[pos])
                    length = ord(data[pos + 1]) + 2

                    if rec == self.EIT_SHORT_EVENT_DESCRIPTOR:
                        event_name_length = ord(data[pos + 5])
                        short_event_descriptor.append(data[pos + 6:pos + 6 + event_name_length])
                    elif rec == self.EIT_EXTENDED_EVENT_DESCRIPOR:
                        extended_event_descriptor.append(data[pos + 8:pos + length])
                    elif rec == 80:
                        component_descriptor.append(data[pos + 8:pos + length])
                    elif rec == 84:
                        content_descriptor.append(data[pos + 8:pos + length])
                    elif rec == 74:
                        linkage_descriptor.append(data[pos + 8:pos + length])
                    elif rec == 85:
                        parental_rating_descriptor.append(data[pos + 2:pos + length])

                    pos += length


                self.eit['name'] = ''.join(short_event_descriptor)
                self.eit['description'] = ''.join(extended_event_descriptor)
            else:
                self.eit = { }
        else:
            self.eit = { }

#------------------------------------------------------------------------

class CutList:
    CUT_TYPE_IN = 0
    CUT_TYPE_OUT = 1
    CUT_TYPE_MARK = 2
    CUT_TYPE_LAST = 3
    CUT_TYPE_SAVEDLAST = 4
    
    def __init__(self, path):
        self.cut_file = path 
        self.cut_mtime = 0
        self.cut_list = []
        self.__readCutFile()

    def __insort(self, pts, what):
        if (pts, what) not in self.cut_list:
            insort(self.cut_list, (pts, what))

    def getCutList(self):
        return self.cut_list
        
    def getCutListMTime(self):
        return self.cut_mtime
        
    def getCutListLast(self):
        return self.__ptsToSeconds(self.__getCutListLast())
    
    def getCutListLength(self):
        return self.__ptsToSeconds(self.__getCutListLength())
        
    def _CutList__ptsToSeconds(self, pts):
        return pts / 90 / 1000

    def __getCutListLast(self):
        if self.cut_list:
            for (pts, what) in self.cut_list:
                if what == self.CUT_TYPE_LAST:
                    return pts
        return 0
    
    def __getCutListLength(self):
        if self.cut_list:
            for (pts, what) in self.cut_list:
                if what == self.CUT_TYPE_OUT:
                    return pts
        return 0
        
    def __getCutListSavedLast(self):
        if self.cut_list:
            for (pts, what) in self.cut_list:
                if what == self.CUT_TYPE_SAVEDLAST:
                    return pts
        return 0
        
    def __removeSavedLast(self, pts):
        if self.cut_list:
            for cp in self.cut_list[:]:
                if cp[0] == pts:
                    if cp[1] == self.CUT_TYPE_SAVEDLAST:
                        self.cut_list.remove(cp)
                cp[1] == self.CUT_TYPE_SAVEDLAST
        
    def __replaceLast(self, pts):
        if self.cut_list:
            for cp in self.cut_list[:]:
                if cp[1] == self.CUT_TYPE_LAST:
                    self.cut_list.remove(cp)
                    continue
                None
        if pts > 0:
            self.__insort(pts, self.CUT_TYPE_LAST)
            
    def __replaceOut(self, pts):
        if self.cut_list:
            for cp in self.cut_list[:]:
                if cp[1] == self.CUT_TYPE_OUT:
                    self.cut_list.remove(cp)
                    continue
                None
        if pts > 0:
            self.__insort(pts, self.CUT_TYPE_OUT)

    def saveCutFile(self, service):
        currPos = 0
        length = 0
        seek = service.seek()
        if seek:
            tmppos = seek.getPlayPosition()#aktuelle Position
            if isinstance(tmppos, list) and tmppos[0] == 0 and tmppos[1] > 0:
                currPos = long(tmppos[1])
            tmplen = seek.getLength()#Laenge des Filmes
            if isinstance(tmplen, list) and tmplen[0] == 0 and tmplen[1] > 0:
                length = long(tmplen[1])
        
        self.__removeSavedLast(self.__getCutListSavedLast())
        self.__replaceLast(currPos)
        self.__replaceOut(length)

        #CutsListe schreiben 
        if len(self.cut_list)>1:
            try:
                data = ''
                for (pts, what) in self.cut_list:
                    data += struct.pack('>QI', pts, what)
       
                if data:
                    with open(self.cut_file, 'wb') as cfile:
                        cfile.write(data)
            except Exception as e:
                pass
    
    def __readCutFile(self):
        if os.path.exists(self.cut_file):
            data = ''
            mtime = os.path.getmtime(self.cut_file)
            if self.cut_mtime == mtime:
                pass
            else:
                self.cut_mtime = mtime
                f = None
                try:
                    f = open(self.cut_file, 'rb')
                    data = f.read()
                except Exception:
                    pass
                finally:
                    if f is not None:
                        f.close()

                if data:
                    pos = 0
                    while pos + 12 <= len(data):
                        (pts, what) = struct.unpack('>QI', data[pos:pos + 12])
                        self.__insort(long(pts), what)
                        pos += 12
                        continue
                        None
        else:
            self.cut_list = []
