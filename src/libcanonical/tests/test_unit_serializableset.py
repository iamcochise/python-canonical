import json
from typing import Any
from uuid import UUID
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

# Adjust import path if SerializableSet lives in a specific submodule
from libcanonical.types import SerializableSet


def test_serializable_set_module_attribute() -> None:
    """Verify SerializableSet explicitly sets __module__ to libcanonical.types."""
    assert SerializableSet.__module__ == "libcanonical.types"


@pytest.mark.parametrize("raw_input, expected", [ # type: ignore
    (["a", 1, "a"], {"a", 1}),
    (("x", "y"), {"x", "y"}),
    ({1, 2}, {1, 2}),
    (frozenset({10, 20}), {10, 20}),
    (SerializableSet({"existing"}), {"existing"}),
    ([], set()),
])
def test_serializable_set_unparameterized_python_validation(
    raw_input: Any,
    expected: set[Any],
) -> None:
    """Verify unparameterized SerializableSet validates iterable collections into itself."""
    adapter: TypeAdapter[SerializableSet[Any]] = TypeAdapter(SerializableSet[str | int])
    result = adapter.validate_python(raw_input)

    assert isinstance(result, SerializableSet)
    assert result == expected


def test_serializable_set_parameterized_python_validation() -> None:
    """Verify SerializableSet[T] enforces and coerces item types in Python mode."""
    adapter = TypeAdapter(SerializableSet[int])

    result = adapter.validate_python(["1", 2, "1", 3])
    assert isinstance(result, SerializableSet)
    assert result == {1, 2, 3}
    assert all(type(item) is int for item in result)

    # Passing an existing SerializableSet still validates items against T
    valid_existing = adapter.validate_python(SerializableSet({1, 2}))
    assert isinstance(valid_existing, SerializableSet)
    assert valid_existing == {1, 2}

    with pytest.raises(ValidationError):
        adapter.validate_python(["not-an-int"])

    with pytest.raises(ValidationError):
        adapter.validate_python(SerializableSet({"not-an-int"}))


@pytest.mark.parametrize("invalid_input", [
    "abc",          # Must not split strings into characters
    {"a": 1},       # Must not coerce dict keys into set items
    123,
    None,
])
def test_serializable_set_rejects_non_set_inputs(invalid_input: Any) -> None:
    """Verify non-sequence/non-set inputs such as strings and dicts raise ValidationError."""
    adapter: TypeAdapter[SerializableSet[Any]] = TypeAdapter(SerializableSet[str | int])
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


def test_serializable_set_json_validation() -> None:
    """Verify JSON validation produces SerializableSet instances for raw and typed variants."""
    untyped_adapter: TypeAdapter[SerializableSet[Any]] = TypeAdapter(SerializableSet[str | int])
    untyped_result = untyped_adapter.validate_json('[1, "a", 1]')
    assert isinstance(untyped_result, SerializableSet)
    assert untyped_result == {1, "a"}

    typed_adapter = TypeAdapter(SerializableSet[int])
    typed_result = typed_adapter.validate_json('["1", 2, 2]')
    assert isinstance(typed_result, SerializableSet)
    assert typed_result == {1, 2}

    for bad_json in ('"abc"', "123", "null", '{"a": 1}', '["bad"]'):
        with pytest.raises(ValidationError):
            typed_adapter.validate_json(bad_json)


def test_serializable_set_serialization() -> None:
    """Verify SerializableSet serializes as a list in Python, JSON mode, and JSON output."""
    class IntSetModel(BaseModel):
        numbers: SerializableSet[int]

    model = IntSetModel(numbers=SerializableSet({1, 2}))

    dumped_python = model.model_dump()
    assert type(dumped_python["numbers"]) is list
    assert set(dumped_python["numbers"]) == {1, 2} # type: ignore

    dumped_json_mode = model.model_dump(mode="json")
    assert type(dumped_json_mode["numbers"]) is list
    assert set(dumped_json_mode["numbers"]) == {1, 2} # type: ignore

    parsed_json = json.loads(model.model_dump_json())
    assert set(parsed_json["numbers"]) == {1, 2}


def test_serializable_set_nested_item_serialization() -> None:
    """Verify nested item types (e.g. UUID) serialize cleanly via return_schema."""
    uid = UUID("12345678-1234-5678-1234-567812345678")

    class UuidSetModel(BaseModel):
        ids: SerializableSet[UUID]

    model = UuidSetModel.model_validate({"ids": [str(uid)]})
    assert isinstance(model.ids, SerializableSet)
    assert model.ids == {uid}

    assert model.model_dump(mode="json") == {"ids": [str(uid)]}
    assert model.model_dump_json() == f'{{"ids":["{uid}"]}}'


def test_serializable_set_json_schema() -> None:
    """Verify JSON schema generation for validation and serialization modes."""
    untyped_adapter: TypeAdapter[SerializableSet[Any]] = TypeAdapter(SerializableSet[Any])
    untyped_val_schema = untyped_adapter.json_schema(mode="validation")
    assert untyped_val_schema["type"] == "array"
    assert untyped_val_schema["uniqueItems"] is True
    assert untyped_val_schema["items"] == {}

    union_val_schema = TypeAdapter(SerializableSet[int | str]).json_schema(mode="validation")
    assert union_val_schema["type"] == "array"
    assert union_val_schema["uniqueItems"] is True
    assert union_val_schema["items"] == {
        "anyOf": [{"type": "integer"}, {"type": "string"}],
    }

    typed_val_schema = TypeAdapter(SerializableSet[int]).json_schema(mode="validation")
    assert typed_val_schema["type"] == "array"
    assert typed_val_schema["uniqueItems"] is True
    assert typed_val_schema["items"] == {"type": "integer"}

    typed_ser_schema = TypeAdapter(SerializableSet[int]).json_schema(mode="serialization")
    assert typed_ser_schema["type"] == "array"
    assert typed_ser_schema["items"] == {"type": "integer"}