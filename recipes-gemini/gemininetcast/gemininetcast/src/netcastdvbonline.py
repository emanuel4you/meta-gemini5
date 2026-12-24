# -*- coding: utf-8 -*-
from .netcasttools import *
from .netcasttools import _
from Plugins.GP5.geminicomm.GeminiHelpScreens import GeminiCBox
from Plugins.GP5.gemininetcast.netcastepg import ChannelItem, getTVGIDChannelList

def _channelselected(ret=None):
	if ret:
		tvgChannel=ret[1]
		#Log.e("DVBChannel=%s TVG-ID=%s" %(tvgChannel.ref,tvgChannel.id))
		refname,channelname = CreateNeutralRef(tvgChannel.ref)
		x = refname.split('_')
		if len(x)>7:
			SetDVB2TVGid(x[3:7],tvgChannel.id)

def ChangeEPGOnlineAssign(session,ref,csel):
	channellist=getTVGIDChannelList(ref.toString())
	if len(channellist):
		session.openWithCallback(_channelselected, GeminiCBox, channellist, "%s (TVG-ID)" %_("Please select channel"),JumpChar=True)
