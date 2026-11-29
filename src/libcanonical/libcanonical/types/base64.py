import json
from typing import Any
from typing import ClassVar
from typing import TypeVar

from pydantic_core import CoreSchema
from pydantic_core import core_schema
from pydantic.json_schema import JsonSchemaValue
from pydantic import GetJsonSchemaHandler

from libcanonical.bases import TypeAdaptable
from libcanonical.utils.encoding import b64decode
from libcanonical.utils.encoding import b64encode
from libcanonical.utils.encoding import bytes_to_number


__all__: list[str] = [
    'Base64'
]

T = TypeVar('T', bound='Base64')
E = TypeVar('E')


class Base64(bytes, TypeAdaptable):
    """A :mod:`pydantic` type validating and serializing an URL-encoded Base64-string."""
    __module__: str = 'libcanonical.types'
    description: ClassVar[str | None] = 'A string containing a base64-encoded value.'
    type_name: ClassVar[str | None] = 'Base64'
    max_length: ClassVar[int | None] = None
    min_length: ClassVar[int | None] = None

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.no_info_plain_validator_function(cls.fromb64),
            python_schema=core_schema.union_schema([
                core_schema.chain_schema([
                    core_schema.is_instance_schema(cls),
                    core_schema.bytes_schema(
                        max_length=cls.max_length,
                        min_length=cls.min_length
                    ),
                    core_schema.no_info_plain_validator_function(cls)
                ]),
                core_schema.chain_schema([
                    core_schema.is_instance_schema(str),
                    core_schema.no_info_plain_validator_function(cls.fromb64),
                    core_schema.bytes_schema(
                        max_length=cls.max_length,
                        min_length=cls.min_length
                    ),
                    core_schema.no_info_plain_validator_function(cls)
                ]),
                core_schema.chain_schema([
                    core_schema.is_instance_schema(int),
                    core_schema.no_info_plain_validator_function(cls.fromint),
                    core_schema.bytes_schema(
                        max_length=cls.max_length,
                        min_length=cls.min_length
                    ),
                    core_schema.no_info_plain_validator_function(cls)
                ]),
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(str),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        schema = handler(core_schema.str_schema())
        if cls.description:
            schema['description'] = cls.description
        if cls.type_name:
            schema['title'] = cls.type_name
        return schema

    @classmethod
    def _b64decode(cls, value: bytes | str, decoder: type[E] = bytes) -> E:
        return b64decode(value, decoder=decoder)

    @classmethod
    def _b64encode(
        cls,
        buf: bytes | str,
        encoding: str = 'utf-8',
        encoder: type[E] = bytes
    ) -> E:
        return b64encode(buf, encoding=encoding, encoder=encoder)

    @classmethod
    def b64decode(cls, value: bytes | str):
        return cls._b64decode(value)

    @classmethod
    def b64encode(cls, value: bytes | str) -> str:
        return  cls._b64encode(value, encoder=str)

    @classmethod
    def fromint(cls, value: int):
        return cls(int.to_bytes(value, max(1, (value if value >= 0 else value).bit_length() + 8) // 8, 'big'))

    @classmethod
    def fromb64(cls, value: bytes | str):
        return cls(cls._b64decode(value))

    @classmethod
    def fromdict(cls, value: dict[str, Any]):
        return cls(str.encode(json.dumps(value), 'utf-8'))

    @classmethod
    def fromstring(cls, value: str):
        return cls(str.encode(value))

    @classmethod
    def validate(cls, instance: T) -> T: # pragma: no cover
        return instance

    def is_empty(self):
        return not bool(self)

    def urlencode(self):
        return self._b64encode(self)

    def __str__(self):
        return self._b64encode(self, encoder=str)

    def __int__(self):
        return bytes_to_number(self)

    def __repr__(self): # pragma: no cover
        return str(self)