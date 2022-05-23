from types import MappingProxyType
from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

# Adjust import path if JSONPath lives in a specific submodule
from libcanonical.types import JSONPath


def test_json_path_module_attribute() -> None:
    """Verify JSONPath explicitly sets __module__ to libcanonical.types."""
    assert JSONPath.__module__ == "libcanonical.types"


@pytest.mark.parametrize("raw_path", ["/", "/a", "/user/profile/name", "/a~1b/c~0d"])
def test_json_path_validate_valid(raw_path: str) -> None:
    """Verify validate accepts paths starting with a forward slash."""
    result = JSONPath.validate(raw_path)

    assert isinstance(result, JSONPath)
    assert isinstance(result, str)
    assert result == raw_path

    # Verify optional second context argument is accepted
    result_with_ctx = JSONPath.validate(raw_path, {"context": True})
    assert result_with_ctx == raw_path


@pytest.mark.parametrize("invalid_path", ["", "a", "user/name", " /leading-space"])
def test_json_path_validate_invalid_raises_value_error(invalid_path: str) -> None:
    """Verify validate raises ValueError when the path does not start with a slash."""
    with pytest.raises(ValueError, match="A JSON path must start with a slash."):
        JSONPath.validate(invalid_path)


def test_json_path_pydantic_python_validation() -> None:
    """Verify Python validation strips whitespace, validates slash, and supports is_instance."""
    class QueryModel(BaseModel):
        path: JSONPath

    # Whitespace is stripped by StringType.__default_schema__ before validate() runs
    model = QueryModel.model_validate({"path": "  /users/name  "})
    assert isinstance(model.path, JSONPath)
    assert model.path == "/users/name"

    # Existing JSONPath instance passes is_instance_schema shortcut
    adapter = TypeAdapter(JSONPath)
    existing = JSONPath("/direct")
    assert adapter.validate_python(existing) is existing


@pytest.mark.parametrize("invalid_input", [
    "",
    "   ",
    "users/name",
    123,
    None,
])
def test_json_path_pydantic_python_validation_rejects_invalid(invalid_input: Any) -> None:
    """Verify Python validation rejects non-strings and strings without a leading slash."""
    adapter = TypeAdapter(JSONPath)
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


def test_json_path_pydantic_json_validation() -> None:
    """Verify JSON validation creates JSONPath instances and enforces the leading slash."""
    class QueryModel(BaseModel):
        path: JSONPath

    model = QueryModel.model_validate_json('{"path": "  /items/id  "}')
    assert isinstance(model.path, JSONPath)
    assert model.path == "/items/id"

    for bad_json in ('""', '"items/id"', "123", "null"):
        with pytest.raises(ValidationError):
            QueryModel.model_validate_json(f'{{"path": {bad_json}}}')


def test_json_path_serialization_and_json_schema() -> None:
    """Verify JSONPath serializes as a plain str and generates the expected JSON schema."""
    class QueryModel(BaseModel):
        path: JSONPath

    model = QueryModel(path=JSONPath("/meta/version"))

    dumped = model.model_dump()
    assert dumped == {"path": "/meta/version"}
    assert type(dumped["path"]) is str
    assert model.model_dump_json() == '{"path":"/meta/version"}'

    schema = TypeAdapter(JSONPath).json_schema()
    assert schema["type"] == "string"
    assert schema["title"] == "JSONPath"


def test_json_path_get_existing_values() -> None:
    """Verify get resolves nested values, escaped keys, falsy values, and generic Mappings."""
    payload: dict[str, Any] = {
        "user": {
            "name": "alice",
            "active": False,
            "count": 0,
            "empty": "",
            "nullable": None,
        },
        "a/b": {
            "c~d": "escaped-value",
        },
    }

    assert JSONPath("/user/name").get(payload) == "alice"
    assert JSONPath("/user/active").get(payload) is False
    assert JSONPath("/user/count").get(payload) == 0
    assert JSONPath("/user/empty").get(payload) == ""
    assert JSONPath("/user/nullable").get(payload) is None
    assert JSONPath("/a~1b/c~0d").get(payload) == "escaped-value"

    readonly_mapping = MappingProxyType({"nested": {"value": 42}})
    assert JSONPath("/nested/value").get(readonly_mapping) == 42


def test_json_path_get_missing_or_unsubscriptable_returns_none() -> None:
    """Verify get catches KeyError and TypeError and returns None."""
    payload: dict[str, Any] = {
        "user": {
            "name": "alice",
        },
        "count": 42,
        "nullable": None,
        "items": ["first"],
    }

    # Missing keys (KeyError -> None)
    assert JSONPath("/missing").get(payload) is None
    assert JSONPath("/user/missing").get(payload) is None
    assert JSONPath("/anything").get({}) is None

    # Non-subscriptable values or list indexed with a string key (TypeError -> None)
    assert JSONPath("/count/nested").get(payload) is None
    assert JSONPath("/nullable/nested").get(payload) is None
    assert JSONPath("/user/name/sub").get(payload) is None
    assert JSONPath("/items/0").get(payload) is None