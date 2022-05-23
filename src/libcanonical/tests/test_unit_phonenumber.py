import pydantic
import pytest

from libcanonical.types import Phonenumber


ADAPTER = pydantic.TypeAdapter(Phonenumber)

SCHEMA = ADAPTER.json_schema()

VALID_INPUT = '+31612345678'

VALID_INPUTS: list[str] = [
    '+31612345678',
    '+31750123456'
]

INVALID_INPUTS: list[str] = [
    '0612345678',
    '0570123456'
    '+31612345678912341234',
]


@pytest.mark.parametrize("v", VALID_INPUTS)
def test_valid_inputs(v: str):
    ADAPTER.validate_python(v)


@pytest.mark.parametrize("v", INVALID_INPUTS)
def test_invalid_inputs(v: str):
    with pytest.raises(pydantic.ValidationError):
        ADAPTER.validate_python(v)