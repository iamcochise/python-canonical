from collections import abc
from typing import Any
from typing import Self

from libcanonical.utils import jsonpath
from .stringtype import StringType


class JSONPath(StringType):
    """Pydantic-compatible string type representing a slash-prefixed JSON path."""

    __module__: str = 'libcanonical.types'

    @classmethod
    def validate(cls, v: str, _: Any = None) -> Self:
        """Validate that ``v`` starts with a forward slash and return a ``JSONPath`` instance.

        :param v: The raw JSON path string to validate.
        :param _: Optional Pydantic validation context (unused).
        :raises ValueError: If ``v`` does not start with ``'/'``.
        :return: A validated ``JSONPath`` instance.
        """
        if not v.startswith('/'):
            raise ValueError("A JSON path must start with a slash.")
        return cls(v)

    def get(self, mapping: abc.Mapping[str, Any]) -> Any:
        """Retrieve the value at this JSON path from ``mapping``.

        Returns ``None`` if any key along the path is missing or an intermediate
        value cannot be subscripted with a string key.

        :param mapping: The mapping to query.
        :return: The resolved value, or ``None`` if resolution fails.
        """
        try:
            value = jsonpath(mapping, self)
        except (KeyError, TypeError):
            value = None
        return value