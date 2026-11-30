import json
from typing import Any

import pydantic
import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import HTTPSResourceLocator


@pytest.mark.parametrize(
    'url',
    [
        'https://example.com',
        'https://example.com/',
        'https://example.com/path/to/resource',
        'https://api-v1.sub.example.com/jwks.json',
        'https://example.com:8443/api/v1',
        'https://example.com/search?q=test&page=1#section',
        'https://127.0.0.1:8443/health'
    ]
)
def test_type_adapter_valid_https_urls_python_and_json(url: str):
    adapter = TypeAdapter(HTTPSResourceLocator)

    from_py = adapter.validate_python(url)
    assert isinstance(from_py, HTTPSResourceLocator)
    assert str(from_py).startswith(url)
    assert adapter.validate_python(from_py) == from_py

    from_json = adapter.validate_json(json.dumps(url))
    assert isinstance(from_json, HTTPSResourceLocator)
    assert from_json == from_py

    dumped_py = adapter.dump_python(from_py)
    assert isinstance(dumped_py, str)
    assert dumped_py.startswith('https://')

    dumped_json = adapter.dump_json(from_py)
    assert isinstance(dumped_json, bytes)
    assert json.loads(dumped_json) == dumped_py

    assert adapter.validate_python(dumped_py) == from_py
    assert adapter.validate_json(dumped_json) == from_py


@pytest.mark.parametrize(
    'invalid_url',
    [
        '',
        '   ',
        'example.com',
        '//example.com/path',
        '/relative/path',
        'http://example.com',
        'http://example.com/path',
        'HTTP://example.com',
        'ftp://example.com/file',
        'ws://example.com/socket',
        'wss://example.com/socket',
        'file:///etc/passwd',
        'javascript:alert(1)',
        'https://',
        'https:///path',
        'https://exa mple.com',
        'https://example.com:abc',
        'https://example.com:99999'
    ]
)
def test_type_adapter_invalid_urls_raise_validation_error(invalid_url: str):
    adapter = TypeAdapter(HTTPSResourceLocator)

    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_url)

    with pytest.raises(ValidationError):
        adapter.validate_json(json.dumps(invalid_url))


@pytest.mark.parametrize('invalid_value', [None, 123, True, ['https://example.com'], {'url': 'https://example.com'}])
def test_type_adapter_invalid_python_types(invalid_value: Any):
    adapter = TypeAdapter(HTTPSResourceLocator)

    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_value)


@pytest.mark.parametrize('invalid_json', ['null', '123', 'true', '["https://example.com"]', '{}', 'invalid-json'])
def test_type_adapter_invalid_json_types(invalid_json: str):
    adapter = TypeAdapter(HTTPSResourceLocator)

    with pytest.raises(ValidationError):
        adapter.validate_json(invalid_json)


def test_type_adapter_json_schema():
    schema = TypeAdapter(HTTPSResourceLocator).json_schema()

    assert schema['type'] == 'string'


def test_base_model_annotation_required_and_optional():
    ResourceModel = pydantic.create_model('ResourceModel', url=(HTTPSResourceLocator, ...))
    OptionalResourceModel = pydantic.create_model(
        'OptionalResourceModel',
        url=(HTTPSResourceLocator | None, None)
    )

    with pytest.raises(ValidationError):
        ResourceModel()

    with pytest.raises(ValidationError):
        ResourceModel(url='http://example.com/insecure')

    with pytest.raises(ValidationError):
        ResourceModel.model_validate({'url': 'http://example.com/insecure'})

    with pytest.raises(ValidationError):
        ResourceModel.model_validate_json('{"url": "ftp://example.com"}')

    model = ResourceModel(url='https://example.com/path')
    assert isinstance(model.url, HTTPSResourceLocator) # type: ignore
    assert str(model.url) == 'https://example.com/path' # type: ignore
    assert model.model_dump(mode='json') == {'url': 'https://example.com/path'}
    assert json.loads(model.model_dump_json()) == {'url': 'https://example.com/path'}

    from_dict = ResourceModel.model_validate({'url': 'https://example.com/path'})
    from_json = ResourceModel.model_validate_json('{"url": "https://example.com/path"}')
    assert from_dict == model
    assert from_json == model

    opt_empty = OptionalResourceModel()
    assert opt_empty.url is None # type: ignore
    assert opt_empty.model_dump() == {'url': None}

    opt_set = OptionalResourceModel(url='https://example.com/path')
    assert isinstance(opt_set.url, HTTPSResourceLocator) # type: ignore
    assert opt_set.url == model.url # type: ignore

    model_schema = ResourceModel.model_json_schema()
    assert model_schema['properties']['url']['type'] == 'string'