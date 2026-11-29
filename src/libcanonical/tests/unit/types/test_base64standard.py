import json
from typing import Any

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import StandardBase64


def test_b64decode_with_str_and_bytes():
    assert StandardBase64.b64decode('Zm9v') == b'foo'
    assert StandardBase64.b64decode(b'Zm9v') == b'foo'
    assert StandardBase64.b64decode('+/+/') == b'\xfb\xff\xbf'
    assert StandardBase64.b64decode(b'+/8=') == b'\xfb\xff'


def test_b64encode_with_str_and_bytes():
    assert StandardBase64.b64encode(b'foo') == 'Zm9v'
    assert StandardBase64.b64encode('foo') == 'Zm9v'
    assert StandardBase64.b64encode(b'\xfb\xff\xbf') == '+/+/'
    assert StandardBase64.b64encode(b'\xfb\xff') == '+/8='
    assert StandardBase64.b64encode('?>?') == 'Pz4/'


def test_fromint_and_int_conversion():
    value = StandardBase64.fromint(42)
    assert isinstance(value, StandardBase64)
    assert int(value) == 42

    zero = StandardBase64.fromint(0)
    assert isinstance(zero, StandardBase64)
    assert int(zero) == 0


def test_fromb64_with_str_and_bytes():
    from_str = StandardBase64.fromb64('+/+/')
    from_bytes = StandardBase64.fromb64(b'+/+/')

    assert isinstance(from_str, StandardBase64)
    assert isinstance(from_bytes, StandardBase64)
    assert from_str == StandardBase64(b'\xfb\xff\xbf')
    assert from_bytes == StandardBase64(b'\xfb\xff\xbf')


def test_fromdict():
    payload: dict[str, Any] = {'key': 'value', 'count': 3}
    value = StandardBase64.fromdict(payload)

    assert isinstance(value, StandardBase64)
    assert json.loads(bytes(value).decode('utf-8')) == payload


def test_fromstring():
    value = StandardBase64.fromstring('hello')

    assert isinstance(value, StandardBase64)
    assert bytes(value) == b'hello'


def test_validate():
    value = StandardBase64(b'foo')
    assert StandardBase64.validate(value) is value


def test_is_empty():
    assert StandardBase64(b'').is_empty() is True
    assert StandardBase64(b'foo').is_empty() is False


def test_urlencode():
    value = StandardBase64(b'foo')
    encoded = value.urlencode()

    assert StandardBase64.fromb64(encoded) == value


def test_str_and_repr():
    value = StandardBase64(b'foo')
    assert str(value) == 'Zm9v'
    assert repr(value) == 'Zm9v'

    padded = StandardBase64(b'\xfb\xff')
    assert str(padded) == '+/8='
    assert repr(padded) == '+/8='


def test_pydantic_python_validation_paths():
    adapter = TypeAdapter(StandardBase64)

    existing = StandardBase64(b'\xfb\xff\xbf')
    validated_instance = adapter.validate_python(existing)
    assert isinstance(validated_instance, StandardBase64)
    assert validated_instance == existing

    validated_str = adapter.validate_python('+/+/')
    assert isinstance(validated_str, StandardBase64)
    assert validated_str == existing

    validated_int = adapter.validate_python(12345)
    assert isinstance(validated_int, StandardBase64)
    assert int(validated_int) == 12345

    with pytest.raises(ValidationError):
        adapter.validate_python(['invalid'])


def test_pydantic_json_validation_and_serialization():
    adapter = TypeAdapter(StandardBase64)

    validated = adapter.validate_json('"+/+/"')
    assert isinstance(validated, StandardBase64)
    assert validated == StandardBase64(b'\xfb\xff\xbf')

    assert adapter.dump_python(validated) == '+/+/'
    assert adapter.dump_json(validated) == b'"+/+/"'


def test_pydantic_length_constraints():
    class BoundedStandardBase64(StandardBase64):
        min_length = 2
        max_length = 4

    adapter = TypeAdapter(BoundedStandardBase64)

    valid = adapter.validate_python('Zm9v')
    assert isinstance(valid, BoundedStandardBase64)
    assert valid == BoundedStandardBase64(b'foo')

    with pytest.raises(ValidationError):
        adapter.validate_python(BoundedStandardBase64(b'a'))

    with pytest.raises(ValidationError):
        adapter.validate_python(StandardBase64.b64encode(b'abcde'))


def test_pydantic_json_schema_with_metadata():
    schema = TypeAdapter(StandardBase64).json_schema()

    assert schema['type'] == 'string'
    assert schema['description'] == StandardBase64.description
    assert schema['title'] == StandardBase64.type_name


def test_pydantic_json_schema_without_metadata():
    class BareStandardBase64(StandardBase64):
        description = None
        type_name = None

    schema = TypeAdapter(BareStandardBase64).json_schema()

    assert schema['type'] == 'string'
    assert 'description' not in schema
    assert 'title' not in schema