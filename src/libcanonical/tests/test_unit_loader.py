import os
from typing import Any

import pytest

from libcanonical.utils import loader


def test_import_module():
    m = loader.import_module('os')
    assert m == os


def test_import_module_raises_importerror():
    with pytest.raises(ImportError):
        loader.import_module('doesnotexist')


def test_import_module_suppress_importerror():
    try:
        loader.import_module('doesnotexist', fail_silent=True)
    except ImportError:
        pytest.fail()


@pytest.mark.parametrize('name,cls', [('int', int), ('str', str)])
def test_import_builtin(name: str, cls: type):
    assert loader.import_builtin(name) == cls


def test_import_builtin_raises_importerror():
    with pytest.raises(ImportError):
        loader.import_builtin('doesnotexist')


def test_import_builtin_suppress_importerror():
    try:
        loader.import_builtin('doesnotexist', fail_silent=True)
    except ImportError:
        pytest.fail()


def test_import_symbol_module():
    assert loader.import_symbol('os') == os


@pytest.mark.parametrize('name,cls', [('os', os), ('os.path', os.path), ('os.path.exists', os.path.exists)])
def test_import_namespaced_symbol(name: str, cls: Any):
    assert loader.import_symbol(name) == cls


@pytest.mark.parametrize('name', ['doesnotexist', 'os.doesnotexist', 'doesnotexist.doesnotexist'])
def test_import_symbol_raises_importerror(name: str):
    with pytest.raises(ImportError):
        loader.import_symbol(name)


@pytest.mark.parametrize('name', ['doesnotexist', 'os.doesnotexist', 'doesnotexist.doesnotexist'])
def test_import_symbol_suppress_importerror(name: str):
    try:
        loader.import_symbol(name, fail_silent=True)
    except ImportError:
        pytest.fail()