import itertools
import json

import pydantic
import pytest

from libcanonical.types import BCP47


ENCODING: str = 'utf-8'

LANGUAGES: list[str] = [
    'nl',
    'en',
    'fr',
    'de'
]

COUNTRIES: list[str] = [
    'NL',
    'BE',
    'LU',
    'FR'
]

VALID_INPUT_VALUE: str = 'nl-NL'

VALID_LANGUAGE_TAGS: list[str] = [
    f'{l}-{c}' for l, c in itertools.product(LANGUAGES, COUNTRIES)
]


@pytest.mark.parametrize('tag', VALID_LANGUAGE_TAGS)
def test_supported_language_tags(tag: str):
    adapter = pydantic.TypeAdapter(BCP47)
    l, c = str.split(tag, '-')
    v = adapter.validate_python(tag)
    assert v.language == l
    assert v.territory == c


@pytest.mark.parametrize('tag', VALID_LANGUAGE_TAGS)
def test_supported_language_tags_underscored(tag: str):
    adapter = pydantic.TypeAdapter(BCP47)
    l, c = str.split(tag, '-')
    v = adapter.validate_python(str.replace(tag, '-', '_'))
    assert v.language == l
    assert v.territory == c


def test_invalid_tag_raises_validation_error():
    adapter = pydantic.TypeAdapter(BCP47)
    with pytest.raises(pydantic.ValidationError):
        adapter.validate_python('xx-xx')


def test_dump_json():
    adapter = pydantic.TypeAdapter(BCP47)
    v1 = adapter.validate_python(VALID_INPUT_VALUE)
    v2 = adapter.validate_python(json.loads(adapter.dump_json(v1)))
    assert v1 == v2


def test_generate_json_schema():
    adapter = pydantic.TypeAdapter(BCP47)
    adapter.json_schema()