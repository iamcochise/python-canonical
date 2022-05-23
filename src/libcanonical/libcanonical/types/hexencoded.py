from typing import Any
from typing import Self

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from pydantic_core import core_schema

from libcanonical.bases import TypeAdaptable


__all__: list[str] = [
    'HexEncoded',
]


class HexEncoded(bytes, TypeAdaptable):
    """Pydantic-compatible ``bytes`` subtype accepting and serializing ``0x``-prefixed hex strings."""

    __module__: str = 'libcanonical.types'

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        from_str_schema = core_schema.chain_schema([
            core_schema.str_schema(),
            core_schema.no_info_plain_validator_function(cls.fromstring),
            core_schema.no_info_plain_validator_function(cls.validate),
        ])
        from_bytes_schema = core_schema.chain_schema([
            core_schema.is_instance_schema(bytes),
            core_schema.no_info_plain_validator_function(cls),
            core_schema.no_info_plain_validator_function(cls.validate),
        ])
        return core_schema.json_or_python_schema(
            json_schema=from_str_schema,
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(cls),
                from_bytes_schema,
                from_str_schema,
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(cls.serialize),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler,
    ) -> JsonSchemaValue:
        return handler(core_schema.str_schema())

    @classmethod
    def fromstring(cls, v: str) -> Self:
        """Parse a hex string (with optional ``0x``/``0X`` prefix) into a ``HexEncoded`` instance.

        :param v: Hexadecimal string representation.
        :raises ValueError: If ``v`` is not valid hexadecimal data.
        :return: A ``HexEncoded`` bytes instance.
        """
        v = v.strip()
        if v.startswith(('0x', '0X')):
            v = v[2:]
        return cls.fromhex(v)

    @classmethod
    def validate(cls, instance: Self) -> Self:
        """Validate a constructed ``HexEncoded`` instance.

        Subclasses may override this hook to enforce additional constraints
        such as fixed byte lengths.

        :param instance: The constructed ``HexEncoded`` instance.
        :return: The validated instance.
        """
        return instance

    def serialize(self) -> str:
        """Serialize the bytes value as a lowercase ``0x``-prefixed hex string.

        :return: Hexadecimal string starting with ``0x``.
        """
        return f"0x{self.hex()}"

    def __repr__(self):
        return self.serialize()