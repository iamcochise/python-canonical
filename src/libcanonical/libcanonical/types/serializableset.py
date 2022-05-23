from typing import Any
from typing import TypeVar
from typing import get_args

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema
from pydantic_core import core_schema


T = TypeVar('T')


class SerializableSet(set[T]):
    __module__: str = 'libcanonical.types'

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        _: Any,
        handler: GetCoreSchemaHandler,
    ) -> CoreSchema:
        args = get_args(_)
        items_schema = handler.generate_schema(args[0]) if args else None
        return core_schema.no_info_after_validator_function(
            cls,
            core_schema.set_schema(items_schema=items_schema),
            serialization=core_schema.plain_serializer_function_ser_schema(
                list,
                return_schema=core_schema.list_schema(items_schema=items_schema),
            ),
        )