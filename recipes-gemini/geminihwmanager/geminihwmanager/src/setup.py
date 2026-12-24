from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension(
		"gHWtools", 
		["gHWtools.py"],
		),
	]

setup(
    name = "gHWtools",
    ext_modules = cythonize(extensions)
)
