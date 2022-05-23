from types import MappingProxyType
from typing import Any
import pytest

from libcanonical.utils import jsonpath


@pytest.mark.parametrize("invalid_path", ["", "a", "user/name", " /a"])
def test_jsonpath_invalid_path_raises_value_error(invalid_path: str) -> None:
    """Verify jsonpath raises ValueError when path does not start with a slash."""
    with pytest.raises(ValueError, match="Path must start with a slash."):
        jsonpath({"a": 1}, invalid_path)


def test_jsonpath_resolves_nested_and_falsy_values() -> None:
    """Verify jsonpath traverses nested mappings and returns exact values including falsy ones."""
    data: dict[str, Any] = {
        "user": {
            "name": "alice",
            "active": False,
            "count": 0,
            "empty": "",
            "nullable": None,
        },
    }

    assert jsonpath(data, "/user/name") == "alice"
    assert jsonpath(data, "/user/active") is False
    assert jsonpath(data, "/user/count") == 0
    assert jsonpath(data, "/user/empty") == ""
    assert jsonpath(data, "/user/nullable") is None

    readonly = MappingProxyType({"top": {"inner": 42}})
    assert jsonpath(readonly, "/top/inner") == 42


def test_jsonpath_empty_string_keys() -> None:
    """Verify single and consecutive leading slashes map to empty-string keys per RFC 6901."""
    data: dict[str, Any] = {
        "": {
            "nested": "under-empty",
        },
        "a": {
            "": "trailing-empty",
        },
    }

    assert jsonpath(data, "/") == {"nested": "under-empty"}
    assert jsonpath(data, "//nested") == "under-empty"
    assert jsonpath(data, "/a/") == "trailing-empty"


@pytest.mark.parametrize("path, key, expected", [
    ("/a~1b", "a/b", 1),
    ("/c~0d", "c~d", 2),
    ("/~01", "~1", 3),       # Must unescape ~1 before ~0 so ~01 becomes ~1, not /
    ("/~0~1", "~/", 4),
    ("/~1~0", "/~", 5),
])
def test_jsonpath_unescapes_rfc6901_tilde_sequences(
    path: str,
    key: str,
    expected: int,
) -> None:
    """Verify ~1 is unescaped to '/' before ~0 is unescaped to '~'."""
    data = {key: expected}
    assert jsonpath(data, path) == expected


@pytest.mark.parametrize("missing_path", ["/missing", "/user/missing", "/"])
def test_jsonpath_missing_key_raises_key_error(missing_path: str) -> None:
    """Verify missing keys along the path raise KeyError."""
    data: dict[str, Any] = {"user": {"name": "alice"}}
    with pytest.raises(KeyError):
        jsonpath(data, missing_path)


@pytest.mark.parametrize("path", [
    "/int_val/nested",
    "/none_val/nested",
    "/str_val/nested",
    "/list_val/0",
])
def test_jsonpath_unsubscriptable_intermediate_raises_type_error(path: str) -> None:
    """Verify traversing through scalars or lists with string keys raises TypeError."""
    data: dict[str, Any] = {
        "int_val": 42,
        "none_val": None,
        "str_val": "hello",
        "list_val": ["first"],
    }
    with pytest.raises(TypeError):
        jsonpath(data, path)