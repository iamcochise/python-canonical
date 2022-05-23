import datetime
from typing import Any

import pydantic
import pytest

from libcanonical.types import UnixTimestamp as Type


SCHEMA = Type.adapter.json_schema()

VALID_INPUTS: list[Any] = [0]

INVALID_INPUTS: list[Any] = [b'AQAB=']

DUMP_RESULTS: list[Any] = [
    (Type(1970, 1, 1, tzinfo=datetime.timezone.utc), 0)
]

PARSE_RESULTS: list[Any] = [
    ('0', Type(1970, 1, 1, tzinfo=datetime.timezone.utc)),
    (0, Type(1970, 1, 1, tzinfo=datetime.timezone.utc)),
]


@pytest.mark.parametrize('v', VALID_INPUTS)
def test_valid_inputs(v: Any):
    Type.adapter.validate_python(v)


@pytest.mark.parametrize('v', INVALID_INPUTS)
def test_invalid_inputs(v: Any):
    with pytest.raises(pydantic.ValidationError):
        Type.adapter.validate_python(v)


@pytest.mark.parametrize('i,d', DUMP_RESULTS)
def test_dump_result(i: Type, d: Any):
    v = Type.adapter.dump_python(i)
    assert v == d


@pytest.mark.parametrize('i,p', PARSE_RESULTS)
def test_parse_result(i: Any, p: Type):
    v = Type.adapter.validate_python(i)
    assert v == p