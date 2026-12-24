from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [Extension("gcommandertools", ["gcommandertools.py"])]

setup(
    name = "gcommandertools",
    ext_modules = cythonize(extensions),
)
