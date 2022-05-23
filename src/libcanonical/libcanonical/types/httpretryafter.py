import asyncio
from collections.abc import Coroutine
import datetime
import email.utils
import logging
import math
import re
from typing import Any

from pydantic_core import CoreSchema
from pydantic_core import core_schema

from .httpheadertype import HTTPHeaderType


_DELAY_SECONDS_RE = re.compile(r'^[0-9]+$')


class HTTPRetryAfter(HTTPHeaderType):
    """Pydantic-compatible representation of the HTTP ``Retry-After`` header (RFC 9110)."""

    __module__: str = 'libcanonical.types'
    nbf: datetime.datetime
    logger: logging.Logger = logging.getLogger(__name__)

    @property
    def seconds(self) -> int:
        """Return the remaining delay in whole seconds, rounded up and clamped to 0."""
        remaining = (self.nbf - self.now).total_seconds()
        return max(0, math.ceil(remaining))

    @classmethod
    def _parse_http_date(cls, v: Any) -> datetime.datetime:
        if not isinstance(v, str):
            raise ValueError('HTTP-date must be a string.')
        try:
            dt = email.utils.parsedate_to_datetime(v.strip())
        except (TypeError, ValueError, IndexError, OverflowError) as e:
            raise ValueError('Invalid HTTP-date.') from e
        if dt.tzinfo is None:
            return dt.replace(tzinfo=datetime.timezone.utc)
        return dt.astimezone(datetime.timezone.utc)

    @classmethod
    def _parse_delay_seconds(cls, v: Any) -> datetime.datetime:
        if isinstance(v, bool):
            raise ValueError('Boolean is not a valid delay-seconds value.')
        if isinstance(v, int):
            if v < 0:
                raise ValueError('delay-seconds must be non-negative.')
            seconds = v
        elif isinstance(v, str):
            stripped = v.strip()
            if not _DELAY_SECONDS_RE.fullmatch(stripped):
                raise ValueError('delay-seconds must consist of ASCII digits.')
            seconds = int(stripped)
        else:
            raise ValueError('delay-seconds must be an integer or digit string.')

        try:
            delta = datetime.timedelta(seconds=seconds)
        except OverflowError as e:
            raise ValueError('delay-seconds value overflows datetime range.') from e

        return datetime.datetime.now(datetime.timezone.utc) + delta

    @classmethod
    def _handle_invalid(cls, v: str) -> None:
        cls.logger.warning('Invalid Retry-After value: %s', v[:32])
        return None

    @classmethod
    def __default_schema__(cls) -> CoreSchema: # type: ignore
        """Build the core validation schema for ``Retry-After`` header values."""
        return core_schema.union_schema([
            core_schema.no_info_plain_validator_function(cls._parse_http_date),
            core_schema.no_info_plain_validator_function(cls._parse_delay_seconds),
            core_schema.chain_schema([
                core_schema.str_schema(),
                core_schema.no_info_plain_validator_function(cls._handle_invalid),
            ]),
            core_schema.none_schema(),
        ])

    def __init__(self, nbf: datetime.datetime | None = None) -> None:
        """Initialize the retry timestamp normalized to UTC.

        :param nbf: Not-before timestamp, or ``None`` for immediate retry.
        """
        self.now = datetime.datetime.now(datetime.timezone.utc)
        if nbf is None:
            resolved = self.now
        elif nbf.tzinfo is None:
            resolved = nbf.replace(tzinfo=datetime.timezone.utc)
        else:
            resolved = nbf.astimezone(datetime.timezone.utc)
        self.nbf = resolved

    def delay(
        self,
        default: float | None = None,
        max_delay: float | None = None,
    ) -> Coroutine[Any, Any, None]:
        """Return an ``asyncio.sleep`` coroutine honoring ``default`` and ``max_delay``.

        :param default: Minimum delay in seconds when larger than ``self.seconds``.
        :param max_delay: Upper bound in seconds for the resulting sleep duration.
        :return: Awaitable ``asyncio.sleep`` coroutine.
        """
        num_seconds: float = self.seconds
        if default is not None:
            num_seconds = max(default, num_seconds)
        if max_delay is not None:
            num_seconds = min(num_seconds, max_delay)
        return asyncio.sleep(max(0.0, num_seconds))

    def __str__(self) -> str:  # pragma: no cover
        return str(self.nbf)