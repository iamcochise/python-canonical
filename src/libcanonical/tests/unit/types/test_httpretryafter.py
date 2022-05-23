import asyncio
import datetime
import logging
from typing import Any
import pytest
from pydantic import BaseModel
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import HTTPRetryAfter


def test_http_retry_after_module_attribute() -> None:
    """Verify HTTPRetryAfter explicitly sets __module__ to libcanonical.types."""
    assert HTTPRetryAfter.__module__ == "libcanonical.types"


def test_http_retry_after_init_variants_and_str() -> None:
    """Verify direct initialization with default, None, naive, and aware datetimes."""
    # Default / None sets nbf to current UTC time (0 seconds remaining)
    default_init = HTTPRetryAfter()
    assert default_init.nbf == default_init.now
    assert default_init.seconds == 0
    assert str(default_init) == str(default_init.nbf)

    explicit_none = HTTPRetryAfter(None)
    assert explicit_none.nbf == explicit_none.now
    assert explicit_none.seconds == 0

    # Naive datetime is treated as UTC without local timezone offset shift
    naive = datetime.datetime(2030, 1, 1, 12, 0, 0)
    from_naive = HTTPRetryAfter(naive)
    assert from_naive.nbf == datetime.datetime(2030, 1, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)

    # Non-UTC aware datetime is converted to UTC
    plus_two = datetime.timezone(datetime.timedelta(hours=2))
    aware = datetime.datetime(2030, 1, 1, 14, 0, 0, tzinfo=plus_two)
    from_aware = HTTPRetryAfter(aware)
    assert from_aware.nbf == datetime.datetime(2030, 1, 1, 12, 0, 0, tzinfo=datetime.timezone.utc)


@pytest.mark.parametrize("header_value, expected_utc", [
    # RFC 9110 IMF-fixdate
    (
        "Fri, 31 Dec 2032 23:59:59 GMT",
        datetime.datetime(2032, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc),
    ),
    # RFC 9110 obsolete RFC 850 format with surrounding OWS
    (
        "  Sunday, 06-Nov-33 08:49:37 GMT  ",
        datetime.datetime(2033, 11, 6, 8, 49, 37, tzinfo=datetime.timezone.utc),
    ),
    # RFC 9110 obsolete ANSI C asctime() format (parsed naive, normalized to UTC)
    (
        "Sun Nov  6 08:49:37 2033",
        datetime.datetime(2033, 11, 6, 8, 49, 37, tzinfo=datetime.timezone.utc),
    ),
    # Explicit numeric timezone offset normalized to UTC
    (
        "Mon, 01 Jan 2035 12:00:00 +0200",
        datetime.datetime(2035, 1, 1, 10, 0, 0, tzinfo=datetime.timezone.utc),
    ),
])
def test_http_retry_after_parses_http_dates(
    header_value: str,
    expected_utc: datetime.datetime,
) -> None:
    """Verify all RFC 9110 HTTP-date formats parse and normalize to UTC."""
    adapter = TypeAdapter(HTTPRetryAfter)
    parsed = adapter.validate_python(header_value)

    assert isinstance(parsed, HTTPRetryAfter)
    assert parsed.nbf == expected_utc
    assert parsed.seconds > 0


def test_http_retry_after_past_http_date_clamps_seconds_to_zero() -> None:
    """Verify an HTTP-date in the past results in 0 remaining seconds."""
    adapter = TypeAdapter(HTTPRetryAfter)
    parsed = adapter.validate_python("Wed, 21 Oct 2015 07:28:00 GMT")

    assert parsed.nbf == datetime.datetime(2015, 10, 21, 7, 28, 0, tzinfo=datetime.timezone.utc)
    assert parsed.seconds == 0


@pytest.mark.parametrize("raw_delay, expected_seconds", [
    ("0", 0),
    ("5", 5),
    ("  120  ", 120),
    (0, 0),
    (15, 15),
])
def test_http_retry_after_parses_delay_seconds(
    raw_delay: str | int,
    expected_seconds: int,
) -> None:
    """Verify RFC 9110 delay-seconds strings and non-negative ints preserve exact seconds."""
    adapter = TypeAdapter(HTTPRetryAfter)
    parsed = adapter.validate_python(raw_delay)

    assert isinstance(parsed, HTTPRetryAfter)
    assert parsed.seconds == expected_seconds


def test_http_retry_after_none_header() -> None:
    """Verify None (missing header) validates to an immediate 0-second delay."""
    class ResponseHeaders(BaseModel):
        retry_after: HTTPRetryAfter

    headers = ResponseHeaders.model_validate({"retry_after": None})
    assert isinstance(headers.retry_after, HTTPRetryAfter)
    assert headers.retry_after.seconds == 0


@pytest.mark.parametrize("invalid_header", [
    "",
    "   ",
    "not-a-date",
    "-5",
    "+5",
    "5.5",
    "1_000",
    "²",
    "99999999999999999999",  # OverflowError in timedelta / parsedate
    "x" * 50,                # Triggers 32-char truncation in warning log
])
def test_http_retry_after_invalid_string_logs_warning_and_produces_none(
    invalid_header: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Verify invalid Retry-After strings log a truncated warning and resolve to None (0s delay)."""
    adapter = TypeAdapter(HTTPRetryAfter)
    with caplog.at_level(logging.WARNING, logger=HTTPRetryAfter.logger.name):
        parsed = adapter.validate_python(invalid_header)

    assert isinstance(parsed, HTTPRetryAfter)
    assert parsed.nbf == parsed.now
    assert parsed.seconds == 0
    assert f"Invalid Retry-After value: {invalid_header[:32]}" in caplog.text


@pytest.mark.parametrize("invalid_type", [
    True,
    False,
    -5,
    1.5,
    ["120"],
    {"seconds": 5},
])
def test_http_retry_after_rejects_invalid_non_string_types(invalid_type: Any) -> None:
    """Verify booleans, negative ints, floats, and containers raise ValidationError."""
    adapter = TypeAdapter(HTTPRetryAfter)
    with pytest.raises(ValidationError):
        adapter.validate_python(invalid_type)


def test_http_retry_after_json_validation(caplog: pytest.LogCaptureFixture) -> None:
    """Verify JSON validation parses valid values and produces None with a warning on invalid strings."""
    class ResponseHeaders(BaseModel):
        retry_after: HTTPRetryAfter

    before = datetime.datetime.now(datetime.timezone.utc)
    from_str = ResponseHeaders.model_validate_json('{"retry_after": "10"}')
    assert isinstance(from_str.retry_after, datetime.datetime)
    assert datetime.timedelta(seconds=9) <= (from_str.retry_after - before) <= datetime.timedelta(seconds=11) # type: ignore

    from_int = ResponseHeaders.model_validate_json('{"retry_after": 7}')
    assert isinstance(from_int.retry_after, datetime.datetime)
    assert datetime.timedelta(seconds=6) <= (from_int.retry_after - before) <= datetime.timedelta(seconds=8) # type: ignore

    from_null = ResponseHeaders.model_validate_json('{"retry_after": null}')
    assert from_null.retry_after is None

    with caplog.at_level(logging.WARNING, logger=HTTPRetryAfter.logger.name):
        from_bad_str = ResponseHeaders.model_validate_json('{"retry_after": "bogus"}')
    assert from_bad_str.retry_after is None
    assert "Invalid Retry-After value: bogus" in caplog.text


@pytest.mark.parametrize("nbf_offset, default, max_delay, expected_sleep", [
    (10, None, None, 10.0),    # Uses parsed seconds directly
    (2, 5.0, None, 5.0),       # default overrides smaller seconds
    (10, 5.0, None, 10.0),     # seconds kept when larger than default
    (0, 0.0, None, 0.0),       # default=0.0 is respected (not ignored as falsy)
    (60, None, 15.0, 15.0),    # max_delay caps larger seconds
    (5, None, 15.0, 5.0),      # seconds kept when smaller than max_delay
    (10, None, 0.0, 0.0),      # max_delay=0.0 is respected (not ignored as falsy)
    (0, 8.0, 4.0, 4.0),        # default applied before max_delay cap
    (-10, -2.0, -1.0, 0.0),    # negative bounds clamp to 0.0
])
def test_http_retry_after_delay(
    monkeypatch: pytest.MonkeyPatch,
    nbf_offset: int,
    default: float | None,
    max_delay: float | None,
    expected_sleep: float,
) -> None:
    """Verify delay awaits asyncio.sleep with properly bounded seconds."""
    slept: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    retry = HTTPRetryAfter(None)
    retry.nbf = retry.now + datetime.timedelta(seconds=nbf_offset)

    asyncio.run(retry.delay(default=default, max_delay=max_delay))
    assert slept == [expected_sleep]