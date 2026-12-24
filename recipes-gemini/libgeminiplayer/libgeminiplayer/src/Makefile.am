lib_LTLIBRARIES = libgeminiplayer.la

libgeminiplayer_la_LIBADD = @ENIGMA2_LIBS@ @GSTREAMER_LIBS@
libgeminiplayer_la_SOURCES = player.cpp

install:
	$(INSTALL) -d $(DESTDIR)/usr/lib/enigma2/python/Plugins/GP5/lib
	$(INSTALL) .libs/libgeminiplayer.so $(DESTDIR)/usr/lib/enigma2/python/Plugins/GP5/lib
	$(INSTALL) -d $(DESTDIR)/usr/share/enigma2
	$(INSTALL) gp4fire.mp4 $(DESTDIR)/usr/share/enigma2
	$(INSTALL) gp4radio.mvi $(DESTDIR)/usr/share/enigma2
