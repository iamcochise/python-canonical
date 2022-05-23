import re
from typing import Any
from typing import Self

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from pydantic_core import core_schema

from libcanonical.utils.encoding import b64decode_int
from libcanonical.utils.encoding import b64encode_int


__all__: list[str] = [
    'Base64Int'
]

_BASE64_RE = re.compile(r'^(?:[A-Za-z0-9+/]+={0,2}|[A-Za-z0-9_-]+={0,2}|)$')


class Base64Int(int):
    """Pydantic-compatible ``int`` subtype deserialized from base64 strings/bytes and serialized to ASCII base64."""

    __module__: str = 'libcanonical.types'

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        from_str_schema = core_schema.chain_schema([
            core_schema.str_schema(),
            core_schema.no_info_plain_validator_function(cls.b64decode)
        ])
        return core_schema.json_or_python_schema(
            json_schema=from_str_schema,
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(cls),
                core_schema.no_info_plain_validator_function(cls.b64decode)
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(
                cls.b64encode
            )
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return handler(core_schema.str_schema())

    @classmethod
    def b64decode(cls, value: Any) -> Self:
        """Decode a base64-encoded ``bytes``/``str`` or wrap an ``int`` as ``Base64Int``.

        :param value: Base64-encoded ``bytes`` or ``str``, or a plain non-bool ``int``.
        :raises ValueError: If ``value`` has an unsupported type or invalid base64 content.
        :return: A ``Base64Int`` instance.
        """
        if isinstance(value, bool):
            raise ValueError('Boolean cannot be decoded as Base64Int.')
        if isinstance(value, int):
            return cls(value)
        if isinstance(value, bytes):
            try:
                raw = value.decode('ascii')
            except UnicodeDecodeError as e:
                raise ValueError('Invalid base64-encoded integer.') from e
        elif isinstance(value, str):
            raw = value
        else:
            raise ValueError(
                f'Base64Int must be instantiated from bytes, str, or int, got {type(value).__name__}.'
            )

        if not _BASE64_RE.fullmatch(raw):
            raise ValueError('Invalid base64-encoded integer.')

        try:
            decoded = b64decode_int(value)
        except (ValueError, TypeError) as e:
            raise ValueError('Invalid base64-encoded integer.') from e
        return cls(decoded)

    @classmethod
    def b64encode(cls, value: int) -> str:
        """Encode an integer into an ASCII base64 string.

        :param value: The integer value to encode.
        :return: ASCII base64-encoded string representation.
        """
        return b64encode_int(value).decode('ascii')