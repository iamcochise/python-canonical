import re
from typing import Any
from typing import ClassVar
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

# Adjust import path if StringType lives in a specific submodule
from libcanonical.types import StringType


def test_string_type_direct_instantiation_and_repr() -> None:
    """Verify direct instantiation executes __new__, base type_post_init, and __repr__."""
    value = StringType("hello")

    assert isinstance(value, str)
    assert isinstance(value, StringType)
    assert value == "hello"
    assert repr(value) == "<StringType: hello>"


def test_string_type_subclass_post_init_hook() -> None:
    """Verify subclass type_post_init hook runs during instantiation."""
    observed: list[str] = []

    class HookedString(StringType):
        def type_post_init(self) -> None:
            observed.append(str(self))

    value = HookedString("world")

    assert value == "world"
    assert observed == ["world"]
    assert repr(value) == "<HookedString: world>"


def test_string_type_python_validation_defaults() -> None:
    """Verify default StringType validation strips whitespace and runs base transform/validate."""
    adapter = TypeAdapter(StringType)
    result = adapter.validate_python("  hello world  ")

    assert isinstance(result, StringType)
    assert result == "hello world"


@pytest.mark.parametrize(
    "invalid_input",
    [123, 12.5, True, None, ["hello"], {"a": "b"}, b"\xff"],
)
def test_string_type_python_validation_rejects_non_strings(invalid_input: Any) -> None:
    """Verify Pydantic validation rejects non-string and invalid-UTF8 Python values."""
    adapter = TypeAdapter(StringType)
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_input)


def test_string_type_python_validation_bytes_lax_vs_strict() -> None:
    """Verify valid UTF-8 bytes coerce to StringType in lax mode but fail in strict mode."""
    adapter = TypeAdapter(StringType)

    coerced = adapter.validate_python(b"  hello  ")
    assert isinstance(coerced, StringType)
    assert coerced == "hello"

    with pytest.raises(ValidationError):
        adapter.validate_python(b"hello", strict=True)


def test_string_type_strip_whitespace_disabled() -> None:
    """Verify setting strip_whitespace = False preserves leading and trailing spaces."""
    class RawString(StringType):
        strip_whitespace = False

    adapter = TypeAdapter(RawString)
    result = adapter.validate_python("  keep spaces  ")

    assert isinstance(result, RawString)
    assert result == "  keep spaces  "


def test_string_type_is_instance_shortcut_and_subclass_coercion() -> None:
    """Verify existing instances bypass re-validation while base instances coerce into subclasses."""
    transform_calls = 0

    class TrackedString(StringType):
        @classmethod
        def transform(cls, v: str) -> str:
            nonlocal transform_calls
            transform_calls += 1
            return v.upper()

    adapter = TypeAdapter(TrackedString)

    # Passing an existing TrackedString hits is_instance_schema and skips transform()
    existing = TrackedString("abc")
    reused = adapter.validate_python(existing)
    assert reused is existing
    assert transform_calls == 0

    # Passing a base StringType into a TrackedString adapter falls through to from_str_schema
    coerced = adapter.validate_python(StringType("abc"))
    assert isinstance(coerced, TrackedString)
    assert coerced == "ABC"
    assert transform_calls == 1


def test_string_type_subclass_constraints_and_transform() -> None:
    """Verify lowercase, min_length, max_length, pattern, and transform in Python mode."""
    class SlugType(StringType):
        lowercase = True
        min_length = 3
        max_length = 10
        # Pydantic checks `pattern` before applying `to_lower`, so uppercase must be allowed here
        pattern = re.compile(r"^[a-zA-Z_]+$")

        @classmethod
        def transform(cls, v: str) -> str:
            return v.replace("_", "-")

    class ItemModel(BaseModel):
        slug: SlugType

    model = ItemModel.model_validate({"slug": "  My_Slug  "})
    assert isinstance(model.slug, SlugType)
    assert model.slug == "my-slug"

    # Violating min_length, max_length, or pattern raises ValidationError
    for bad_value in ("ab", "too_long_slug_value", "bad123"):
        with pytest.raises(ValidationError):
            ItemModel.model_validate({"slug": bad_value})


def test_string_type_json_validation() -> None:
    """Verify JSON validation runs default schema, transform, validate, and type_post_init."""
    post_init_values: list[str] = []

    class LowerSlug(StringType):
        lowercase = True
        min_length = 3

        @classmethod
        def transform(cls, v: str) -> str:
            return v.replace("_", "-")

        def type_post_init(self) -> None:
            post_init_values.append(str(self))

    class Payload(BaseModel):
        slug: LowerSlug

    model = Payload.model_validate_json('{"slug": "  My_Slug  "}')

    assert isinstance(model.slug, LowerSlug)
    assert model.slug == "my-slug"
    assert post_init_values == ["my-slug"]

    with pytest.raises(ValidationError):
        Payload.model_validate_json('{"slug": "ab"}')

    with pytest.raises(ValidationError):
        Payload.model_validate_json('{"slug": 123}')


def test_string_type_serialization() -> None:
    """Verify StringType serializes to plain str in Python and JSON dump modes."""
    class UserModel(BaseModel):
        username: StringType

    model = UserModel(username=StringType("alice"))

    dumped_python = model.model_dump()
    assert dumped_python == {"username": "alice"}
    assert type(dumped_python["username"]) is str

    dumped_json_mode = model.model_dump(mode="json")
    assert dumped_json_mode == {"username": "alice"}
    assert type(dumped_json_mode["username"]) is str

    assert model.model_dump_json() == '{"username":"alice"}'


def test_string_type_json_schema_defaults() -> None:
    """Verify JSON schema falls back to class name and omits unset description and format."""
    schema = TypeAdapter(StringType).json_schema()

    assert schema["type"] == "string"
    assert schema["title"] == "StringType"
    assert "description" not in schema
    assert "format" not in schema


def test_string_type_json_schema_full_metadata() -> None:
    """Verify JSON schema includes openapi_title, description, and openapi_format when set."""
    class EmailString(StringType):
        description: ClassVar[str | None] = "Normalized email address."
        openapi_title = "EmailAddress"
        openapi_format = "email"
        min_length = 5
        max_length = 254

    schema = TypeAdapter(EmailString).json_schema()

    assert schema["type"] == "string"
    assert schema["title"] == "EmailAddress"
    assert schema["description"] == "Normalized email address."
    assert schema["format"] == "email"
    assert schema["minLength"] == 5
    assert schema["maxLength"] == 254


def test_string_type_validate_pattern_empty() -> None:
    """Verify validate_pattern accepts any string when patterns is empty."""
    assert StringType.validate_pattern("anything") == "anything"
    # Verify optional second context argument (e.g. from Pydantic validator signature)
    assert StringType.validate_pattern("anything", {"context": True}) == "anything"


def test_string_type_validate_pattern_single_pattern() -> None:
    """Verify validate_pattern handles a single compiled re.Pattern instance."""
    class ThreeLowerLetters(StringType):
        patterns = re.compile(r"^[a-z]{3}$")

    assert ThreeLowerLetters.validate_pattern("abc") == "abc"

    with pytest.raises(ValueError, match="not a valid ThreeLowerLetters."):
        ThreeLowerLetters.validate_pattern("123")


def test_string_type_validate_pattern_multiple_patterns() -> None:
    """Verify validate_pattern enforces all patterns in a sequence."""
    class AlphaMinThree(StringType):
        patterns = (
            re.compile(r"^[a-z]+$"),
            re.compile(r"^.{3,}$"),
        )

    assert AlphaMinThree.validate_pattern("abcd") == "abcd"

    # Fails first pattern
    with pytest.raises(ValueError, match="not a valid AlphaMinThree."):
        AlphaMinThree.validate_pattern("1234")

    # Passes first pattern, fails second pattern
    with pytest.raises(ValueError, match="not a valid AlphaMinThree."):
        AlphaMinThree.validate_pattern("ab")


@pytest.mark.parametrize("invalid_value", [123, None, b"abc", ["abc"]])
def test_string_type_validate_pattern_non_string_raises_value_error(
    invalid_value: Any,
) -> None:
    """Verify validate_pattern raises ValueError when given a non-string input."""
    with pytest.raises(
        ValueError,
        match="StringType must be instantiated from a string type.",
    ):
        StringType.validate_pattern(invalid_value)