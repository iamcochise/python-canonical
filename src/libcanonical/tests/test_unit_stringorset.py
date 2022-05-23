# type: ignore
from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

# Adjust import path if StringOrSet lives in a specific submodule
from libcanonical.types import StringOrSet


def test_string_or_set_module_attribute() -> None:
    """Verify StringOrSet explicitly sets __module__ to libcanonical.types."""
    assert StringOrSet.__module__ == "libcanonical.types"


def test_string_or_set_fromstring() -> None:
    """Verify fromstring wraps a single string inside a StringOrSet instance."""
    result = StringOrSet.fromstring("alpha")

    assert isinstance(result, StringOrSet)
    assert isinstance(result, set)
    assert result == {"alpha"}


def test_string_or_set_python_validation_is_instance_shortcut() -> None:
    """Verify an existing StringOrSet instance passes is_instance_schema directly."""
    adapter = TypeAdapter(StringOrSet)
    existing = StringOrSet({"already"})
    result = adapter.validate_python(existing)

    assert result is existing


def test_string_or_set_python_validation_from_string() -> None:
    """Verify Python validation converts a single string via fromstring."""
    adapter = TypeAdapter(StringOrSet)

    result = adapter.validate_python("hello")
    assert isinstance(result, StringOrSet)
    assert result == {"hello"}

    empty = adapter.validate_python("")
    assert isinstance(empty, StringOrSet)
    assert empty == {""}


@pytest.mark.parametrize("collection_input, expected", [
    (["a", "b", "a"], {"a", "b"}),
    (("x", "y"), {"x", "y"}),
    ({"p", "q"}, {"p", "q"}),
    (frozenset({"f1", "f2"}), {"f1", "f2"}),
    ([], set()),
    (set(), set()),
])
def test_string_or_set_python_validation_from_collection(
    collection_input: Any,
    expected: set[str],
) -> None:
    """Verify Python validation coerces string collections into StringOrSet."""
    adapter = TypeAdapter(StringOrSet)
    result = adapter.validate_python(collection_input)

    assert isinstance(result, StringOrSet)
    assert result == expected


@pytest.mark.parametrize("invalid_input", [
    123,
    12.5,
    True,
    None,
    {"a": "b"},
    [1, 2],
    {"a", 1},
])
def test_string_or_set_python_validation_rejects_invalid_inputs(
    invalid_input: Any,
) -> None:
    """Verify Python validation rejects dicts, non-strings, and non-string items."""
    adapter = TypeAdapter(StringOrSet)
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


def test_string_or_set_json_validation() -> None:
    """Verify JSON validation produces StringOrSet instances from JSON strings and arrays."""
    adapter = TypeAdapter(StringOrSet)

    from_str = adapter.validate_json('"hello"')
    assert isinstance(from_str, StringOrSet)
    assert from_str == {"hello"}

    from_array = adapter.validate_json('["a", "b", "a"]')
    assert isinstance(from_array, StringOrSet)
    assert from_array == {"a", "b"}

    empty_array = adapter.validate_json("[]")
    assert isinstance(empty_array, StringOrSet)
    assert empty_array == set()

    for bad_json in ("123", "null", "true", '{"a": "b"}', "[1, 2]", '["a", 2]'):
        with pytest.raises(ValidationError):
            adapter.validate_json(bad_json)


def test_string_or_set_serialization() -> None:
    """Verify StringOrSet serializes to a list in both Python and JSON dump modes."""
    class TagModel(BaseModel):
        tags: StringOrSet

    model = TagModel(tags=StringOrSet({"beta", "alpha"}))

    dumped_python: dict[str, Any | list[Any]] = model.model_dump()
    assert type(dumped_python["tags"]) is list
    assert set(dumped_python["tags"]) == {"alpha", "beta"}

    dumped_json_mode = model.model_dump(mode="json")
    assert type(dumped_json_mode["tags"]) is list
    assert set(dumped_json_mode["tags"]) == {"alpha", "beta"}

    single_model = TagModel.model_validate_json('{"tags": "solo"}')
    assert isinstance(single_model.tags, StringOrSet)
    assert single_model.model_dump_json() == '{"tags":["solo"]}'


def test_string_or_set_json_schema() -> None:
    """Verify __get_pydantic_json_schema__ produces a string-or-unique-string-array schema."""
    schema = TypeAdapter(StringOrSet).json_schema()

    assert schema["anyOf"] == [
        {"type": "string"},
        {"items": {"type": "string"}, "type": "array", "uniqueItems": True},
    ]