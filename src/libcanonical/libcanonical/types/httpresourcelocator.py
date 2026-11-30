import functools
import ipaddress
from typing import Any
from typing import ClassVar
from typing import Self
import urllib.parse

import pydantic

from .domainname import DomainName
from .stringtype import StringType


class HTTPResourceLocator(StringType):
    """Pydantic-compatible string type representing an HTTP or HTTPS URL (RFC 3986 / RFC 9110)."""

    __module__: str = 'libcanonical.types'
    max_length: int | None = 2048
    protocols: set[str] = {'http', 'https'}
    description: ClassVar[str | None] = (
        "An RFC HTTP resource locator, defined in RFC 3986 and RFC 9110, "
        "is a Uniform Resource Locator (URL) that specifies the location "
        "of a resource on the web, consisting of a scheme (http or https), "
        "an authority (domain or IP), an optional port, a path, an optional "
        "query, and an optional fragment (e.g., `https://example.com:8080/pa"
        "th?query=1#section`)."
    )

    @functools.cached_property
    def parts(self) -> urllib.parse.ParseResult:
        """Return the cached ``urllib.parse.ParseResult`` for this URL."""
        return urllib.parse.urlparse(str(self))

    @classmethod
    def validate(cls, v: str, _: Any = None) -> Self:
        """Validate that ``v`` is an HTTP/HTTPS URL with a valid authority and port.

        :param v: The raw URL string to validate.
        :param _: Optional Pydantic validation context (unused).
        :raises ValueError: If the scheme, authority, hostname, or port is invalid.
        :return: A validated ``HTTPResourceLocator`` instance.
        """
        p = urllib.parse.urlparse(v)
        if p.scheme not in cls.protocols or not p.netloc or not p.hostname:
            raise ValueError(f"Not a valid URL: {v[:128]}")
        try:
            _ = p.port
        except ValueError as e:
            raise ValueError(f"Not a valid URL: {v[:128]}") from e
        adapter = pydantic.TypeAdapter(DomainName | ipaddress.IPv4Address | ipaddress.IPv6Address)
        adapter.validate_python(p.hostname)
        return cls(v)

    @property
    def query(self) -> dict[str, str | list[str]]:
        """Return parsed query parameters, collapsing single-item lists to strings."""
        values: dict[str, str | list[str]] = {}
        for name, raw_values in urllib.parse.parse_qs(self.parts.query).items():
            values[name] = raw_values[0] if len(raw_values) == 1 else raw_values
        return values

    def is_subpath(self, value: str) -> bool:
        """Return whether this URL shares the authority of ``value`` and falls under its path.

        :param value: Base URL prefix to compare against.
        :return: ``True`` if scheme, authority, and path segment prefix match; else ``False``.
        """
        base = urllib.parse.urlparse(value)
        if (self.parts.scheme, self.parts.netloc.lower()) != (
            base.scheme,
            base.netloc.lower(),
        ):
            return False
        base_path = base.path.rstrip('/')
        self_path = self.parts.path
        if not base_path:
            return True
        return self_path == base_path or self_path.startswith(f'{base_path}/')

    def with_query(self, **kwargs: Any) -> Self:
        """Return a new URL instance with query parameters updated from ``kwargs``.

        :param kwargs: Query parameter names and values (single values or sequences).
        :return: A new URL instance of the same type with the updated query string.
        """
        p = list(self.parts)
        q: dict[str, Any] = dict(urllib.parse.parse_qs(p[4]))
        q.update(kwargs)
        p[4] = urllib.parse.urlencode(q, doseq=True)
        return type(self)(urllib.parse.urlunparse(p))