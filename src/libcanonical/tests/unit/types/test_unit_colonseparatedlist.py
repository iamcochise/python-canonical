import json
import os
import pathlib
from typing import Any
from typing import ClassVar
from uuid import UUID

import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import ColonSeparatedList
from libcanonical.types import PosixSearchPath


def test_colon_separated_list_module_attribute() -> None:
    """Verify module metadata on ColonSeparatedList."""
    assert ColonSeparatedList.__module__ == "libcanonical.types"


def test_colon_separated_list_serialize_method() -> None:
    """Verify serialize joins items into a colon-separated string."""
    assert ColonSeparatedList.serialize([]) == ""
    assert ColonSeparatedList.serialize(["single"]) == "single"
    assert ColonSeparatedList.serialize(["a", "b", "c"]) == "a:b:c"
    assert ColonSeparatedList.serialize([80, 443]) == "80:443"


@pytest.mark.parametrize("raw_input, expected", [
    ("a:b:c", ["a", "b", "c"]),
    ("single", ["single"]),
    ("a::b", ["a", "", "b"]),
    ("", []),
    (["x", "y"], ["x", "y"]),
    (("p", 1), ["p", 1]),
    (ColonSeparatedList(["existing"]), ["existing"]),
    ([], [])
])
def test_colon_separated_list_unparameterized_python_validation(
    raw_input: Any,
    expected: list[Any]
) -> None:
    """Verify unparameterized ColonSeparatedList deserializes strings and sequences to plain list."""
    adapter: TypeAdapter[ColonSeparatedList[Any]] = TypeAdapter(ColonSeparatedList[int | str])
    result = adapter.validate_python(raw_input)

    assert type(result) is list
    assert result == expected


def test_colon_separated_list_parameterized_python_validation() -> None:
    """Verify ColonSeparatedList[T] validates and coerces items into a plain list."""
    adapter = TypeAdapter(ColonSeparatedList[int])

    from_str: list[int] = adapter.validate_python("80:443:8080")
    assert type(from_str) is list
    assert from_str == [80, 443, 8080]
    assert all(type(item) is int for item in from_str)

    adapter = TypeAdapter(ColonSeparatedList[int])
    from_empty_str = adapter.validate_python("")
    assert type(from_empty_str) is list
    assert from_empty_str == []

    adapter = TypeAdapter(ColonSeparatedList[int])
    from_list = adapter.validate_python(["1", 2, "3"])
    assert type(from_list) is list
    assert from_list == [1, 2, 3]

    for bad_input in ("80:invalid", ["80", "invalid"], 123, None, {"a": 1}):
        with pytest.raises(ValidationError):
            adapter.validate_python(bad_input)


def test_colon_separated_list_json_validation() -> None:
    """Verify JSON validation deserializes colon-separated strings and arrays into plain lists."""
    untyped_adapter: TypeAdapter[ColonSeparatedList[Any]] = TypeAdapter(ColonSeparatedList[str | int])
    untyped_from_str = untyped_adapter.validate_json('"alpha:beta"')
    assert type(untyped_from_str) is list
    assert untyped_from_str == ["alpha", "beta"]

    untyped_from_arr = untyped_adapter.validate_json('["alpha", 1]')
    assert type(untyped_from_arr) is list
    assert untyped_from_arr == ["alpha", 1]

    typed_adapter = TypeAdapter(ColonSeparatedList[int])
    from_json_str = typed_adapter.validate_json('"10:20"')
    assert type(from_json_str) is list
    assert from_json_str == [10, 20]

    from_json_array = typed_adapter.validate_json('[10, "20"]')
    assert type(from_json_array) is list
    assert from_json_array == [10, 20]

    assert typed_adapter.validate_json('""') == []
    assert typed_adapter.validate_json("[]") == []

    for bad_json in ('"10:bad"', '["bad"]', "123", "null", '{"a": 1}'):
        with pytest.raises(ValidationError):
            typed_adapter.validate_json(bad_json)


def test_colon_separated_list_serialization() -> None:
    """Verify deserialized lists serialize to colon-separated strings in Python and JSON modes."""
    uid1 = UUID("12345678-1234-5678-1234-567812345678")
    uid2 = UUID("87654321-4321-8765-4321-876543218765")

    class ConfigModel(BaseModel):
        ports: ColonSeparatedList[int]
        ids: ColonSeparatedList[UUID]
        empty: ColonSeparatedList[str]

    model = ConfigModel.model_validate({
        "ports": "80:443",
        "ids": [str(uid1), str(uid2)],
        "empty": []
    })

    assert type(model.ports) is list
    assert model.ports == [80, 443]
    assert type(model.ids) is list
    assert model.ids == [uid1, uid2]
    assert type(model.empty) is list
    assert model.empty == []

    expected = {
        "ports": "80:443",
        "ids": f"{uid1}:{uid2}",
        "empty": ""
    }
    assert model.model_dump() == expected
    assert model.model_dump(mode="json") == expected
    assert json.loads(model.model_dump_json()) == expected


def test_colon_separated_list_json_schema() -> None:
    """Verify JSON schema generation for validation and serialization modes."""
    untyped_adapter: TypeAdapter[ColonSeparatedList[Any]] = TypeAdapter(ColonSeparatedList[str])
    untyped_val_schema = untyped_adapter.json_schema(mode="validation")
    assert untyped_val_schema["anyOf"] == [
        {"type": "string"},
        {"items": {"type": "string"}, "type": "array"}
    ]

    typed_val_schema = TypeAdapter(ColonSeparatedList[int]).json_schema(mode="validation")
    assert typed_val_schema["anyOf"] == [
        {"type": "string"},
        {"items": {"type": "integer"}, "type": "array"}
    ]

    typed_ser_schema = TypeAdapter(ColonSeparatedList[int]).json_schema(mode="serialization")
    assert typed_ser_schema == {"type": "string"}


# Use case
def test_environment_path_variable():
    p = os.environ['PATH']
    a = TypeAdapter(ColonSeparatedList[pathlib.Path])
    v = a.validate_python(p)
    assert all(map(lambda x: isinstance(x, pathlib.Path), v))


def test_posix_search_path():
    class M(BaseModel):
        path: PosixSearchPath

    M.model_validate({})


def test_posix_search_path_validation_and_serialization() -> None:
    """Verify PosixSearchPath deserializes to list[Path] and serializes back to colon-separated str."""
    class EnvConfig(BaseModel):
        path: PosixSearchPath

    from_str = EnvConfig.model_validate({"path": "/usr/local/bin:/usr/bin:/bin"})
    assert type(from_str.path) is list
    assert from_str.path == [
        pathlib.Path("/usr/local/bin"),
        pathlib.Path("/usr/bin"),
        pathlib.Path("/bin")
    ]
    assert all(isinstance(p, pathlib.Path) for p in from_str.path) # type: ignore

    from_json = EnvConfig.model_validate_json('{"path": "/opt/bin:/usr/bin"}')
    assert from_json.path == [pathlib.Path("/opt/bin"), pathlib.Path("/usr/bin")]

    assert from_str.model_dump() == {"path": "/usr/local/bin:/usr/bin:/bin"}
    assert from_str.model_dump_json() == '{"path":"/usr/local/bin:/usr/bin:/bin"}'


def test_posix_search_path_uses_env_default_and_handles_missing_env(
    monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PosixSearchPath defaults from os.environ['PATH'] when present and requires input when unset."""
    monkeypatch.setenv("PATH", "/custom/bin:/usr/bin")

    class EnvWithDefault(BaseModel):
        path: PosixSearchPath

    populated = EnvWithDefault.model_validate({})
    assert populated.path == [pathlib.Path("/custom/bin"), pathlib.Path("/usr/bin")]

    monkeypatch.delenv("PATH", raising=False)

    class EnvWithoutDefault(BaseModel):
        path: PosixSearchPath

    with pytest.raises(ValidationError):
        EnvWithoutDefault.model_validate({})


def test_posix_search_path_indirect_subclass_and_class_default() -> None:
    """Verify an indirect subclass of PosixSearchPath inherits Path parsing and custom default."""
    class CustomSearchPath(PosixSearchPath):
        default: ClassVar[Any] = "/opt/tools:/usr/local/bin"

    class ToolConfig(BaseModel):
        search: CustomSearchPath

    config = ToolConfig.model_validate({})
    assert type(config.search) is list
    assert config.search == [
        pathlib.Path("/opt/tools"),
        pathlib.Path("/usr/local/bin")
    ]