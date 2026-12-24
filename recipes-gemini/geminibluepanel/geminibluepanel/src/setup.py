from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension(
		"gbptools", 
		["gbptools.py"],
		),
	]

setup(
    name = "gbptools",
    ext_modules = cythonize(extensions)
)
