import json
from typing import Any

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import Base64


def test_b64decode_with_str_and_bytes():
    assert Base64.b64decode('Zm9v') == b'foo'
    assert Base64.b64decode(b'Zm9v') == b'foo'


def test_b64encode_with_str_and_bytes():
    assert Base64.b64encode(b'foo') == 'Zm9v'
    assert Base64.b64encode('foo') == 'Zm9v'


def test_fromint_and_int_conversion():
    value = Base64.fromint(42)
    assert isinstance(value, Base64)
    assert int(value) == 42

    zero = Base64.fromint(0)
    assert isinstance(zero, Base64)
    assert int(zero) == 0


def test_fromb64_with_str_and_bytes():
    from_str = Base64.fromb64('Zm9v')
    from_bytes = Base64.fromb64(b'Zm9v')

    assert isinstance(from_str, Base64)
    assert isinstance(from_bytes, Base64)
    assert from_str == Base64(b'foo')
    assert from_bytes == Base64(b'foo')


def test_fromdict():
    payload: dict[str, Any] = {'key': 'value', 'count': 3}
    value = Base64.fromdict(payload)

    assert isinstance(value, Base64)
    assert json.loads(bytes(value).decode('utf-8')) == payload


def test_fromstring():
    value = Base64.fromstring('hello')

    assert isinstance(value, Base64)
    assert bytes(value) == b'hello'


def test_validate():
    value = Base64(b'foo')
    assert Base64.validate(value) is value


def test_is_empty():
    assert Base64(b'').is_empty() is True
    assert Base64(b'foo').is_empty() is False


def test_urlencode():
    value = Base64(b'foo')
    encoded = value.urlencode()

    assert Base64.fromb64(encoded) == value


def test_str_and_repr():
    value = Base64(b'foo')

    assert str(value) == 'Zm9v'
    assert repr(value) == 'Zm9v'


def test_pydantic_python_validation_paths():
    adapter = TypeAdapter(Base64)

    existing = Base64(b'foo')
    validated_instance = adapter.validate_python(existing)
    assert isinstance(validated_instance, Base64)
    assert validated_instance == existing

    validated_str = adapter.validate_python('Zm9v')
    assert isinstance(validated_str, Base64)
    assert validated_str == existing

    validated_int = adapter.validate_python(12345)
    assert isinstance(validated_int, Base64)
    assert int(validated_int) == 12345

    with pytest.raises(ValidationError):
        adapter.validate_python(['invalid'])


def test_pydantic_json_validation_and_serialization():
    adapter = TypeAdapter(Base64)

    validated = adapter.validate_json('"Zm9v"')
    assert isinstance(validated, Base64)
    assert validated == Base64(b'foo')

    assert adapter.dump_python(validated) == 'Zm9v'
    assert adapter.dump_json(validated) == b'"Zm9v"'


def test_pydantic_length_constraints():
    class BoundedBase64(Base64):
        min_length = 2
        max_length = 4

    adapter = TypeAdapter(BoundedBase64)

    valid = adapter.validate_python('Zm9v')
    assert isinstance(valid, BoundedBase64)
    assert valid == BoundedBase64(b'foo')

    with pytest.raises(ValidationError):
        adapter.validate_python(BoundedBase64(b'a'))

    with pytest.raises(ValidationError):
        adapter.validate_python(Base64.b64encode(b'abcde'))


def test_pydantic_json_schema_with_metadata():
    schema = TypeAdapter(Base64).json_schema()

    assert schema['type'] == 'string'
    assert schema['description'] == Base64.description
    assert schema['title'] == Base64.type_name


def test_pydantic_json_schema_without_metadata():
    class BareBase64(Base64):
        description = None
        type_name = None

    schema = TypeAdapter(BareBase64).json_schema()

    assert schema['type'] == 'string'
    assert 'description' not in schema
    assert 'title' not in schema