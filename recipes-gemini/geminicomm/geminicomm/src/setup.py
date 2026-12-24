from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [Extension("gcommtools", ["gcommtools.py"])]

setup(
    name = "gcommtools",
    ext_modules = cythonize(extensions),
)
