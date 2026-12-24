from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension(
		"gaddontools", 
		["gaddontools.py"],
		),
	]

setup(
    name = "gaddontools",
    ext_modules = cythonize(extensions)
)
