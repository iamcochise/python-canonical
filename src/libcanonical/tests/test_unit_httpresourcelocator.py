from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import HTTPResourceLocator


def test_http_resource_locator_module_and_schema_metadata() -> None:
    """Verify module attribute, maxLength, and description in generated JSON schema."""
    assert HTTPResourceLocator.__module__ == "libcanonical.types"

    schema = TypeAdapter(HTTPResourceLocator).json_schema()
    assert schema["type"] == "string"
    assert schema["title"] == "HTTPResourceLocator"
    assert schema["maxLength"] == 2048
    assert schema["description"] == HTTPResourceLocator.description


@pytest.mark.parametrize("raw_url", [
    "http://example.com",
    "https://example.com:8443/path/to/resource?a=1#frag",
    "HTTP://EXAMPLE.COM/CasePath",
    "http://127.0.0.1:8080/health",
    "http://[::1]:8000/",
])
def test_http_resource_locator_validate_valid(raw_url: str) -> None:
    """Verify validate accepts valid HTTP/HTTPS URLs with hostnames, IPs, and ports."""
    result = HTTPResourceLocator.validate(raw_url)
    assert isinstance(result, HTTPResourceLocator)
    assert result == raw_url

    # Optional context parameter is accepted
    assert HTTPResourceLocator.validate(raw_url, {"ctx": 1}) == raw_url


@pytest.mark.parametrize("invalid_url", [
    "",
    "/relative/path",
    "ftp://example.com/file",
    "javascript:alert(1)",
    "http://",
    "https:///missing-host",
    "http://:8080/missing-host",
    "https://example.com:99999/bad-port",
    "https://example.com:abc/non-numeric-port",
    "ftp://example.com/" + ("x" * 200),  # Triggers 128-char truncation in error message
])
def test_http_resource_locator_validate_invalid_raises_value_error(
    invalid_url: str,
) -> None:
    """Verify validate rejects unsupported schemes, missing hosts, and invalid ports."""
    expected_prefix = f"Not a valid URL: {invalid_url[:128]}"
    with pytest.raises(ValueError) as exc_info:
        HTTPResourceLocator.validate(invalid_url)
    assert str(exc_info.value) == expected_prefix


def test_http_resource_locator_pydantic_python_and_json_validation() -> None:
    """Verify Pydantic validation (Python, JSON, is_instance, max_length) and serialization."""
    class EndpointModel(BaseModel):
        url: HTTPResourceLocator

    model = EndpointModel.model_validate({"url": "  https://example.com/api  "})
    assert isinstance(model.url, HTTPResourceLocator)
    assert model.url == "https://example.com/api"

    from_json = EndpointModel.model_validate_json('{"url": "http://example.com/v1"}')
    assert isinstance(from_json.url, HTTPResourceLocator)
    assert from_json.url == "http://example.com/v1"

    # Existing instance passes is_instance_schema shortcut
    adapter = TypeAdapter(HTTPResourceLocator)
    existing = HTTPResourceLocator("https://example.com")
    assert adapter.validate_python(existing) is existing

    # Exceeding max_length=2048 or passing invalid URL fails ValidationError
    too_long = "https://example.com/" + ("a" * 2048)
    for bad_input in (too_long, "ftp://example.com", 123, None):
        with pytest.raises(ValidationError):
            EndpointModel.model_validate({"url": bad_input})

    dumped = model.model_dump()
    assert dumped == {"url": "https://example.com/api"}
    assert type(dumped["url"]) is str
    assert model.model_dump_json() == '{"url":"https://example.com/api"}'


def test_http_resource_locator_parts_is_cached() -> None:
    """Verify parts returns a cached ParseResult with parsed URL components."""
    url = HTTPResourceLocator("https://example.com:8080/items?a=1#top")

    first = url.parts
    second = url.parts
    assert first is second
    assert first.scheme == "https"
    assert first.hostname == "example.com"
    assert first.port == 8080
    assert first.path == "/items"
    assert first.query == "a=1"
    assert first.fragment == "top"


def test_http_resource_locator_query_property() -> None:
    """Verify query collapses single values to strings and keeps multi-values as lists."""
    no_query = HTTPResourceLocator("https://example.com/path")
    assert no_query.query == {}

    with_params = HTTPResourceLocator("https://example.com/search?q=python&tag=a&tag=b")
    assert with_params.query == {
        "q": "python",
        "tag": ["a", "b"],
    }


@pytest.mark.parametrize("url_str, base_str, expected", [
    # Matching authority with empty base path
    ("https://example.com/anything", "https://example.com", True),
    ("https://example.com/anything", "https://example.com/", True),
    ("https://example.com", "https://example.com", True),
    # Case-insensitive host/scheme comparison
    ("https://example.com/api/v1", "HTTPS://EXAMPLE.COM/api", True),
    # Exact path match and nested subpath
    ("https://example.com/api", "https://example.com/api", True),
    ("https://example.com/api/v1", "https://example.com/api", True),
    ("https://example.com/api/v1", "https://example.com/api/", True),
    # Path segment boundary protection (must not match partial segment names)
    ("https://example.com/api2", "https://example.com/api", False),
    ("https://example.com/api-docs", "https://example.com/api", False),
    # Authority and scheme mismatches (must not match lookalike domains)
    ("https://example.com.evil.com/api", "https://example.com", False),
    ("http://example.com/api", "https://example.com/api", False),
    ("https://example.com/api", "/api", False),
])
def test_http_resource_locator_is_subpath(
    url_str: str,
    base_str: str,
    expected: bool,
) -> None:
    """Verify is_subpath enforces scheme, authority, and path-segment boundaries."""
    url = HTTPResourceLocator(url_str)
    assert url.is_subpath(base_str) is expected


def test_http_resource_locator_with_query_preserves_type_and_components() -> None:
    """Verify with_query updates/adds query parameters while preserving subclass type."""
    class CustomLocator(HTTPResourceLocator):
        pass

    base = CustomLocator("https://example.com/search?q=old&keep=1#results")
    updated = base.with_query(q="new", page=2, tag=["x", "y"])

    assert isinstance(updated, CustomLocator)
    assert updated.parts.scheme == "https"
    assert updated.parts.netloc == "example.com"
    assert updated.parts.path == "/search"
    assert updated.parts.fragment == "results"
    assert updated.query == {
        "q": "new",
        "keep": "1",
        "page": "2",
        "tag": ["x", "y"],
    }

    # Updating a URL that originally had no query string
    plain = HTTPResourceLocator("https://example.com/items")
    with_added: Any = plain.with_query(limit=10)
    assert isinstance(with_added, HTTPResourceLocator)
    assert with_added == "https://example.com/items?limit=10"


def test_http_resource_locator_max_length_boundary() -> None:
    """Verify URLs up to 2048 characters succeed and longer URLs fail in Python and JSON."""
    adapter = TypeAdapter(HTTPResourceLocator)
    prefix = "https://example.com/"

    exact_max_url = prefix + ("a" * (2048 - len(prefix)))
    assert len(exact_max_url) == 2048

    valid_py = adapter.validate_python(exact_max_url)
    assert isinstance(valid_py, HTTPResourceLocator)
    assert valid_py == exact_max_url

    valid_json = adapter.validate_json(f'"{exact_max_url}"')
    assert isinstance(valid_json, HTTPResourceLocator)
    assert valid_json == exact_max_url

    too_long_url = prefix + ("a" * (2049 - len(prefix)))
    assert len(too_long_url) == 2049

    with pytest.raises(ValidationError) as py_exc:
        adapter.validate_python(too_long_url)
    assert any(err["type"] == "string_too_long" for err in py_exc.value.errors())

    with pytest.raises(ValidationError) as json_exc:
        adapter.validate_json(f'"{too_long_url}"')
    assert any(err["type"] == "string_too_long" for err in json_exc.value.errors())