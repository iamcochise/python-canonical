from collections.abc import Iterable
import pytest

from libcanonical.utils.http import MediaTypeSelector


def test_media_type_selector_init_converts_iterable_to_set() -> None:
    """Verify MediaTypeSelector stores allowed types as a deduplicated set."""
    allowed_generator: Iterable[str] = (
        mt for mt in ["application/json", "text/html", "application/json"]
    )
    selector = MediaTypeSelector(allowed_generator)

    assert isinstance(selector.allow, set)
    assert selector.allow == {"application/json", "text/html"}


def test_media_type_selector_init_empty() -> None:
    """Verify MediaTypeSelector initializes cleanly with an empty iterable."""
    selector = MediaTypeSelector([])
    assert selector.allow == set()


def test_media_type_selector_select_none_header_returns_none() -> None:
    """Verify select returns None immediately when the Accept header is None."""
    selector = MediaTypeSelector(["application/json", "text/html"])
    assert selector.select(None) is None


@pytest.mark.parametrize("header, expected", [
    # Exact matches
    ("application/json", "application/json"),
    ("text/html", "text/html"),
    # Priority ordering based on q-weight
    ("text/html;q=0.5, application/json;q=0.9", "application/json"),
    # Equal weights respect the order in the Accept header
    ("text/html, application/json", "text/html"),
    # Subtype wildcard matching a unique allowed type
    ("text/*", "text/html"),
    # No matching types
    ("application/xml", None),
    # Empty or completely invalid Accept header
    ("", None),
    ("invalid-mime", None),
])
def test_media_type_selector_select_matches_and_weights(
    header: str,
    expected: str | None,
) -> None:
    """Verify select delegates to get_best_match and returns the best matching type."""
    selector = MediaTypeSelector(["application/json", "text/html"])
    assert selector.select(header) == expected


def test_media_type_selector_select_wildcard_single_allowed() -> None:
    """Verify wildcard Accept headers deterministically match a single allowed type."""
    selector = MediaTypeSelector(["application/json"])

    assert selector.select("*/*") == "application/json"
    assert selector.select("application/*") == "application/json"


def test_media_type_selector_select_wildcard_multiple_allowed() -> None:
    """Verify wildcard headers return one of the allowed types despite unordered set."""
    allowed = {"application/json", "text/html"}
    selector = MediaTypeSelector(allowed)

    # Because self.allow is an unordered set, any allowed type is a valid match for '*/*'
    result = selector.select("*/*")
    assert result in allowed


def test_media_type_selector_select_empty_allow_returns_none() -> None:
    """Verify select returns None when no media types are allowed."""
    selector = MediaTypeSelector([])
    assert selector.select("*/*") is None