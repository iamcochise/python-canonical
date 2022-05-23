import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import DomainName


def test_validate_valid_domains():
    domain = DomainName.validate('Example.COM')
    assert isinstance(domain, DomainName)
    assert domain == 'example.com'

    with_underscore_and_hyphen = DomainName.validate('_dmarc.Sub-1.Example.COM')
    assert with_underscore_and_hyphen == '_dmarc.sub-1.example.com'

    single_label = DomainName.validate('localhost')
    assert single_label == 'localhost'

    max_label = DomainName.validate(f"{'a' * 63}.com")
    assert len(max_label[0]) == 63

    max_total = '.'.join(['a' * 63, 'b' * 63, 'c' * 63, 'd' * 61])
    assert len(max_total) == 253
    assert DomainName.validate(max_total) == max_total


@pytest.mark.parametrize('invalid', [123, None, b'example.com', ['example.com']])
def test_validate_non_str_raises_value_error(invalid: str):
    with pytest.raises(ValueError, match='Can not create DomainName from'):
        DomainName.validate(invalid)


def test_validate_empty_string_raises_value_error():
    with pytest.raises(ValueError, match='empty string'):
        DomainName.validate('')


def test_validate_too_long_domain_raises_value_error():
    too_long = '.'.join(['a' * 63, 'b' * 63, 'c' * 63, 'd' * 62])
    assert len(too_long) == 254

    with pytest.raises(ValueError, match='too long'):
        DomainName.validate(too_long)


@pytest.mark.parametrize(
    'invalid',
    ['-example.com', 'example-.com', 'sub.-example.com', 'sub.example-.com']
)
def test_validate_label_hyphen_boundaries(invalid: str):
    with pytest.raises(ValueError, match='hyphen'):
        DomainName.validate(invalid)


@pytest.mark.parametrize(
    'invalid',
    ['ex@mple.com', 'exa mple.com', 'example..com', '.example.com', 'example.com.']
)
def test_validate_invalid_characters_and_empty_labels(invalid: str):
    with pytest.raises(ValueError, match='Invalid characters'):
        DomainName.validate(invalid)


def test_validate_label_too_long():
    with pytest.raises(ValueError, match='at most 63 characters'):
        DomainName.validate(f"{'a' * 64}.com")


def test_getitem_index_and_slice():
    domain = DomainName('sub.example.com')

    assert domain[0] == 'sub'
    assert domain[1] == 'example'
    assert domain[-1] == 'com'

    assert domain[0:2] == 'sub.example'
    assert domain[1:] == 'example.com'
    assert domain[:] == 'sub.example.com'

    with pytest.raises(IndexError):
        _ = domain[10]


def test_pydantic_python_validation():
    adapter = TypeAdapter(DomainName)

    existing = DomainName('example.com')
    validated_instance = adapter.validate_python(existing)
    assert isinstance(validated_instance, DomainName)
    assert validated_instance == existing

    validated_str = adapter.validate_python('Example.COM')
    assert isinstance(validated_str, DomainName)
    assert validated_str == 'example.com'

    with pytest.raises(ValidationError):
        adapter.validate_python('ab')

    with pytest.raises(ValidationError):
        adapter.validate_python('a' * 256)

    with pytest.raises(ValidationError):
        adapter.validate_python('.'.join(['a' * 63, 'b' * 63, 'c' * 63, 'd' * 62]))

    with pytest.raises(ValidationError):
        adapter.validate_python('ex@mple.com')

    with pytest.raises(ValidationError):
        adapter.validate_python(123)


def test_pydantic_json_validation_and_serialization():
    adapter = TypeAdapter(DomainName)

    assert adapter.validate_json('"example.com"') == 'example.com'

    with pytest.raises(ValidationError):
        adapter.validate_json('"ab"')

    with pytest.raises(ValidationError):
        adapter.validate_json('123')

    instance = DomainName('example.com')
    assert adapter.dump_python(instance) == 'example.com'
    assert adapter.dump_json(instance) == b'"example.com"'


def test_pydantic_json_schema():
    schema = TypeAdapter(DomainName).json_schema()

    assert schema['type'] == 'string'
    assert schema['minLength'] == 3
    assert schema['maxLength'] == 255
    assert schema['title'] == 'DomainName'
    assert 'RFC 1035' in schema['description']