from distutils.core import setup
from distutils.extension import Extension
from Cython.Build import cythonize

extensions = [Extension("gwidgetstools", ["gwidgetstools.py"])]

setup(
    name = "gwidgetstools",
    ext_modules = cythonize(extensions),
)
