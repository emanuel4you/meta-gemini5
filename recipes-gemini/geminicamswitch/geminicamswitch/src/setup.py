from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension(
		"gscamtools", 
		["gscamtools.py"],
		),
	]

setup(
    name = "gscamtools",
    ext_modules = cythonize(extensions)
)
