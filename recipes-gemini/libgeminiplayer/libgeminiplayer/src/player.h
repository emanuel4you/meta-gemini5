#ifndef __bp_player_h__
#define __bp_player_h__

#include <unistd.h>
#include <stdlib.h>
#include <stdio.h>
#include <fcntl.h>
#include <sstream>
#include <sys/vfs.h>
#include <sys/syslog.h>

#include <Python.h>
#include <lib/python/python.h>
#include <lib/base/thread.h>
#include <lib/base/ebase.h>
#include <lib/base/object.h>
#include <lib/base/message.h>
#include <lib/base/init.h>
#include <lib/base/init_num.h>

#include <gst/gst.h>
#include <gst/gstbuffer.h>

#define NBANDS 10


class Cplayer: public eMainloop, public eThread, public iObject
{
	DECLARE_REF(Cplayer);

	ePtr<eTimer> poll_timer;
	GstElement *m_gst_pipeline;
	void thread();
	void thread_finished();

	bool is_live;
	bool threadrunning;
	int gapless;
	int currVolume;
	gboolean currMuted;
	std::string currfile;
	std::string currTitle;
	std::string currArtist;
	std::string currAlbum;
	std::string currGenre;
	std::string currBitrate;
	int duration;
	int lastduration;
	int lastcurrtime;
	int eos_counter;
	void setSekking();
	
	void set_Frequenz();
	bool set_Equalizer(const char *value);
	bool startEqualizer;
	bool buffering;
	int freqValue[NBANDS];
	GObject *band[NBANDS];
	
	void setVolume(int vol);
	void setMute();

	struct Message
	{
		enum
		{
			none,
			gst,
			play,
			nextplay,
			play_noaudio,
			stop,
			pause,
			seek,
			mute,
			eof,
			error,
			sendstatus,
			senderror,
			sendtime,
			sendtitle,
			sendartist,
			sendalbum,
			sendgenre,
			sendcover,
			sendbitrate,
			volume,
			equalizer,
			mutechanged,
			volumechanged,
			quit
		};
		int m_type;
		const char *m_str0;
		const char *m_str1;
		int m_value;

		Message(int type=0, const char *str0="", const char *str1="", int value=0)
		{
			m_type = type;
			m_str0 = strdup(str0);
			m_str1 = strdup(str1);
			m_value = value;
		}
	};
	eFixedMessagePump<Message> msg_thread, msg_main;

	void gstPoll(const Message &message);
	void gstBusCall(GstBus *bus, GstMessage *msg);
    static GstBusSyncReply gstBusSyncHandler(GstBus *bus, GstMessage *message, gpointer user_data);
    static void playbinNotifySource(GObject *object, GParamSpec *unused, gpointer user_data);
	void pollTime();
	void sendEvent(int what, const char *str);
public:
#ifndef SWIG
	Cplayer(int vol, bool mute);
	~Cplayer();
#endif

	ePyObject statusevent;
	
	int startPlay(const char *file, const char* hw);
	int startPlayNoAudio(const char *file, int inLoop);
	void stopPlay();
	void pausePlay();
	void nextPlay();
	void seekPlay(const char *val);
	void mutePlay();
	void Volume(int vol);
	void Mute();
	void setEqualizer(const char *val);
};

#endif
