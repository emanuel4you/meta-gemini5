from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [
	Extension(
		"qbuttontools", 
		["qbuttontools.py"],
		),
	]

setup(
    name = "qbuttontools",
    ext_modules = cythonize(extensions)
)
