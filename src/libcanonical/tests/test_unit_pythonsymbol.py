from collections.abc import Callable
import decimal
import json
import os
import os.path
from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

# Adjust import path if PythonSymbol lives in a specific submodule
from libcanonical.types import PythonSymbol


def test_python_symbol_module_attribute() -> None:
    """Verify PythonSymbol explicitly sets __module__ to libcanonical.types."""
    assert PythonSymbol.__module__ == "libcanonical.types"


def test_python_symbol_init_and_str() -> None:
    """Verify direct initialization stores qualname and value, and str() returns qualname."""
    symbol = PythonSymbol("json.loads", json.loads)

    assert symbol.qualname == "json.loads"
    assert symbol.value is json.loads
    assert str(symbol) == "json.loads"


@pytest.mark.parametrize("qualname, expected_symbol", [
    ("os", os),
    ("os.path", os.path),
    ("os.path.exists", os.path.exists),
    ("decimal.Decimal", decimal.Decimal),
    ("int", int),
    ("json.loads", json.loads),
])
def test_python_symbol_fromqualname_valid(
    qualname: str,
    expected_symbol: Any,
) -> None:
    """Verify fromqualname imports top-level modules, submodules, functions, classes, and builtins."""
    symbol = PythonSymbol[Any].fromqualname(qualname)

    assert isinstance(symbol, PythonSymbol)
    assert symbol.qualname == qualname
    assert symbol.value is expected_symbol


def test_python_symbol_fromqualname_unknown_raises_value_error() -> None:
    """Verify fromqualname converts ImportError into ValueError and preserves cause."""
    unknown = "nonexistent_package_xyz_123.missing_symbol"
    with pytest.raises(ValueError, match=f"Unknown Python symbol: {repr(unknown)}") as exc_info:
        PythonSymbol.fromqualname(unknown)

    assert isinstance(exc_info.value.__cause__, ImportError)


@pytest.mark.parametrize("qualname, expected_symbol", [
    ("os", os),
    ("os.path", os.path),
    ("os.path.exists", os.path.exists),
    ("decimal.Decimal", decimal.Decimal),
    ("int", int),
    ("json.loads", json.loads),
])
def test_python_symbol_python_validation_from_string(
    qualname: str,
    expected_symbol: Any,
) -> None:
    """Verify Pydantic Python validation resolves various symbol paths into PythonSymbol."""
    adapter = TypeAdapter(PythonSymbol[Any])
    result = adapter.validate_python(qualname)

    assert isinstance(result, PythonSymbol)
    assert result.qualname == qualname
    assert result.value is expected_symbol


def test_python_symbol_python_validation_on_base_model() -> None:
    """Verify parameterized PythonSymbol[T] works as a BaseModel field."""
    class HandlerConfig(BaseModel):
        parser: PythonSymbol[Callable[[str], Any]]

    config = HandlerConfig.model_validate({"parser": "json.loads"})

    assert isinstance(config.parser, PythonSymbol)
    assert config.parser.qualname == "json.loads"
    assert config.parser.value is json.loads


def test_python_symbol_python_validation_is_instance_shortcut() -> None:
    """Verify an existing PythonSymbol instance passes is_instance_schema without re-importing."""
    adapter = TypeAdapter(PythonSymbol[int])
    # Deliberately use an unimportable qualname to prove fromqualname is skipped
    existing = PythonSymbol[Any]("fake.unimportable.symbol", 42)
    result = adapter.validate_python(existing)

    assert result is existing


@pytest.mark.parametrize("invalid_input", [
    123,
    None,
    ["json.loads"],
    "nonexistent_package_xyz_123.missing_symbol",
    "a." * 64 + "b",  # Exceeds max_length=128
])
def test_python_symbol_python_validation_rejects_invalid_inputs(
    invalid_input: Any,
) -> None:
    """Verify Python validation rejects non-strings, too-long paths, and unknown symbols."""
    adapter: TypeAdapter[PythonSymbol[Any]] = TypeAdapter(PythonSymbol[Any])
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


@pytest.mark.parametrize("qualname, expected_symbol", [
    ("os", os),
    ("os.path", os.path),
    ("os.path.exists", os.path.exists),
    ("decimal.Decimal", decimal.Decimal),
    ("int", int),
    ("json.loads", json.loads),
])
def test_python_symbol_json_validation_valid(
    qualname: str,
    expected_symbol: Any,
) -> None:
    """Verify JSON validation resolves qualnames into PythonSymbol instances."""
    class SymbolConfig(BaseModel):
        target: PythonSymbol[Any]

    config = SymbolConfig.model_validate_json(json.dumps({"target": qualname}))

    assert isinstance(config.target, PythonSymbol)
    assert config.target.qualname == qualname
    assert config.target.value is expected_symbol


def test_python_symbol_json_validation_rejects_invalid_inputs() -> None:
    """Verify JSON validation enforces string type, max_length, and symbol resolution."""
    class SymbolConfig(BaseModel):
        target: PythonSymbol[Any]

    too_long = "a." * 64 + "b"
    for bad_json in (
        "123",
        "null",
        '["json.loads"]',
        '"nonexistent_package_xyz_123.missing_symbol"',
        f'"{too_long}"',
    ):
        with pytest.raises(ValidationError):
            SymbolConfig.model_validate_json(f'{{"target": {bad_json}}}')


def test_python_symbol_serialization() -> None:
    """Verify PythonSymbol serializes back to its qualname string in Python and JSON modes."""
    class HandlerConfig(BaseModel):
        parser: PythonSymbol[Callable[[str], Any]]

    config = HandlerConfig(parser=PythonSymbol("json.loads", json.loads))

    dumped_python = config.model_dump()
    assert dumped_python == {"parser": "json.loads"}
    assert type(dumped_python["parser"]) is str

    dumped_json_mode = config.model_dump(mode="json")
    assert dumped_json_mode == {"parser": "json.loads"}
    assert type(dumped_json_mode["parser"]) is str

    assert config.model_dump_json() == '{"parser":"json.loads"}'


def test_python_symbol_json_schema() -> None:
    """Verify __get_pydantic_json_schema__ emits a string schema with maxLength 128."""
    untyped_adapter: TypeAdapter[PythonSymbol[Any]] = TypeAdapter(PythonSymbol[Any])
    assert untyped_adapter.json_schema() == {
        "maxLength": 128,
        "type": "string",
    }

    typed_adapter = TypeAdapter(PythonSymbol[Callable[..., Any]])
    assert typed_adapter.json_schema() == {
        "maxLength": 128,
        "type": "string",
    }