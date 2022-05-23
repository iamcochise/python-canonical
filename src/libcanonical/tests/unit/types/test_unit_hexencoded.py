from typing import Any
from typing import Self
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import HexEncoded


def test_hex_encoded_module_attribute() -> None:
    """Verify module metadata on HexEncoded."""
    assert HexEncoded.__module__ == "libcanonical.types"


@pytest.mark.parametrize("raw_hex, expected_bytes", [
    ("0xdeadbeef", b"\xde\xad\xbe\xef"),
    ("0XDEADBEEF", b"\xde\xad\xbe\xef"),
    ("deadbeef", b"\xde\xad\xbe\xef"),
    ("  0x00ff  ", b"\x00\xff"),
    ("0x", b""),
    ("", b""),
])
def test_hex_encoded_fromstring_valid(raw_hex: str, expected_bytes: bytes) -> None:
    """Verify fromstring parses prefixed, unprefixed, padded, and empty hex strings."""
    result = HexEncoded.fromstring(raw_hex)

    assert isinstance(result, HexEncoded)
    assert isinstance(result, bytes)
    assert result == expected_bytes


@pytest.mark.parametrize("invalid_hex", [
    "0xzzzz",   # Non-hex characters
    "0x123",    # Odd number of hex digits
    "abc",      # Odd number of hex digits without prefix
    "not-hex",
])
def test_hex_encoded_fromstring_invalid_raises_value_error(invalid_hex: str) -> None:
    """Verify fromstring raises ValueError on malformed hexadecimal strings."""
    with pytest.raises(ValueError):
        HexEncoded.fromstring(invalid_hex)


def test_hex_encoded_validate_and_serialize() -> None:
    """Verify direct validate hook and serialize formatting."""
    raw = HexEncoded(b"\x01\xab\xff")

    assert HexEncoded.validate(raw) is raw
    assert raw.serialize() == "0x01abff"
    assert HexEncoded(b"").serialize() == "0x"


def test_hex_encoded_python_validation_inputs() -> None:
    """Verify Python validation produces HexEncoded from existing, bytes, and str inputs."""
    adapter = TypeAdapter(HexEncoded)

    # Existing HexEncoded instance hits is_instance_schema shortcut
    existing = HexEncoded(b"\xca\xfe")
    assert adapter.validate_python(existing) is existing

    # Plain bytes are wrapped into HexEncoded
    from_bytes = adapter.validate_python(b"\xca\xfe")
    assert isinstance(from_bytes, HexEncoded)
    assert from_bytes == b"\xca\xfe"

    # Hex strings are parsed into HexEncoded
    from_str = adapter.validate_python("0xcafe")
    assert isinstance(from_str, HexEncoded)
    assert from_str == b"\xca\xfe"


def test_hex_encoded_subclass_validate_hook_runs_for_all_inputs() -> None:
    """Verify subclass validate() executes for bytes, Python str, and JSON str inputs."""
    class FourByteHex(HexEncoded):
        @classmethod
        def validate(cls, instance: Self) -> Self: # type: ignore
            if len(instance) != 4:
                raise ValueError("Must be exactly 4 bytes.")
            return instance

    adapter = TypeAdapter(FourByteHex)

    for valid_val in (b"\x01\x02\x03\x04", "0x01020304"):
        res = adapter.validate_python(valid_val)
        assert isinstance(res, FourByteHex)
        assert res == b"\x01\x02\x03\x04"

    json_res = adapter.validate_json('"0x01020304"')
    assert isinstance(json_res, FourByteHex)
    assert json_res == b"\x01\x02\x03\x04"

    for invalid_val in (b"\x01\x02", "0x0102"):
        with pytest.raises(ValidationError, match="Must be exactly 4 bytes."):
            adapter.validate_python(invalid_val)

    with pytest.raises(ValidationError, match="Must be exactly 4 bytes."):
        adapter.validate_json('"0x0102"')


@pytest.mark.parametrize("invalid_input", [
    123,
    None,
    ["0x01"],
    "0xzzzz",
    "0x123",
])
def test_hex_encoded_python_validation_rejects_invalid(invalid_input: Any) -> None:
    """Verify Python validation rejects non-bytes/non-str types and invalid hex strings."""
    adapter = TypeAdapter(HexEncoded)
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


def test_hex_encoded_json_validation() -> None:
    """Verify JSON validation converts hex strings to HexEncoded and rejects invalid inputs."""
    class Payload(BaseModel):
        digest: HexEncoded

    model = Payload.model_validate_json('{"digest": "0xdeadbeef"}')
    assert isinstance(model.digest, HexEncoded)
    assert model.digest == b"\xde\xad\xbe\xef"

    for bad_json in ('"0xzzzz"', '"abc"', "123", "null", "[]"):
        with pytest.raises(ValidationError):
            Payload.model_validate_json(f'{{"digest": {bad_json}}}')


def test_hex_encoded_serialization() -> None:
    """Verify HexEncoded serializes to a 0x-prefixed hex string in Python and JSON modes."""
    class Payload(BaseModel):
        digest: HexEncoded

    model = Payload(digest=HexEncoded(b"\x0a\xbc"))

    assert model.model_dump() == {"digest": "0x0abc"}
    assert model.model_dump(mode="json") == {"digest": "0x0abc"}
    assert model.model_dump_json() == '{"digest":"0x0abc"}'


def test_hex_encoded_json_schema() -> None:
    """Verify __get_pydantic_json_schema__ emits a string schema."""
    schema = TypeAdapter(HexEncoded).json_schema()
    assert schema == {"type": "string"}