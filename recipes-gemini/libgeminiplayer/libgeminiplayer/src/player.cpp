#include "player.h"
//alsa
#include <alsa/asoundlib.h>

#define ROUTINE_NAME	"GP5player"

DEFINE_REF(Cplayer);

typedef enum {
  GST_PLAY_FLAG_VIDEO         = (1 << 0),
  GST_PLAY_FLAG_AUDIO         = (1 << 1),
  GST_PLAY_FLAG_TEXT          = (1 << 2),
  GST_PLAY_FLAG_VIS           = (1 << 3),
  GST_PLAY_FLAG_SOFT_VOLUME   = (1 << 4),
  GST_PLAY_FLAG_NATIVE_AUDIO  = (1 << 5),
  GST_PLAY_FLAG_NATIVE_VIDEO  = (1 << 6),
  GST_PLAY_FLAG_DOWNLOAD      = (1 << 7),
  GST_PLAY_FLAG_BUFFERING     = (1 << 8),
  GST_PLAY_FLAG_DEINTERLACE   = (1 << 9)
} GstPlayFlags;

void myDebug(int what, const char *where, const char* str, ...)
{
	char buf[1024], print_buf[1024];
	va_list ap;
	va_start(ap, str);
	vsnprintf(buf, 1023, str, ap);
	va_end(ap);

	switch(what)
	{
		case LOG_ERR:
			snprintf(print_buf, sizeof(print_buf), "[%s] ERROR <%s>",where, buf);
			break;
		default:
			snprintf(print_buf, sizeof(print_buf), "[%s] %s",where, buf);
			break;
	}

	printf("%s\n",print_buf);
	syslog(LOG_DAEMON | what, print_buf);
}

static int getDuration(GstElement* pipeline)
{
	GstFormat timeFormat = GST_FORMAT_TIME;
	gint64 timeLength = 0;
	if (!gst_element_query_duration(pipeline, timeFormat, &timeLength) || timeFormat != GST_FORMAT_TIME || timeLength == GST_CLOCK_TIME_NONE)
	{
		//myDebug(LOG_ERR,ROUTINE_NAME,"Time duration query failed");
		return 0;
	}
	else	return GST_TIME_AS_SECONDS(timeLength);
}

static int currentPosition(GstElement* pipeline)
{
	GstQuery* query = gst_query_new_position(GST_FORMAT_TIME);
	if (!gst_element_query(pipeline, query))
	{
		//myDebug(LOG_ERR,ROUTINE_NAME,"Position query failed...");
		gst_query_unref(query);
		return -1;
	}

	gint64 position;
	gst_query_parse_position(query, 0, &position);
	gst_query_unref(query);

	return GST_TIME_AS_SECONDS(position);
}

/*static void mediaPlayerPrivateVolumeChangedCallback(GObject *element, GParamSpec *pspec, gpointer user_data)
{
	Cjukebox *_this = (Cjukebox*)user_data;
	double volume;
	g_object_get(_this->m_gst_playbin, "volume", &volume, NULL);
	myDebug(LOG_INFO,ROUTINE_NAME,"volume %f",volume);
}

static void mediaPlayerPrivateMuteChangedCallback(GObject *element, GParamSpec *pspec, gpointer user_data)
{
	Cjukebox *_this = (Cjukebox*)user_data;
	gboolean muted;
	g_object_get(_this->m_gst_playbin, "mute", &muted, NULL);
	myDebug(LOG_INFO,ROUTINE_NAME,"mute %s",(muted ? "on" : "off"));
}*/

//------------------------------------------------------------------------------------


Cplayer::Cplayer(int vol, bool mute)
	:msg_thread(this,1), msg_main(eApp,1), poll_timer(eTimer::create(this)), statusevent(Py_None)
{
	Py_INCREF(statusevent);
	CONNECT(msg_thread.recv_msg, Cplayer::gstPoll);
	CONNECT(msg_main.recv_msg, Cplayer::gstPoll);
	CONNECT(poll_timer->timeout, Cplayer::pollTime);
	
	buffering = false;
	currVolume = vol;
	currMuted = mute;
	threadrunning = false;
	gapless = 0;
	m_gst_pipeline = NULL;
}

Cplayer::~Cplayer()
{
	msg_thread.send(Message(Message::quit));
	kill();
}

void Cplayer::thread()
{
	hasStarted();
	nice(4);
	reset();
	runLoop();
}

void Cplayer::thread_finished()
{
	//printf("________________________thread_finished\n");
	threadrunning=false;
}

bool Cplayer::set_Equalizer(const char *value)
{
	int count=0;
	std::stringstream ss(value);
	std::string item;
	while(std::getline(ss, item, ','))
		if(item.length()>0 && isdigit(item[0]))
		{
			freqValue[count++] = atoi(item.c_str());
		}
	if(count==10)
	{
		myDebug(LOG_INFO,ROUTINE_NAME,"set equalizer=%s",value);
		return true;
	}
	return false;
}

void Cplayer::set_Frequenz()
{
	for(int i = 0; i < NBANDS; i++)
	{
		if(band[i]!=NULL)
			g_object_set (band[i], "gain", (gdouble)freqValue[i]-24, NULL);
		//myDebug(LOG_INFO,ROUTINE_NAME,"%d",freqValue[i]-24);
	}
}

void Cplayer::setVolume(int val)
{
	if(m_gst_pipeline)
	{
		currVolume += val;
		if(currVolume>100)
			currVolume=100;
		if(currVolume<0)
			currVolume=0;

		myDebug(LOG_INFO,ROUTINE_NAME,"currVolume=%d",currVolume);
		g_object_set (G_OBJECT (m_gst_pipeline), "volume", currVolume/100.0, NULL);
		msg_main.send(Message(Message::volumechanged,std::to_string(currVolume).c_str()));
	}
}

void Cplayer::setMute()
{
	if(m_gst_pipeline)
	{
		if(currMuted)
		{
			currMuted=false;
			msg_main.send(Message(Message::mutechanged,"0"));
		}
		else
		{
			currMuted=true;
			msg_main.send(Message(Message::mutechanged,"1"));
		}

		g_object_set(G_OBJECT (m_gst_pipeline), "mute", currMuted, NULL);
		myDebug(LOG_INFO,ROUTINE_NAME,"currMuted=%d",int(currMuted));
	}
}

void Cplayer::gstBusCall(GstBus *bus, GstMessage *msg)
{
	if (!msg)	return;
	GstObject *source = GST_MESSAGE_SRC(msg);
	if (!GST_IS_OBJECT(source))
		return;
		
	//myDebug(LOG_INFO,ROUTINE_NAME,"debug messages %s",gst_message_type_get_name(GST_MESSAGE_TYPE(msg)));
	
	switch(GST_MESSAGE_TYPE (msg))
	{
		case GST_MESSAGE_EOS:
		{
			if(gapless)//bei endloss glecih auf null setzen und neu starten
			{
				if(!gst_element_seek(m_gst_pipeline, 1.0, GST_FORMAT_TIME, GST_SEEK_FLAG_FLUSH, GST_SEEK_TYPE_SET, 0, GST_SEEK_TYPE_NONE, GST_CLOCK_TIME_NONE))
					myDebug(LOG_ERR,ROUTINE_NAME,"Seek failed");
			}
			else
			{
				msg_thread.send(Message(Message::eof));
			}
			break;
		}
		case GST_MESSAGE_STATE_CHANGED:
		{
			if(GST_MESSAGE_SRC(msg) != GST_OBJECT(m_gst_pipeline))
				break;
			
			GstState old_state, new_state;
			gst_message_parse_state_changed(msg, &old_state, &new_state, NULL);

			if(old_state != new_state)
			{
				//myDebug(LOG_INFO,ROUTINE_NAME,"state changed %d %d",old_state,new_state);
				//das erste Pause nach Ready abfangen und Play senden
				if(new_state==GST_STATE_PAUSED && old_state==GST_STATE_READY)
					msg_main.send(Message(Message::sendstatus, gst_element_state_get_name(GST_STATE_PLAYING)));
				else
					msg_main.send(Message(Message::sendstatus, gst_element_state_get_name(new_state)));
			}
			break;
		}
		case GST_MESSAGE_ERROR:
		{
			GError *err;
			gst_message_parse_error(msg, &err, NULL);
			if(err)
			{
				msg_thread.send(Message(Message::error,err->message));
				g_error_free(err);
			}
			break;
		}
		case GST_MESSAGE_DURATION:
		{
			/*GstState state;
			gst_element_get_state (m_gst_pipeline, &state, NULL, GST_CLOCK_TIME_NONE);
			myDebug(LOG_INFO,ROUTINE_NAME,"duration=%d state=%d", duration, state);*/
			if(m_gst_pipeline && duration>0)
			{
				duration=getDuration(m_gst_pipeline);
				//myDebug(LOG_INFO,ROUTINE_NAME,"duration has changed %d", duration);
			}
			break;
		}
		case GST_MESSAGE_TAG:
		{
			GstTagList *tags;
			gst_message_parse_tag(msg, &tags);
			
			if(tags)
			{
				guint valuebitrate;
				gchar *valuetitle, *valueartist, *valuegenre, *valuealbum;
				std::string tmpvalue;
				if(gst_tag_list_get_uint(tags, GST_TAG_BITRATE, &valuebitrate))
				{
					char buff[50];
					snprintf(buff, sizeof(buff), "%dkbit/s", valuebitrate/1000);
					tmpvalue=buff;
					if(currBitrate!=tmpvalue)
					{
						currBitrate=tmpvalue;
						myDebug(LOG_INFO,ROUTINE_NAME,"Bitrate=%s",buff);
						msg_main.send(Message(Message::sendbitrate, buff));
					}
				}
				if(gst_tag_list_get_string(tags, GST_TAG_TITLE, &valuetitle))
				{
					tmpvalue=valuetitle;
					if(currTitle!=tmpvalue)
					{
						currTitle=valuetitle;
						myDebug(LOG_INFO,ROUTINE_NAME,"title=%s",valuetitle);
						msg_main.send(Message(Message::sendtitle, valuetitle));
					}
					g_free(valuetitle);
				}
				if(gst_tag_list_get_string(tags, GST_TAG_ARTIST, &valueartist))
				{
					tmpvalue=valueartist;
					if(currArtist!=tmpvalue)
					{
						currArtist=tmpvalue;
						myDebug(LOG_INFO,ROUTINE_NAME,"artist=%s",valueartist);
						msg_main.send(Message(Message::sendartist, valueartist));
					}
					g_free(valueartist);
				}
				if(gst_tag_list_get_string(tags, GST_TAG_GENRE, &valuegenre))
				{
					tmpvalue=valuegenre;
					if(currGenre!=tmpvalue)
					{
						currGenre=tmpvalue;
						myDebug(LOG_INFO,ROUTINE_NAME,"genre=%s",valuegenre);
						msg_main.send(Message(Message::sendgenre, valuegenre));
					}
					g_free(valuegenre);
				}
				if(gst_tag_list_get_string(tags, GST_TAG_ALBUM, &valuealbum))
				{
					tmpvalue=valuealbum;
					if(currAlbum!=tmpvalue)
					{
						currAlbum=tmpvalue;
						myDebug(LOG_INFO,ROUTINE_NAME,"album=%s",valuealbum);
						msg_main.send(Message(Message::sendalbum, valuealbum));
					}
					g_free(valuealbum);
				}
				const GValue *gv_image = gst_tag_list_get_value_index(tags, GST_TAG_IMAGE, 0);
				if(gv_image)
				{
					GstSample *sample = (GstSample *)g_value_get_boxed(gv_image);
					if(sample)
					{
						GstBuffer *buf_image = gst_sample_get_buffer(sample);
						GstMapInfo map;
						gst_buffer_map(buf_image, &map, GST_MAP_READ);
						int fd = ::open("/tmp/.cache/gemini/.streamcover", O_CREAT|O_WRONLY|O_TRUNC, 0644);
						if(fd)
						{
							::write(fd, map.data, map.size);
							::close(fd);
							msg_main.send(Message(Message::sendcover, "/tmp/.cache/gemini/.streamcover"));
						}
						gst_buffer_unmap(buf_image, &map);
						myDebug(LOG_INFO,ROUTINE_NAME,"Picture in id3 tag");
					}
				}
				
				gst_tag_list_free(tags);
			}
			break;
		}
		case GST_MESSAGE_BUFFERING:
		{
			if (is_live) break;
			gint percent=0;
			gst_message_parse_buffering (msg, &percent);
			//myDebug(LOG_INFO,ROUTINE_NAME,"Buffering (%3d%%)", percent);
			if(percent == 100)
			{
				gst_element_set_state (m_gst_pipeline, GST_STATE_PLAYING);
				buffering = false;
			}
			else
			{
				GstState currentState;
				gst_element_get_state(m_gst_pipeline, &currentState, 0, 0);
				if(buffering==false && currentState==GST_STATE_PLAYING)
					gst_element_set_state (m_gst_pipeline, GST_STATE_PAUSED);
				buffering = true;
			}
			break;
		}
		default:
			//myDebug(LOG_INFO,ROUTINE_NAME,"messagetype=%d",GST_MESSAGE_TYPE (msg));
			break;
	}
}

void Cplayer::pollTime()
{
	if(m_gst_pipeline)
	{
		if(duration<=0)
			duration=getDuration(m_gst_pipeline);
		
		
		int currtime=currentPosition(m_gst_pipeline)+1;
		if(currtime>duration)
			duration=currtime;
			
		if(currtime>0)
		{
			GstState currentState;//weil manchmal kein EOF kommt Zeit vergleichen und selbst EOF auslösen
			gst_element_get_state(m_gst_pipeline, &currentState, 0, 0);
			if(currentState==GST_STATE_PLAYING)
			{
				//myDebug(LOG_INFO,ROUTINE_NAME,"%d %d %d",duration, currtime,currentState);
				if(duration==lastduration && currtime==lastcurrtime)
				{
					if(eos_counter>3)
					{
						myDebug(LOG_INFO,ROUTINE_NAME,"force EOF %d",gapless);
						if(gapless)//bei endloss glecih auf null setzen und neu starten
						{
							if(!gst_element_seek(m_gst_pipeline, 1.0, GST_FORMAT_TIME, GST_SEEK_FLAG_FLUSH, 	GST_SEEK_TYPE_SET, 0, GST_SEEK_TYPE_NONE, GST_CLOCK_TIME_NONE))
								myDebug(LOG_ERR,ROUTINE_NAME,"Seek failed");
						}
						else
						{
							msg_thread.send(Message(Message::eof));
						}
					}
					else eos_counter+=1;
				}
				else
				{
					lastduration=duration;
					lastcurrtime=currtime;
					eos_counter=0;
				}
			}
	
			char tmp[2048];
			snprintf(tmp,sizeof(tmp),"%d %d %s",duration, currtime, currfile.c_str());
			msg_main.send(Message(Message::sendtime, tmp));
		}
	}
}

GstBusSyncReply Cplayer::gstBusSyncHandler(GstBus *bus, GstMessage *message, gpointer user_data)
{
	Cplayer *_this = (Cplayer*)user_data;
	_this->msg_thread.send(Message(Message::gst));
	return GST_BUS_PASS;
}
void Cplayer::playbinNotifySource(GObject *object, GParamSpec *unused, gpointer user_data)
{
	GstElement *source = NULL;
	Cplayer *_this = (Cplayer*)user_data;
	g_object_get(object, "source", &source, NULL);
	if (source)
	{
		if (g_object_class_find_property(G_OBJECT_GET_CLASS(source), "ssl-strict") != 0)
		{
			g_object_set(G_OBJECT(source), "ssl-strict", FALSE, NULL);
		}
		/*if (g_object_class_find_property(G_OBJECT_GET_CLASS(source), "location") != 0)
		{
			gchar *location;
			g_object_get(G_OBJECT(source), "location", &location, NULL);
			myDebug(LOG_INFO,ROUTINE_NAME,"location=%s",location);
		}*/
		gst_object_unref(source);
	}
}

void Cplayer::gstPoll(const Message &msg)
{
	switch(msg.m_type)
	{
		case Message::gst:
		{
			GstBus *bus = gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline));
			GstMessage *message;
			if(bus)
			{
				while ((message = gst_bus_pop(bus)))
				{
					gstBusCall(bus, message);
					gst_message_unref (message);
				}
			}
			break;
		}
		case Message::play:
		{
			currTitle = "";
			currArtist = "";
			currAlbum = "";
			currGenre = "";
			startEqualizer=false;
			currfile = msg.m_str0;
			std::string device = msg.m_str1;
			/*currVolume = PyInt_AsLong( PySequence_Fast_GET_ITEM(m_pob, 2));
			if(PySequence_Size(m_pob) == 4)
				startEqualizer=set_Equalizer(PyString_AS_STRING(PySequence_Fast_GET_ITEM(m_pob, 3)));*/

			std::string teststring="";
			for(int i=0; i<currfile.length(); ++i)
				teststring+=std::tolower(currfile[i]);

			duration=0;
			lastduration=-1;
			lastcurrtime=-1;
			eos_counter=0;
						
			myDebug(LOG_INFO,ROUTINE_NAME,"play dev='%s' playfile='%s' volume=%d mute=%d", device.c_str(), currfile.c_str(), currVolume, int(currMuted));

			m_gst_pipeline = gst_element_factory_make("playbin", "player");
			if(teststring.find("http")==0 || teststring.find("rtsp")==0 || teststring.find("rtp")==0)
			{
				g_signal_connect(G_OBJECT (m_gst_pipeline), "notify::source", G_CALLBACK (playbinNotifySource), this);
				//g_object_set(G_OBJECT (m_gst_pipeline), "connection-speed", (guint64)(4495000LL), NULL);
			}
			//g_signal_connect(gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline)), "notify::volume", G_CALLBACK(mediaplayerPrivateVolumeChangedCallback), this);
			//g_signal_connect(gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline)), "notify::mute", G_CALLBACK(mediaplayerPrivateMuteChangedCallback), this);
			
			if(m_gst_pipeline && currfile.length())
			{
				gchar *uri;
				if(currfile[0]=='/')
					uri = g_filename_to_uri(currfile.c_str(), NULL, NULL);
				else
					uri = g_strdup((const gchar *) currfile.c_str());
				g_object_set(G_OBJECT(m_gst_pipeline), "uri", uri, NULL);
				g_free(uri);

				int flags = GST_PLAY_FLAG_AUDIO | GST_PLAY_FLAG_SOFT_VOLUME;
				if(currVolume==-1)
					flags = GST_PLAY_FLAG_AUDIO;
				
				g_object_set (G_OBJECT (m_gst_pipeline), "flags", flags, NULL);
	
				if(device.length())
				{
					GstElement *sink = gst_element_factory_make ("alsasink", "audio-sink");
					if(sink==NULL)
					{
						myDebug(LOG_ERR,ROUTINE_NAME,"sink not found");
						gst_object_unref(GST_OBJECT(m_gst_pipeline));
						m_gst_pipeline=NULL;
						currfile.clear();
					}
					else
					{
						g_object_set (G_OBJECT (sink),"device",device.c_str(), NULL);//"hw:0,0", "hw:1,0", "bluetooth", "rawbluetooth"
				
						if(startEqualizer)
						{
							GstElement *equalizer = gst_element_factory_make ("equalizer-nbands", "equalizer");
							if(equalizer==NULL)
							{
								myDebug(LOG_ERR,ROUTINE_NAME,"equalizer not found");
								gst_object_unref(GST_OBJECT(m_gst_pipeline));
								m_gst_pipeline=NULL;
								break;
							}
							g_object_set (G_OBJECT (equalizer), "num-bands", NBANDS, NULL);
	
							GstElement *convert = gst_element_factory_make ("audioconvert", "audioconvert");
							if(convert==NULL)
							{
								myDebug(LOG_ERR,ROUTINE_NAME,"convert not found");
								gst_object_unref(GST_OBJECT(m_gst_pipeline));
								m_gst_pipeline=NULL;
								break;
							}
	
							GstElement *bin = gst_bin_new ("audio_sink_bin");
							gst_bin_add_many (GST_BIN (bin), equalizer, convert, sink, NULL);
							gst_element_link_many (equalizer, convert, sink, NULL);
							GstPad *pad, *ghost_pad;
							pad = gst_element_get_static_pad (equalizer, "sink");
							ghost_pad = gst_ghost_pad_new ("sink", pad);
							gst_pad_set_active (ghost_pad, TRUE);
							gst_element_add_pad (bin, ghost_pad);
							gst_object_unref (pad);
		
							g_object_set (GST_OBJECT (m_gst_pipeline), "audio-sink", bin, NULL);
		
							for(int i = 0; i < NBANDS; i++)
							{
								band[i] = gst_child_proxy_get_child_by_index (GST_CHILD_PROXY (equalizer), i);
								if(band[i])
								{
									gdouble freq, bw, gain;
									g_object_get (G_OBJECT (band[i]), "freq", &freq, NULL);
									g_object_get (G_OBJECT (band[i]), "bandwidth", &bw, NULL);
									g_object_get (G_OBJECT (band[i]), "gain", &gain, NULL);
									//printf("%dHz Bandwidth=%d Gain=%d\n", (int) (freq + 0.5), (int) bw, (int) gain);
								}
							}
							set_Frequenz();
						}
						else
						{
							for(int i = 0; i < NBANDS; i++)
								band[i] = NULL;
							g_object_set(G_OBJECT (m_gst_pipeline), "audio-sink", sink, NULL);
						}
					}
				}

				gst_bus_set_sync_handler(gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline)), gstBusSyncHandler, this, NULL);
				GstStateChangeReturn ret=gst_element_set_state(m_gst_pipeline, GST_STATE_PLAYING);
				if (ret == GST_STATE_CHANGE_FAILURE)
				{
					myDebug(LOG_ERR,ROUTINE_NAME,"Unable to set the pipeline to the playing state.");
					gst_object_unref(GST_OBJECT(m_gst_pipeline));
					m_gst_pipeline=NULL;
				}
				else if(ret == GST_STATE_CHANGE_NO_PREROLL)
				{
					is_live = true;
					myDebug(LOG_INFO,ROUTINE_NAME,"is live");
				}
				
				if(m_gst_pipeline && currVolume>-1)
				{
					g_object_set(G_OBJECT (m_gst_pipeline), "volume", currVolume/100.0, NULL);
					g_object_set(G_OBJECT (m_gst_pipeline), "mute", currMuted, NULL);
					
					poll_timer->start(1000);
				}
			}
			break;
		}
		case Message::play_noaudio:
		{
			currfile = msg.m_str0;
			gapless = msg.m_value;

			m_gst_pipeline = gst_element_factory_make("playbin", "player");
			if(m_gst_pipeline && currfile.length())
			{
				gchar *uri;
				if(currfile[0]=='/')
					uri = g_filename_to_uri(currfile.c_str(), NULL, NULL);
				else
					uri = g_strdup((const gchar *) currfile.c_str());
				g_object_set(G_OBJECT(m_gst_pipeline), "uri", uri, NULL);
				g_free(uri);

				int flags = GST_PLAY_FLAG_VIDEO;
				g_object_set (G_OBJECT (m_gst_pipeline), "flags", flags, NULL);
	
				GstElement *sink = gst_element_factory_make ("fakesink", "audio-sink");
				if(sink==NULL)
				{
					myDebug(LOG_ERR,ROUTINE_NAME,"sink not found");
					gst_object_unref(GST_OBJECT(m_gst_pipeline));
					currfile.clear();
				}
				else
				{
					for(int i = 0; i < NBANDS; i++)
						band[i] = NULL;
					g_object_set(G_OBJECT (m_gst_pipeline), "audio-sink", sink, NULL);
				}
	
				gst_bus_set_sync_handler(gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline)), gstBusSyncHandler, this, NULL);
				
				GstStateChangeReturn ret=gst_element_set_state(m_gst_pipeline, GST_STATE_PLAYING);
				if (ret == GST_STATE_CHANGE_FAILURE)
				{
					g_printerr ("Unable to set the pipeline to the playing state.\n");
					gst_object_unref(GST_OBJECT(m_gst_pipeline));
					m_gst_pipeline=NULL;
				}
				else if(ret == GST_STATE_CHANGE_NO_PREROLL)
				{
					is_live = true;
				}
				poll_timer->start(1000);
				myDebug(LOG_INFO, ROUTINE_NAME,"play_noaudio file=%s gapless=%d", currfile.c_str(),gapless);
			}
			break;
		}
		case Message::stop:
		case Message::eof:
		case Message::error:
		case Message::nextplay:
			poll_timer->stop();
			currfile.clear();
			duration=0;

			if(m_gst_pipeline)
			{
				// disconnect sync handler callback
				gst_bus_set_sync_handler(gst_pipeline_get_bus (GST_PIPELINE (m_gst_pipeline)), NULL, NULL, NULL);
				// unref sink
				GstElement *sink;
				g_object_get (G_OBJECT (m_gst_pipeline), "audio-sink", &sink, NULL);
				if(sink) gst_object_unref(sink);

				// stoppen
				gst_element_set_state(m_gst_pipeline, GST_STATE_NULL);
				//bin unref
				gst_object_unref(GST_OBJECT(m_gst_pipeline));
				m_gst_pipeline=NULL;
			}

			if(msg.m_type==Message::eof)
			{
				msg_main.send(Message(Message::sendstatus, "EOF"));
				myDebug(LOG_INFO,ROUTINE_NAME,"EOF playing");
			}
			else if(msg.m_type==Message::error)
			{
				msg_main.send(Message(Message::senderror, msg.m_str0));
				myDebug(LOG_ERR,ROUTINE_NAME,"%s", msg.m_str0);
			}
			else if(msg.m_type==Message::nextplay)
			{
				msg_main.send(Message(Message::sendstatus, "NEXTPLAY"));
				myDebug(LOG_INFO,ROUTINE_NAME,"next playing");
			}
			else
			{
				msg_main.send(Message(Message::sendstatus, "STOPPED"));
				myDebug(LOG_INFO,ROUTINE_NAME,"Stop playing");
			}
			quit(0);
			break;
		case Message::pause:
			if(m_gst_pipeline)
			{
				GstState currentState;
				gst_element_get_state(GST_ELEMENT(m_gst_pipeline), &currentState, 0, 0);
				if(currentState==GST_STATE_PAUSED)
				{
					myDebug(LOG_INFO,ROUTINE_NAME,"stop Pause");
					gst_element_set_state(GST_ELEMENT(m_gst_pipeline), GST_STATE_PLAYING);
				}
				else
				{
					myDebug(LOG_INFO,ROUTINE_NAME,"start Pause");
					gst_element_set_state(GST_ELEMENT(m_gst_pipeline), GST_STATE_PAUSED);
				}
			}
			break;
		case Message::seek:
			if(m_gst_pipeline)
			{
				GstState currentState, pending;
				int toSec = atoi(msg.m_str0);
				//gst_element_set_state(GST_ELEMENT(m_gst_pipeline), GST_STATE_PAUSED);
				
				gst_element_get_state(m_gst_pipeline, &currentState, 0, 0);
				//gst_element_get_state(m_gst_pipeline, &currentState, &pending, 3LL * GST_SECOND);
			
				//if (currentState == GST_STATE_PLAYING && pending == GST_STATE_PAUSED)
				if (currentState == GST_STATE_PLAYING)//Spulen nur bei Play und pause
				{
					int currPos = currentPosition(m_gst_pipeline);
					if(currPos>0 && duration>0)
					{
						int val =  currPos + toSec;
						if(val>0 && val<duration)
						{
							myDebug(LOG_INFO,ROUTINE_NAME,"seek=%d currpos=%d newpos=%d",toSec,currPos,val);
							GstClockTime sec = (GstClockTime)(val * GST_SECOND);
							gst_element_seek(m_gst_pipeline, 1.0, GST_FORMAT_TIME, (GstSeekFlags)(GST_SEEK_FLAG_FLUSH | GST_SEEK_FLAG_KEY_UNIT),GST_SEEK_TYPE_SET, sec, GST_SEEK_TYPE_NONE, GST_CLOCK_TIME_NONE);
						}
					}
					//gst_element_set_state(GST_ELEMENT(m_gst_pipeline), GST_STATE_PLAYING);
				}
				else
				{
					myDebug(LOG_ERR,ROUTINE_NAME,"pause");
				}

				//if(toSec>0)			msg_main.send(Message(Message::sendstatus, "SEEKFF"));
				//else if(toSec<0)	msg_main.send(Message(Message::sendstatus, "SEEKREV"));
			}
			break;
		case Message::mute:
			setMute();
			break;
		case Message::volume:
			setVolume(msg.m_value);
			break;
		case Message::equalizer:
			if(m_gst_pipeline)
			{
				startEqualizer=set_Equalizer(msg.m_str0);
				if(startEqualizer)
					set_Frequenz();
			}
			break;
		case Message::sendstatus:
			sendEvent(0,msg.m_str0);
			break;
		case Message::senderror:
			sendEvent(1,msg.m_str0);
			break;
		case Message::sendtime:
			sendEvent(2,msg.m_str0);
			break;
		case Message::sendtitle:
			sendEvent(3,msg.m_str0);
			break;
		case Message::sendartist:
			sendEvent(4,msg.m_str0);
			break;
		case Message::sendcover:
			sendEvent(5,msg.m_str0);
			break;
		case Message::mutechanged:
			sendEvent(6,msg.m_str0);
			break;
		case Message::volumechanged:
			sendEvent(7,msg.m_str0);
			break;
		case Message::sendalbum:
			sendEvent(8,msg.m_str0);
			break;
		case Message::sendgenre:
			sendEvent(9,msg.m_str0);
			break;
		case Message::sendbitrate:
			sendEvent(10,msg.m_str0);
			break;
		case Message::quit:
			myDebug(LOG_INFO, ROUTINE_NAME,"thread ... quit");
			quit(0);
			break;
		default:
			printf("gstPoll unhandled Message %d\n", msg.m_type);
	}
}

void Cplayer::sendEvent(int what, const char *str)
{
	if (statusevent != Py_None) {
		ePyObject args = PyTuple_New(2);
		PyTuple_SET_ITEM(args, 0, PyLong_FromLong(what));
		PyTuple_SET_ITEM(args, 1, PyUnicode_FromString(str));
		ePython::call(statusevent, args);
		Py_DECREF(args);
	}
}

void Cplayer::nextPlay()
{
	if(m_gst_pipeline != NULL || threadrunning)
		msg_thread.send(Message(Message::nextplay));
	else
		sendEvent(0,"NEXTPLAY");
}

int Cplayer::startPlay(const char *file, const char* hw)
{
	if(m_gst_pipeline != NULL || threadrunning)
	{
		//myDebug(LOG_INFO, ROUTINE_NAME,"running please wait");
		return 1;
	}

	msg_thread.send(Message(Message::play, file, hw));
	run();
	threadrunning=true;
	return 0;
}

int Cplayer::startPlayNoAudio(const char *file, int inLoop)
{
	if(m_gst_pipeline != NULL || threadrunning)
	{
		//myDebug(LOG_INFO, ROUTINE_NAME,"running please wait");
		return 1;
	}
	
	msg_thread.send(Message(Message::play_noaudio,file,"",inLoop));
	run();
	threadrunning=true;
	return 0;
}

void Cplayer::stopPlay()
{
	if(threadrunning || m_gst_pipeline != NULL)
		msg_thread.send(Message(Message::stop));
}

void Cplayer::pausePlay()
{
	msg_thread.send(Message(Message::pause));
}

void Cplayer::seekPlay(const char *val)
{
	msg_thread.send(Message(Message::seek,val));
}

void Cplayer::Mute()
{
	
	if(m_gst_pipeline != NULL || threadrunning)
		msg_thread.send(Message(Message::mute));
	else
	{
		if(currMuted)
		{
			currMuted=false;
			sendEvent(6,"0");
		}
		else
		{
			currMuted=true;
			sendEvent(6,"1");
		}

	}
}

void Cplayer::Volume(int val)
{
	if(m_gst_pipeline != NULL || threadrunning)
		msg_thread.send(Message(Message::volume,"","",val));
	else
	{
		currVolume += val;
		if(currVolume>100)
			currVolume=100;

		sendEvent(7,std::to_string(currVolume).c_str());
	}
}

void Cplayer::setEqualizer(const char *val)
{
	msg_thread.send(Message(Message::equalizer,val));
}

//------------------------------------------------------------------------------------
extern "C" {

struct CplayerPy
{
	PyObject_HEAD
	Cplayer *bc;
};

static PyObject *getStatus(CplayerPy *self)
{
	return 0;
	//return self->bc->status.get();
}

static PyObject *Play(CplayerPy *self, PyObject *args)
{
	const char *file;
	const char *hw;
	if (PyTuple_Size(args) == 2 && PyArg_ParseTuple(args, "ss",&file,&hw))
		return PyLong_FromLong(self->bc->startPlay(file,hw));
	return NULL;
}

static PyObject *PlayNoAudio(CplayerPy *self, PyObject *args)
{
	const char *file;
	int isLoop=0;
	if (PyTuple_Size(args) == 2 && PyArg_ParseTuple(args, "si",&file,&isLoop))
		return PyLong_FromLong(self->bc->startPlayNoAudio(file,isLoop));
	return NULL;
}

static PyObject *stopPlay(CplayerPy *self)
{
	self->bc->stopPlay();
	Py_RETURN_NONE;
}

static PyObject *pausePlay(CplayerPy *self)
{
	self->bc->pausePlay();
	Py_RETURN_NONE;
}

static PyObject *nextPlay(CplayerPy *self)
{
	self->bc->nextPlay();
	Py_RETURN_NONE;
}

static PyObject *seekPlay(CplayerPy *self, PyObject *args)
{
	char *val;
	if (PyTuple_Size(args) != 1 || !PyArg_ParseTuple(args, "s",&val))
		return NULL;
	self->bc->seekPlay(val);
	Py_RETURN_NONE;
}

static PyObject *setVolume(CplayerPy *self, PyObject *args)
{
	int val;
	if (PyTuple_Size(args) != 1 || !PyArg_ParseTuple(args, "i",&val))
		return NULL;
	self->bc->Volume(val);
	Py_RETURN_NONE;
}

static PyObject *setMute(CplayerPy *self)
{
	self->bc->Mute();
	Py_RETURN_NONE;
}

static PyObject *setEqualizer(CplayerPy *self, PyObject *args)
{
	char *val;
	if (PyTuple_Size(args) != 1 || !PyArg_ParseTuple(args, "s",&val))
		return NULL;
	self->bc->setEqualizer(val);
	Py_RETURN_NONE;
}

static PyObject *getAlsaDevices(PyObject *self)
{
	//static snd_pcm_stream_t stream = SND_PCM_STREAM_PLAYBACK;
	PyObject *list = PyList_New(0);
	
	snd_ctl_t *handle;
	int card, err, dev, idx;
	snd_ctl_card_info_t *info;
	snd_pcm_info_t *pcminfo;
	snd_ctl_card_info_alloca(&info);
	snd_pcm_info_alloca(&pcminfo);
	
	card = -1;
	if (snd_card_next(&card) < 0 || card < 0)
	{
		myDebug(LOG_ERR, ROUTINE_NAME, "no soundcards found...");
		return list;
	}
	//myDebug(LOG_INFO, ROUTINE_NAME, "List of %s Hardware Devices", snd_pcm_stream_name(SND_PCM_STREAM_PLAYBACK));
	while(card >= 0)
	{
		char name[32];
		char listname[32];
		sprintf(name, "hw:%d", card);
		if ((err = snd_ctl_open(&handle, name, 0)) < 0) {
			myDebug(LOG_ERR, ROUTINE_NAME, "control open (%i): %s", card, snd_strerror(err));
			goto next_card;
		}
		if ((err = snd_ctl_card_info(handle, info)) < 0) {
			myDebug(LOG_ERR, ROUTINE_NAME, "control hardware info (%i): %s", card, snd_strerror(err));
			snd_ctl_close(handle);
			goto next_card;
		}
		dev = -1;
		
		while (1)
		{
			//unsigned int count;
			if (snd_ctl_pcm_next_device(handle, &dev)<0)
				printf("snd_ctl_pcm_next_device");
			if (dev < 0)
				break;
			snd_pcm_info_set_device(pcminfo, dev);
			snd_pcm_info_set_subdevice(pcminfo, 0);
			snd_pcm_info_set_stream(pcminfo, SND_PCM_STREAM_PLAYBACK);
			if ((err = snd_ctl_pcm_info(handle, pcminfo)) < 0)
			{
				if (err != -ENOENT)
					myDebug(LOG_ERR, ROUTINE_NAME,"control digital audio info (%i): %s", card, snd_strerror(err));
				continue;
			}
			
			/*printf("card %i: %s [%s], device %i: %s [%s]\n",
				card, snd_ctl_card_info_get_id(info), snd_ctl_card_info_get_name(info),
				dev,
				snd_pcm_info_get_id(pcminfo),
				snd_pcm_info_get_name(pcminfo));*/
				
			sprintf(listname, "hw:%d,%d", card, dev);
				
			PyObject *Tuple = PyTuple_New(4);
			PyTuple_SET_ITEM(Tuple, 0, PyUnicode_FromString(listname));
			PyTuple_SET_ITEM(Tuple, 1, PyUnicode_FromString(snd_ctl_card_info_get_name(info)));
			PyTuple_SET_ITEM(Tuple, 2, PyUnicode_FromString(snd_pcm_info_get_id(pcminfo)));
			PyTuple_SET_ITEM(Tuple, 3, PyLong_FromLong(1));
			PyList_Append (list, Tuple);
			Py_DECREF(Tuple);
		}
		snd_ctl_close(handle);
	
	next_card:
		if(snd_card_next(&card) < 0)
		{
			break;
		}
	}
	
	
	void **hints, **n;
	char *name, *descr, *io, *descr1;
	std::string mydesc, myname;
	if (snd_device_name_hint(-1, "pcm", &hints) < 0)
		return list;
	n = hints;
	while (*n != NULL)
	{
		name = snd_device_name_get_hint(*n, "NAME");
		descr = snd_device_name_get_hint(*n, "DESC");
		io = snd_device_name_get_hint(*n, "IOID");
		if (io != NULL && strcmp(io, "Output") != 0)
			goto __end;
			
		//printf("name='%s'\n", name);
		mydesc="";
		myname=name;
		if((descr1 = descr) != NULL)
		{
			while (*descr1)
			{
				if (*descr1 == '\n')
					break;
				else
					mydesc += *descr1;
				descr1++;
			}
		}
		if(myname.length()>0 && myname!="null" && mydesc.length()>0)
		{
			std::size_t found = myname.find("CARD=");
			if(found==std::string::npos)
			{
				//printf("name='%s'\n", myname.c_str());
				//printf("  desc='%s'\n", mydesc.c_str());
				PyObject *Tuple = PyTuple_New(4);
				PyTuple_SET_ITEM(Tuple, 0, PyUnicode_FromString(myname.c_str()));
				PyTuple_SET_ITEM(Tuple, 1, PyUnicode_FromString(mydesc.c_str()));
				PyTuple_SET_ITEM(Tuple, 2, PyUnicode_FromString(mydesc.c_str()));
				PyTuple_SET_ITEM(Tuple, 3, PyLong_FromLong(0));
				PyList_Append (list, Tuple);
				Py_DECREF(Tuple);
			}
		}
	__end:
		if (name != NULL)
			free(name);
		if (descr != NULL)
			free(descr);
		if (io != NULL)
			free(io);
		n++;
	}
	snd_device_name_free_hint(hints);
	return list;
}

static PyMethodDef CplayerPy_methods[] = {
	{"start", (PyCFunction)Play, METH_VARARGS},
	{"start_noaudio", (PyCFunction)PlayNoAudio, METH_VARARGS},
	{"stop", (PyCFunction)stopPlay, METH_NOARGS},
	{"pause", (PyCFunction)pausePlay, METH_NOARGS},
	{"nextplay", (PyCFunction)nextPlay, METH_NOARGS},
	{"seek", (PyCFunction)seekPlay, METH_VARARGS},
	{"setEqualizer", (PyCFunction)setEqualizer, METH_VARARGS},
	{"setMute", (PyCFunction)setMute, METH_NOARGS},
	{"setVolume", (PyCFunction)setVolume, METH_VARARGS},
	{"getAlsaDevices", (PyCFunction)getAlsaDevices, METH_NOARGS,""},
	{NULL, NULL}
};

static PyObject *CplayerPy_new(PyTypeObject *type, PyObject *args, PyObject *kwds)
{
	CplayerPy *self = (CplayerPy *)type->tp_alloc(type, 0);
	
	int vol=80;
	int mute=0;
	if(PyTuple_Size(args) == 2)
		PyArg_ParseTuple(args, "ii",&vol,&mute);

	myDebug(LOG_INFO, ROUTINE_NAME,"vol=%d mute=%d",vol,mute);
	self->bc = new Cplayer(vol,bool(mute));
	return (PyObject *)self;
}

static PyObject *CplayerPy_get_callback(CplayerPy *self, void *closure)
{
	Py_INCREF(self->bc->statusevent);
	return self->bc->statusevent;
}

static int CplayerPy_set_callback(CplayerPy *self, PyObject *func, void *closure)
{
	Py_DECREF(self->bc->statusevent);
	if (!(func == Py_None || PyCallable_Check(func))) {
		PyErr_SetString(PyExc_TypeError, "you can only assign a callable function/method to callback or None");
		return -1;
	}
	self->bc->statusevent = func;
	Py_INCREF(self->bc->statusevent);
	return 0;
}

static PyGetSetDef CplayerPy_getseters[] = {
	{(char*)"callback", (getter)CplayerPy_get_callback, (setter)CplayerPy_set_callback, (char*)"gets/sets the python callback function", NULL},
	{NULL} /* Sentinel */
};

static int CplayerPy_traverse(CplayerPy *self, visitproc visit, void *arg)
{
	if (self->bc->statusevent != Py_None)
		Py_VISIT((PyObject*)self->bc->statusevent);
	return 0;
}

static int CplayerPy_clear(CplayerPy *self)
{
	PyObject *obj = (PyObject*)self->bc->statusevent;
	Py_CLEAR(obj);
	self->bc->statusevent = obj;
	delete self->bc;
	return 0;
}

static void CplayerPy_dealloc(CplayerPy* self)
{
	CplayerPy_clear(self);
	Py_TYPE(self)->tp_free((PyObject*)self);
}

static PyTypeObject CplayerPyType = {
	PyVarObject_HEAD_INIT(NULL, 0)
	.tp_name = "libgeminiplayer.Cplayer",
	.tp_basicsize = sizeof(CplayerPy),
	.tp_itemsize = 0,
	.tp_dealloc = (destructor)CplayerPy_dealloc,
	.tp_flags = Py_TPFLAGS_DEFAULT | Py_TPFLAGS_HAVE_GC,
	.tp_doc = "Cplayer objects",
	.tp_traverse = (traverseproc)CplayerPy_traverse,
	.tp_clear = (inquiry)CplayerPy_clear,
	.tp_methods = CplayerPy_methods,
	.tp_getset = CplayerPy_getseters,
	.tp_new = CplayerPy_new,
};

static PyModuleDef moduledef = {
	PyModuleDef_HEAD_INIT,
	.m_name = "libgeminiplayer",
	.m_doc = "Module that implements player.",
	.m_size = -1,
};

PyMODINIT_FUNC PyInit_libgeminiplayer(void)
{
	if (PyType_Ready(&CplayerPyType) < 0)
		return NULL;

	PyObject *m = PyModule_Create(&moduledef);
	if (m == NULL)
		return NULL;

	Py_XINCREF((PyObject *)&CplayerPyType);
	if (PyModule_AddObject(m, "Cplayer", (PyObject *)&CplayerPyType) < 0) {
		Py_XDECREF((PyObject *)&CplayerPyType);
		Py_DECREF(m);
		return NULL;
	}
	return m;
}
};
