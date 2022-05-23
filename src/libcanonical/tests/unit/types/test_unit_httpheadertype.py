from typing import Any

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import HTTPHeaderType


class HostHeader(HTTPHeaderType):
    """HTTP Host header type representing a hostname and optional port."""

    openapi_title = 'Host'
    openapi_description = 'The Host request-header field specifies the host and port number of the server.'
    min_length = 1
    max_length = 255

    def __init__(self, value: str):
        host, sep, port_str = value.partition(':')
        self.host = host
        self.port = int(port_str) if sep else None

    @classmethod
    def transform(cls, v: str) -> str:
        """Strip whitespace and normalize the Host header value to lowercase."""
        return v.strip().lower()

    @classmethod
    def validate(cls, v: str) -> str:
        """Validate the Host header hostname and optional port range."""
        if not v or any(ch.isspace() for ch in v) or '/' in v:
            raise ValueError('Invalid Host header value.')
        host, sep, port_str = v.partition(':')
        if not host:
            raise ValueError('Host header must contain a hostname.')
        if sep:
            if not port_str.isdigit():
                raise ValueError('Host header port must be numeric.')
            port = int(port_str)
            if not 1 <= port <= 65535:
                raise ValueError('Host header port must be between 1 and 65535.')
        return v

    def __str__(self) -> str:
        if self.port is not None:
            return f'{self.host}:{self.port}'
        return self.host

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, HostHeader):
            return False
        return (self.host, self.port) == (other.host, other.port)


def test_host_header_parse_and_transform():
    parsed_host = HostHeader.parse('  Example.COM  ')
    assert isinstance(parsed_host, HostHeader)
    assert parsed_host.host == 'example.com'
    assert parsed_host.port is None
    assert str(parsed_host) == 'example.com'
    assert repr(parsed_host) == '<HostHeader: example.com>'

    parsed_with_port = HostHeader.parse('API.Example.COM:8080')
    assert isinstance(parsed_with_port, HostHeader)
    assert parsed_with_port.host == 'api.example.com'
    assert parsed_with_port.port == 8080
    assert str(parsed_with_port) == 'api.example.com:8080'


@pytest.mark.parametrize(
    'invalid',
    [
        '',
        '   ',
        'a' * 256,
        'example.com/path',
        'bad host.com',
        ':8080',
        'example.com:abc',
        'example.com:0',
        'example.com:65536',
        123
    ]
)
def test_host_header_parse_invalid_values(invalid: Any):
    with pytest.raises(ValidationError):
        HostHeader.parse(invalid)


def test_host_header_pydantic_validation_and_serialization():
    adapter = TypeAdapter(HostHeader)

    existing = HostHeader('example.com:8443')
    assert adapter.validate_python(existing) is existing
    assert adapter.validate_python('EXAMPLE.COM:8443') == existing

    assert adapter.dump_python(existing) == 'example.com:8443'
    assert adapter.dump_json(existing) == b'"example.com:8443"'

    assert adapter.validate_json('"example.com:8443"') == 'example.com:8443'
    with pytest.raises(ValidationError):
        adapter.validate_json('""')
    with pytest.raises(ValidationError):
        adapter.validate_json('123')


def test_pydantic_json_schema_with_and_without_openapi_metadata():
    host_schema = TypeAdapter(HostHeader).json_schema()

    assert host_schema['type'] == 'string'
    assert host_schema['title'] == 'Host'
    assert host_schema['description'] == HostHeader.openapi_description
    assert host_schema['minLength'] == 1
    assert host_schema['maxLength'] == 255

    base_schema = TypeAdapter(HTTPHeaderType).json_schema()
    assert base_schema['type'] == 'string'
    assert base_schema['title'] == 'HTTPHeaderType'
    assert 'description' not in base_schema


def test_base_http_header_type_methods():
    assert HTTPHeaderType.transform('Example.COM') == 'Example.COM'
    assert HTTPHeaderType.validate('Example.COM') == 'Example.COM'

    base_instance = HTTPHeaderType()
    with pytest.raises(NotImplementedError):
        str(base_instance)

    with pytest.raises(NotImplementedError):
        repr(base_instance)