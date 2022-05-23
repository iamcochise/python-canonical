from typing import Any

from pydantic_core import CoreSchema
from pydantic_core import core_schema
from pydantic.json_schema import JsonSchemaValue
from pydantic import GetJsonSchemaHandler

from libcanonical.utils.encoding import b64decode_json
from libcanonical.utils.encoding import b64encode_json

__all__: list[str] = [
    'Base64JSON'
]


class Base64JSON(dict[str, Any]):
    __module__: str = 'libcanonical.types'

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.str_schema(),
            python_schema=core_schema.chain_schema([
                core_schema.is_instance_schema(str),
                core_schema.no_info_plain_validator_function(b64decode_json),
                core_schema.is_instance_schema(dict),
                core_schema.no_info_plain_validator_function(cls),
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(cls.serialize)
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return handler(core_schema.str_schema())

    @staticmethod
    def serialize(value: dict[str, Any]) -> str:
        """Serialize a dictionary to base64-encoded JSON bytes, or empty bytes if empty."""
        return b64encode_json(value or {}, encoder=str)