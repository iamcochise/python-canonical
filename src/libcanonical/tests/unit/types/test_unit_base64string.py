import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import Base64String


def test_b64decode_with_str_and_bytes():
    assert Base64String.b64decode('Zm9v') == b'foo'
    assert Base64String.b64decode(b'Zm9v') == b'foo'


def test_b64encode_with_str_and_bytes():
    assert Base64String.b64encode(b'foo') == 'Zm9v'
    assert Base64String.b64encode('foo') == 'Zm9v'


def test_fromb64_with_str_and_bytes():
    from_str = Base64String.fromb64('Zm9v')
    from_bytes = Base64String.fromb64(b'Zm9v')

    assert isinstance(from_str, Base64String)
    assert isinstance(from_bytes, Base64String)
    assert from_str == Base64String(b'foo')
    assert from_bytes == Base64String(b'foo')


def test_validate():
    value = Base64String(b'foo')
    assert Base64String.validate(value) is value


def test_is_empty():
    assert Base64String(b'').is_empty() is True
    assert Base64String(b'foo').is_empty() is False


def test_urlencode():
    value = Base64String(b'foo')
    encoded = value.urlencode()

    assert Base64String.fromb64(encoded) == value


def test_str_and_repr():
    value = Base64String(b'foo')

    assert str(value) == 'Zm9v'
    assert repr(value) == 'Zm9v'


def test_pydantic_python_validation_paths():
    adapter = TypeAdapter(Base64String)

    existing = Base64String(b'foo')
    validated_instance = adapter.validate_python(existing)
    assert isinstance(validated_instance, Base64String)
    assert validated_instance == existing

    validated_str = adapter.validate_python('Zm9v')
    assert isinstance(validated_str, Base64String)
    assert validated_str == existing

    with pytest.raises(ValidationError):
        adapter.validate_python(123)

    with pytest.raises(ValidationError):
        adapter.validate_python(b'foo')


def test_pydantic_json_validation_and_serialization():
    adapter = TypeAdapter(Base64String)

    validated = adapter.validate_json('"Zm9v"')
    assert isinstance(validated, Base64String)
    assert validated == Base64String(b'foo')

    assert adapter.dump_python(validated) == 'Zm9v'
    assert adapter.dump_json(validated) == b'"Zm9v"'


def test_pydantic_length_constraints():
    BoundedBase64String = type(
        'BoundedBase64String',
        (Base64String,),
        {'min_length': 2, 'max_length': 4}
    )
    adapter = TypeAdapter(BoundedBase64String)

    for raw in (b'ab', b'foo', b'abcd'):
        validated = adapter.validate_python(Base64String.b64encode(raw))
        assert isinstance(validated, BoundedBase64String)
        assert validated == BoundedBase64String(raw)

    with pytest.raises(ValidationError):
        adapter.validate_python(Base64String.b64encode(b'a'))

    with pytest.raises(ValidationError):
        adapter.validate_python(Base64String.b64encode(b'abcde'))


def test_pydantic_json_schema_with_metadata():
    schema = TypeAdapter(Base64String).json_schema()

    assert schema['type'] == 'string'
    assert schema['description'] == Base64String.description
    assert schema['title'] == Base64String.type_name


def test_pydantic_json_schema_without_metadata():
    BareBase64String = type(
        'BareBase64String',
        (Base64String,),
        {'description': None, 'type_name': None}
    )
    schema = TypeAdapter(BareBase64String).json_schema()

    assert schema['type'] == 'string'
    assert 'description' not in schema
    assert 'title' not in schema


@pytest.mark.parametrize('invalid', ['a', 'Zm9vY', b'a', b'Zm9vY'])
def test_invalid_base64_decode_and_fromb64(invalid: str | bytes):
    with pytest.raises(ValueError):
        Base64String.b64decode(invalid)

    with pytest.raises(ValueError):
        Base64String.fromb64(invalid)


@pytest.mark.parametrize('invalid', ['a', 'Zm9vY'])
def test_pydantic_invalid_base64_input(invalid: str):
    adapter = TypeAdapter(Base64String)

    with pytest.raises(ValidationError):
        adapter.validate_python(invalid)

    with pytest.raises(ValidationError):
        adapter.validate_json(f'"{invalid}"')