import json

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import Base64URLEncoded


def test_b64decode_with_str_and_bytes():
    assert Base64URLEncoded.b64decode('Zm9v') == b'foo'
    assert Base64URLEncoded.b64decode(b'Zm9v') == b'foo'
    assert Base64URLEncoded.b64decode('-_-_') == b'\xfb\xff\xbf'
    assert Base64URLEncoded.b64decode(b'-_8=') == b'\xfb\xff'


def test_b64encode_with_bytes():
    assert Base64URLEncoded.b64encode(b'foo') == 'Zm9v'
    assert Base64URLEncoded.b64encode(b'\xfb\xff\xbf') == '-_-_'
    assert Base64URLEncoded.b64encode(b'\xfb\xff') == '-_8='


def test_b64encode_with_str():
    assert Base64URLEncoded.b64encode('foo') == 'Zm9v'
    assert Base64URLEncoded.b64encode('?>?') == 'Pz4_'

    encoded_utf8 = Base64URLEncoded.b64encode('café')
    assert Base64URLEncoded.b64decode(encoded_utf8) == 'café'.encode('utf-8')


@pytest.mark.parametrize('invalid', ['a', 'abcde', 'Zm9vY', b'a', b'Zm9vY'])
def test_b64decode_invalid_base64_input(invalid: str | bytes):
    with pytest.raises(ValueError):
        Base64URLEncoded.b64decode(invalid)


def test_inherited_constructors_and_methods():
    from_b64 = Base64URLEncoded.fromb64('Zm9v')
    assert isinstance(from_b64, Base64URLEncoded)
    assert bytes(from_b64) == b'foo'

    from_str = Base64URLEncoded.fromstring('foo')
    assert isinstance(from_str, Base64URLEncoded)
    assert from_str == from_b64

    from_dict = Base64URLEncoded.fromdict({'key': 'value'})
    assert isinstance(from_dict, Base64URLEncoded)
    assert json.loads(bytes(from_dict).decode('utf-8')) == {'key': 'value'}

    from_int = Base64URLEncoded.fromint(42)
    assert isinstance(from_int, Base64URLEncoded)
    assert int(from_int) == 42

    assert Base64URLEncoded.validate(from_b64) is from_b64
    assert Base64URLEncoded(b'').is_empty() is True
    assert from_b64.is_empty() is False
    assert Base64URLEncoded.fromb64(from_b64.urlencode()) == from_b64
    assert str(from_b64) == 'Zm9v'
    assert repr(from_b64) == 'Zm9v'


def test_pydantic_integration():
    adapter = TypeAdapter(Base64URLEncoded)

    instance = Base64URLEncoded(b'foo')
    assert adapter.validate_python(instance) == instance
    assert adapter.validate_python('Zm9v') == instance
    assert int(adapter.validate_python(42)) == 42
    assert adapter.validate_json('"Zm9v"') == instance

    assert adapter.dump_python(instance) == 'Zm9v'
    assert adapter.dump_json(instance) == b'"Zm9v"'

    schema = adapter.json_schema()
    assert schema['type'] == 'string'
    assert schema['description'] == Base64URLEncoded.description
    assert schema['title'] == Base64URLEncoded.type_name

    with pytest.raises(ValidationError):
        adapter.validate_python(['invalid'])