import json
from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import Base64Int
from libcanonical.utils.encoding import b64encode_int


def test_base64_int_module_attribute() -> None:
    """Verify module metadata on Base64Int."""
    assert Base64Int.__module__ == "libcanonical.types"


@pytest.mark.parametrize("number", [1, 255, 65537, 123456789])
def test_base64_int_b64decode_and_b64encode_roundtrip(number: int) -> None:
    """Verify b64decode and b64encode roundtrip integers via bytes, str, and int inputs."""
    encoded_bytes = b64encode_int(number)
    encoded_str = encoded_bytes.decode("ascii")

    from_bytes = Base64Int.b64decode(encoded_bytes)
    assert isinstance(from_bytes, Base64Int)
    assert from_bytes == number

    from_str = Base64Int.b64decode(encoded_str)
    assert isinstance(from_str, Base64Int)
    assert from_str == number

    from_int = Base64Int.b64decode(number)
    assert isinstance(from_int, Base64Int)
    assert from_int == number

    assert Base64Int.b64encode(from_str) == encoded_str


@pytest.mark.parametrize("invalid_value", [
    True,
    False,
    None,
    1.5,
    ["AQ"],
    {"value": 1},
    "@@@not-valid-base64@@@",
    b"@@@not-valid-base64@@@",
    b"\xff\xfe",
    "é",
    "a=b=",
    "a+b-",
    "a",
    b"a"
])
def test_base64_int_b64decode_rejects_invalid_values(invalid_value: Any) -> None:
    """Verify b64decode raises ValueError for booleans, invalid types, and malformed base64."""
    with pytest.raises(ValueError):
        Base64Int.b64decode(invalid_value)


def test_base64_int_python_validation() -> None:
    """Verify Python validation handles existing Base64Int, plain ints, bytes, and str."""
    adapter = TypeAdapter(Base64Int)

    # Existing Base64Int instance hits is_instance_schema shortcut
    existing = Base64Int(65537)
    assert adapter.validate_python(existing) is existing

    from_zero = adapter.validate_python(0)
    assert isinstance(from_zero, Base64Int)
    assert from_zero == 0

    encoded_bytes = b64encode_int(65537)
    encoded_str = encoded_bytes.decode("ascii")

    assert adapter.validate_python(encoded_bytes) == 65537
    assert adapter.validate_python(encoded_str) == 65537

    for bad_input in (True, None, 1.5, "@@@not-valid-base64@@@", "a", b"\xff"):
        with pytest.raises(ValidationError):
            adapter.validate_python(bad_input)


def test_base64_int_json_validation() -> None:
    """Verify JSON validation decodes base64 strings to Base64Int and rejects invalid inputs."""
    class KeyParams(BaseModel):
        exponent: Base64Int

    encoded_str = b64encode_int(65537).decode("ascii")
    model = KeyParams.model_validate_json(json.dumps({"exponent": encoded_str}))

    assert isinstance(model.exponent, Base64Int)
    assert model.exponent == 65537

    for bad_json in ('"@@@not-valid-base64@@@"', '"a"', '"é"', "65537", "true", "null", "[]"):
        with pytest.raises(ValidationError):
            KeyParams.model_validate_json(f'{{"exponent": {bad_json}}}')


def test_base64_int_serialization() -> None:
    """Verify Base64Int serializes to an ASCII base64 string in Python and JSON modes."""
    class KeyParams(BaseModel):
        exponent: Base64Int

    expected_b64 = b64encode_int(65537).decode("ascii")
    model = KeyParams(exponent=Base64Int(65537))

    assert model.model_dump() == {"exponent": expected_b64}
    assert model.model_dump(mode="json") == {"exponent": expected_b64}
    assert model.model_dump_json() == json.dumps({"exponent": expected_b64}, separators=(",", ":"))


def test_base64_int_json_schema() -> None:
    """Verify __get_pydantic_json_schema__ emits a string schema."""
    schema = TypeAdapter(Base64Int).json_schema()
    assert schema == {"type": "string"}


@pytest.mark.parametrize("number", [1, 42, 255, 1024, 65537, 2**64 + 1])
def test_base64_int_valid_values(number: int) -> None:
    """Verify Base64Int validates and roundtrips at least 5 distinct valid values."""
    adapter = TypeAdapter(Base64Int)
    encoded_bytes = b64encode_int(number)
    encoded_str = encoded_bytes.decode("ascii")

    # Validate from int, base64 bytes, base64 str, and JSON string
    from_int = adapter.validate_python(number)
    from_bytes = adapter.validate_python(encoded_bytes)
    from_str = adapter.validate_python(encoded_str)
    from_json = adapter.validate_json(json.dumps(encoded_str))

    for parsed in (from_int, from_bytes, from_str, from_json):
        assert isinstance(parsed, Base64Int)
        assert parsed == number
        assert Base64Int.b64encode(parsed) == encoded_str


@pytest.mark.parametrize("b64_input, expected_int", [
    ("AQAB", 0x010001),
    ("AQEB", 0x010101),
    ("AgAC", 0x020002),
    ("EAAQ", 0x100010),
    ("EjQS", 0x123412),
    ("AQIDAwIB", 0x010203030201)
])
def test_base64_int_valid_string_inputs(b64_input: str, expected_int: int) -> None:
    """Verify Base64Int decodes hardcoded valid base64 strings in Python and JSON modes."""
    adapter = TypeAdapter(Base64Int)

    from_direct = Base64Int.b64decode(b64_input)
    from_python = adapter.validate_python(b64_input)
    from_json = adapter.validate_json(json.dumps(b64_input))

    for parsed in (from_direct, from_python, from_json):
        assert isinstance(parsed, Base64Int)
        assert parsed == expected_int
        assert Base64Int.b64encode(parsed) == b64_input