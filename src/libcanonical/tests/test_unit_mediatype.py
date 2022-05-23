from decimal import Decimal
from typing import Optional
import pytest

from libcanonical.utils.http.mediatype import (
    AcceptableType,
    get_best_match,
    get_pattern,
    get_weight,
    parse_header,
)


# --- Tests for AcceptableType ---

@pytest.mark.parametrize("raw_mime, expected_mime, expected_weight", [
    ("text/html", "text/html", Decimal(1)),
    ("application/json; q=0.8", "application/json", Decimal("0.8")),
    ("image/*", "image/*", Decimal(1)),
    ("*/*", "*/*", Decimal(1)),
    ("*", "*", Decimal(1)),
    ("text/plain; charset=utf-8; q=0.5", "text/plain", Decimal("0.5")),
    ("text/xml;q=0.9", "text/xml", Decimal("0.9")),
    ("application/vnd.api+json; q=0.7", "application/vnd.api+json", Decimal("0.7")),
    # Invalid weight falls back to default Decimal(1) when strict=False (default)
    ("text/html; q=.", "text/html", Decimal(1)),
])
def test_acceptable_type_init_valid(
    raw_mime: str,
    expected_mime: str,
    expected_weight: Decimal,
) -> None:
    """Verify valid media types and weights initialize AcceptableType properly."""
    obj = AcceptableType(raw_mime)
    assert obj.mime_type == expected_mime
    assert obj.weight == expected_weight


@pytest.mark.parametrize("invalid_mime", [
    "invalid_mime_type",  # Missing slash
    "text/html/extra",    # Too many slashes
    "",                   # Empty string
    "/html",              # Missing major type
    "text/",              # Missing minor type
    "*/html",             # Wildcard major type with concrete minor type
    "text/html ; q=0.5",  # Trailing whitespace before semicolon fails regex
])
def test_acceptable_type_init_invalid_raises_value_error(invalid_mime: str) -> None:
    """Verify invalid media type strings raise a ValueError."""
    with pytest.raises(ValueError, match="is not a valid mime type"):
        AcceptableType(invalid_mime)


@pytest.mark.parametrize("acceptable, target, expected", [
    ("text/html", "text/html", True),
    ("text/html", "application/json", False),
    ("application/vnd.api+json", "application/vnd.api+json", True),
    ("image/*", "image/png", True),
    ("image/*", "text/html", False),
    ("*/*", "application/xml", True),
    ("*", "text/plain", True),
    ("*/*", "invalid", False),
])
def test_acceptable_type_matches(acceptable: str, target: str, expected: bool) -> None:
    """Verify pattern matching for exact, subtype wildcard, and full wildcard types."""
    obj = AcceptableType(acceptable)
    assert bool(obj.matches(target)) is expected


def test_acceptable_type_str_and_repr() -> None:
    """Verify string and repr representations with and without non-default weights."""
    obj1 = AcceptableType("text/html")
    assert str(obj1) == "text/html"
    assert repr(obj1) == "<AcceptableType text/html>"

    obj2 = AcceptableType("application/json; q=0.75")
    assert str(obj2) == "application/json; q=0.75"
    assert repr(obj2) == "<AcceptableType application/json; q=0.75>"

    # Verify weight formatting pads to two decimal places (%0.2f)
    obj3 = AcceptableType("text/plain; q=0.5")
    assert str(obj3) == "text/plain; q=0.50"


def test_acceptable_type_equality() -> None:
    """Verify equality comparisons between AcceptableType instances and other types."""
    obj1 = AcceptableType("text/html; q=0.8")
    obj2 = AcceptableType("text/html; q=0.8")
    obj3 = AcceptableType("text/html; q=1.0")
    obj4 = AcceptableType("application/json; q=0.8")

    assert obj1 == obj2
    assert obj1 != obj3
    assert obj1 != obj4

    # Non-AcceptableType comparisons should return NotImplemented (evaluate to !=)
    assert obj1 != "text/html; q=0.8"


def test_acceptable_type_less_than() -> None:
    """Verify ordering comparisons based on weight and TypeError on incompatible types."""
    obj_low = AcceptableType("text/html; q=0.2")
    obj_high = AcceptableType("text/html; q=0.8")

    assert obj_low < obj_high
    assert not (obj_high < obj_low)

    # Non-AcceptableType comparisons should return NotImplemented (raise TypeError)
    with pytest.raises(TypeError):
        _ = obj_low < "text/html"  # type: ignore[operator]


# --- Tests for get_best_match ---

@pytest.mark.parametrize("header, available, expected", [
    # Exact match
    ("text/html", ["text/html", "application/json"], "text/html"),
    # Priority ordering based on q-weight
    ("text/html;q=0.5, application/json;q=0.9", ["text/html", "application/json"], "application/json"),
    # Subtype wildcard fallback
    ("image/*", ["text/html", "image/png"], "image/png"),
    # Full wildcards (*/* and *)
    ("*/*", ["application/xml"], "application/xml"),
    ("*", ["application/xml"], "application/xml"),
    # Typical browser-like complex Accept header
    (
        "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        ["application/json", "application/xml"],
        "application/xml",
    ),
    # No matching media types
    ("text/html", ["application/json", "image/png"], None),
    # Empty available types
    ("*/*", [], None),
    # Header with an invalid item still matches valid subsequent items
    ("invalid-mime, application/json", ["application/json"], "application/json"),
])
def test_get_best_match(header: str, available: list[str], expected: Optional[str]) -> None:
    """Verify selecting the highest-priority supported media type from an Accept header."""
    assert get_best_match(header, available) == expected


# --- Tests for parse_header ---

def test_parse_header_sorting() -> None:
    """Verify parsed media types are sorted by weight in descending order."""
    header = "text/html;q=0.5, application/json;q=1.0, text/plain;q=0.1"
    parsed = parse_header(header)

    assert len(parsed) == 3
    assert parsed[0].mime_type == "application/json"
    assert parsed[1].mime_type == "text/html"
    assert parsed[2].mime_type == "text/plain"


def test_parse_header_skips_invalid_mime_and_defaults_invalid_weight() -> None:
    """Verify invalid mime types are skipped while invalid weights default to 1."""
    header = "text/html;q=0.5, totally/invalid/mime, application/xml; q=., application/json;q=0.8"
    parsed = parse_header(header)

    # 'totally/invalid/mime' is skipped; 'application/xml; q=.' defaults to weight 1
    assert len(parsed) == 3
    assert parsed[0] == AcceptableType("application/xml")
    assert parsed[1] == AcceptableType("application/json; q=0.8")
    assert parsed[2] == AcceptableType("text/html; q=0.5")


# --- Tests for get_weight ---

@pytest.mark.parametrize("tail, expected", [
    ("; q=0.8", Decimal("0.8")),
    (";q=1.0", Decimal("1.0")),
    ("q=0.1", Decimal("0.1")),
    ("; charset=utf-8; q=0.5", Decimal("0.5")),
    ("; q=0.9; level=1", Decimal("0.9")),
    # Missing q parameter defaults to Decimal(1)
    ("; charset=utf-8", Decimal(1)),
    ("", Decimal(1)),
])
def test_get_weight_valid(tail: str, expected: Decimal) -> None:
    """Verify extracting valid q-weights and defaulting to 1 when absent."""
    assert get_weight(tail) == expected


@pytest.mark.parametrize("invalid_tail", [
    "; q=.",
    "; q=-",
    "; q=1..2",
    "; q=1-0",
])
def test_get_weight_invalid_non_strict_returns_default(invalid_tail: str) -> None:
    """Verify invalid q-weights fall back to Decimal(1) when strict=False."""
    assert get_weight(invalid_tail) == Decimal(1)
    assert get_weight(invalid_tail, strict=False) == Decimal(1)


@pytest.mark.parametrize("invalid_tail", [
    "; q=.",
    "; q=-",
    "; q=1..2",
    "; q=1-0",
])
def test_get_weight_invalid_strict_raises_value_error(invalid_tail: str) -> None:
    """Verify invalid q-weights raise a ValueError when strict=True."""
    with pytest.raises(ValueError, match="Invalid weight:"):
        get_weight(invalid_tail, strict=True)


# --- Tests for get_pattern ---

def test_get_pattern_all_wildcard() -> None:
    """Verify '*' and '*/*' return a pattern matching any valid media type."""
    pattern = get_pattern("*")
    assert pattern.match("application/json")
    assert pattern.match("text/html")

    pattern2 = get_pattern("*/*")
    assert pattern2.match("image/png")


def test_get_pattern_major_wildcard() -> None:
    """Verify 'major/*' matches any subtype under that major type only."""
    pattern = get_pattern("image/*")
    assert pattern.match("image/png")
    assert pattern.match("image/svg+xml")
    assert not pattern.match("text/html")


def test_get_pattern_exact_match() -> None:
    """Verify concrete media types match only the exact string (escaping regex chars)."""
    pattern = get_pattern("application/vnd.api+json")
    assert pattern.match("application/vnd.api+json")
    assert not pattern.match("application/vndXapi+json")
    assert not pattern.match("application/vnd.api+jsonl")