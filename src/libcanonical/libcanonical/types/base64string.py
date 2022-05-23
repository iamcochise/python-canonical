from typing import Any
from typing import ClassVar
from typing import TypeVar

from pydantic_core import CoreSchema
from pydantic_core import core_schema
from pydantic.json_schema import JsonSchemaValue
from pydantic import GetJsonSchemaHandler

from libcanonical.utils.encoding import b64decode
from libcanonical.utils.encoding import b64encode


__all__: list[str] = [
    'Base64String'
]

T = TypeVar('T', bound='Base64String')


class Base64String(bytes):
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
                core_schema.is_instance_schema(cls),
                core_schema.chain_schema([
                    core_schema.is_instance_schema(str),
                    core_schema.no_info_plain_validator_function(cls.fromb64),
                    core_schema.bytes_schema(
                        max_length=cls.max_length,
                        min_length=cls.min_length
                    ),
                    core_schema.no_info_plain_validator_function(cls)
                ])
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(str)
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
    def b64decode(cls, value: bytes | str):
        """Decode a base64-encoded bytes or string value into raw bytes."""
        return b64decode(value)

    @classmethod
    def b64encode(cls, value: bytes | str) -> str:
        """Encode raw bytes or a string into a base64-encoded string."""
        return b64encode(value, encoder=str)

    @classmethod
    def fromb64(cls, value: bytes | str):
        """Create a Base64String instance by decoding a base64-encoded value."""
        return cls(b64decode(value))

    @classmethod
    def validate(cls, instance: T) -> T: # pragma: no cover
        """Validate and return the given Base64String instance."""
        return instance

    def is_empty(self):
        """Return True if the byte sequence is empty, otherwise False."""
        return not bool(self)

    def urlencode(self):
        """Return the base64-encoded representation of the value."""
        return b64encode(self)

    def __str__(self):
        return b64encode(self, encoder=str)

    def __repr__(self): # pragma: no cover
        return str(self)