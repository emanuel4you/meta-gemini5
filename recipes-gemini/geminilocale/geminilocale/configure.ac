AC_INIT(geminilocale, 0.1)
AM_INIT_AUTOMAKE(geminilocale, 0.1)

AM_PATH_PYTHON

AC_PATH_PROG(MSGFMT, msgfmt)
AS_IF([test -z "$MSGFMT"],[AC_MSG_ERROR([Could not find msgfmt])])

AC_OUTPUT([

Makefile
po/Makefile
src/Makefile
meta/Makefile

])
