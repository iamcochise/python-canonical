from typing import Any

import pydantic
import pytest

from libcanonical.types import DigestSHA256 as Type


VALID_INPUTS: list[Any] = [
    Type(bytes.fromhex('c0535e4be2b79ffd93291305436bf889314e4a3faec05ecffcbb7df31ad9e51a')),
    'wFNeS+K3n/2TKRMFQ2v4iTFOSj+uwF7P/Lt98xrZ5Ro='
]

INVALID_INPUTS: list[Any] = [b'']

SCHEMA = Type.adapter.json_schema()


@pytest.mark.parametrize('v', VALID_INPUTS)
def test_valid_inputs(v: Any):
    c = Type.adapter.validate_python(v)
    assert isinstance(c, Type)


@pytest.mark.parametrize('v', INVALID_INPUTS)
def test_invalid_inputs(v: Any):
    with pytest.raises(pydantic.ValidationError):
        Type.adapter.validate_python(v)


@pytest.mark.parametrize('v', VALID_INPUTS)
def test_hash_value_equals(v: Any):
    o = Type.adapter.validate_python(v)
    h = Type.hasher()
    h.update(b'Hello world!')
    assert h.digest() == bytes(o) # type: ignore