SUMMARY = "Gemini 5 Package Group"
LICENSE = "GPL-2.0-only"

inherit packagegroup

RDEPENDS:${PN} = " \
    geminilocale \
    geminicomm \
    geminibluepanel \
    geminiqbutton \
    geminiaddonmanager \
    geminicamswitch \
    geminiwidgets \
    geminifilebrowser \
    libgeminiplayer \
    gemininetcast \
    geminihwmanager \
"
