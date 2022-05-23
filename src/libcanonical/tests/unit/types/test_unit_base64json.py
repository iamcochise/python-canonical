import json
from typing import Any

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import Base64JSON
from libcanonical.types import Base64URLEncoded
from libcanonical.utils.encoding import b64encode_json


def test_serialize_empty_dict():
    assert Base64JSON.serialize({}) == 'e30'
    assert Base64JSON.serialize(Base64JSON()) == 'e30'


def test_serialize_non_empty_dict():
    payload: dict[str, Any] = {'key': 'value', 'count': 3}
    expected = b64encode_json(payload, encoder=str)

    assert Base64JSON.serialize(payload) == expected
    assert Base64JSON.serialize(Base64JSON(payload)) == expected


def test_pydantic_json_schema():
    schema = TypeAdapter(Base64JSON).json_schema()

    assert schema == {'type': 'string'}


def test_pydantic_serialization():
    adapter = TypeAdapter(Base64JSON)

    empty = Base64JSON()
    assert adapter.dump_python(empty) == 'e30'
    assert adapter.dump_json(empty) == b'"e30"'

    payload = Base64JSON({'key': 'value'})
    expected = b64encode_json({'key': 'value'}, encoder=str)
    assert adapter.dump_python(payload) == expected
    assert adapter.dump_json(payload) == b'"' + expected.encode() + b'"'


def test_pydantic_python_validation():
    adapter = TypeAdapter(Base64JSON)
    payload = {'key': 'value'}
    encoded = b64encode_json(payload, encoder=str)

    result = adapter.validate_python(encoded)
    assert isinstance(result, Base64JSON)
    assert result == payload

    with pytest.raises(ValidationError):
        adapter.validate_python('a')

    with pytest.raises(ValidationError):
        adapter.validate_python(123)


def test_pydantic_json_validation():
    adapter = TypeAdapter(Base64JSON)
    encoded = b64encode_json({'key': 'value'}).decode('utf-8')

    result = adapter.validate_json(f'"{encoded}"')
    assert result == encoded

    with pytest.raises(ValidationError):
        adapter.validate_json('123')


@pytest.mark.parametrize('invalid', ['a', 'abcde', 'Zm9vY', b'a', b'Zm9vY'])
def test_pydantic_invalid_base64_input(invalid: str | bytes):
    adapter = TypeAdapter(Base64JSON)

    with pytest.raises(ValidationError):
        adapter.validate_python(invalid)


@pytest.mark.parametrize('invalid', ['a', 'abcde', 'Zm9vY', b'a', b'Zm9vY'])
def test_pydantic_invalid_base64_input_json(invalid: str | bytes):
    adapter = TypeAdapter(Base64JSON)

    with pytest.raises(ValidationError):
        adapter.validate_json(invalid)


def test_pydantic_python_validation_urlencoded():
    adapter = TypeAdapter(Base64JSON)
    payload = {'key': '?>?>?>'}
    encoded = Base64URLEncoded.b64encode(json.dumps(payload))

    assert '-' in encoded and '_' in encoded

    result_str = adapter.validate_python(encoded)
    assert isinstance(result_str, Base64JSON)
    assert result_str == payload

    result_bytes = adapter.validate_python(encoded)
    assert isinstance(result_bytes, Base64JSON)
    assert result_bytes == payload