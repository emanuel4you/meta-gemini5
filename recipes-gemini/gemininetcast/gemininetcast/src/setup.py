from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension("netcastepg", ["netcastepg.py"],),
	Extension("netcasttools", ["netcasttools.py"],),
	Extension("netcasthoster", ["netcasthoster.py"],),
	Extension("netcastupnp", ["netcastupnp.py"],)
	]
	

setup(
    name = "netcast",
    ext_modules = cythonize(extensions)
)
