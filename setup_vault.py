"""Skrip kompilasi Cython untuk membangun modul biner database.db_vault."""

from Cython.Build import cythonize
from setuptools import Extension, setup

extensions = [
    Extension(
        name="database.db_vault",
        sources=["database/db_vault.pyx"],
    )
]

setup(
    name="db_vault_builder",
    packages=[],
    ext_modules=cythonize(
        extensions,
        compiler_directives={"language_level": "3"},
    ),
)