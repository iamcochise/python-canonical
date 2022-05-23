import pytest

from libcanonical.utils import encoding


def test_number_to_bytes():
    assert encoding.number_to_bytes(1) == b'\x01'


def test_bytes_to_number():
    assert encoding.bytes_to_number(b'\x01') == 1


@pytest.mark.parametrize('v', [b'AQAB', 'AQAB', b'AQAB=', 'AQAB='])
def test_b64decode(v: str | bytes):
    c = encoding.b64decode(v)
    assert encoding.bytes_to_number(c) == 65537


@pytest.mark.parametrize('v', [b'AQAB', 'AQAB', b'AQAB=', 'AQAB='])
def test_b64decode_int(v: str | bytes):
    c = encoding.b64decode_int(v)
    assert c == 65537


def test_b64encode_int():
    assert encoding.b64encode_int(65537) == b'AQAB'


@pytest.mark.parametrize('v', [b'e30=', 'e30='])
def test_b64decode_json(v: str | bytes):
    assert encoding.b64decode_json(v) == {}


def test_b64encode_json():
    assert encoding.b64encode_json({}) == b'e30'


def test_int():
    assert encoding.b64decode_int(encoding.b64encode_int(65537)) == 65537


def test_json():
    assert encoding.b64decode_json(encoding.b64encode_json({})) == {}