from typing import Any
from typing import Generic
from typing import Self
from typing import TypeVar

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from pydantic_core import core_schema

from libcanonical.utils import import_symbol

T = TypeVar('T')


class PythonSymbol(Generic[T]):
    __module__: str = 'libcanonical.types'
    qualname: str
    value: T

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        from_str_schema = core_schema.chain_schema([
            core_schema.str_schema(max_length=128),
            core_schema.no_info_plain_validator_function(cls.fromqualname),
        ])
        return core_schema.json_or_python_schema(
            json_schema=from_str_schema,
            python_schema=core_schema.union_schema([
                core_schema.is_instance_schema(cls),
                from_str_schema,
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(str),
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler,
    ) -> JsonSchemaValue:
        return handler(core_schema.str_schema(max_length=128))

    @classmethod
    def fromqualname(cls, qualname: str) -> Self:
        try:
            return cls(
                qualname,
                symbol=import_symbol(qualname),
            )
        except ImportError as e:
            raise ValueError(f'Unknown Python symbol: {repr(qualname)}') from e

    def __init__(self, qualname: str, symbol: T) -> None:
        self.qualname = qualname
        self.value = symbol

    def __str__(self) -> str:
        return self.qualname