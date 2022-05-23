import os
import pathlib
from typing import Any
from typing import ClassVar
from typing import TypeVar
from typing import get_args
from typing import get_origin

from pydantic import GetCoreSchemaHandler
from pydantic_core import CoreSchema
from pydantic_core import PydanticUndefined
from pydantic_core import core_schema


__all__: list[str] = [
    'ColonSeparatedList',
    'PosixSearchPath'
]


T = TypeVar('T')


class ColonSeparatedList(list[T]):
    """Pydantic field type deserializing colon-separated strings or lists into a ``list`` and serializing to a colon-separated string."""

    __module__: str = 'libcanonical.types'
    default: ClassVar[Any] = PydanticUndefined

    @classmethod
    def _default(cls) -> Any:
        return cls.default

    @classmethod
    def _split(cls, value: str) -> list[str]:
        if value == '':
            return []
        return value.split(':')

    @classmethod
    def _resolve_item_type(cls, source_type: Any) -> Any: # pragma: no cover
        args = get_args(source_type)
        if args:
            return args[0]
        for base in cls.__mro__:
            for orig_base in getattr(base, '__orig_bases__', ()):
                origin = get_origin(orig_base)
                if isinstance(origin, type) and issubclass(origin, ColonSeparatedList):
                    base_args = get_args(orig_base)
                    if base_args and not isinstance(base_args[0], TypeVar):
                        return base_args[0]
        return None

    @classmethod
    def serialize(cls, value: list[Any]) -> str:
        """Serialize a list into a colon-separated string.

        :param value: The list of items to join with ``':'``.
        :return: Colon-separated string representation.
        """
        return ':'.join(str(item) for item in value)

    @classmethod
    def __get_pydantic_core_schema__(
        cls,
        source_type: Any,
        handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        item_type = cls._resolve_item_type(source_type)
        items_schema = handler.generate_schema(item_type) if item_type is not None else None
        from_str_schema = core_schema.chain_schema([
            core_schema.str_schema(),
            core_schema.no_info_plain_validator_function(cls._split),
            core_schema.list_schema(items_schema=items_schema)
        ])
        schema: CoreSchema = core_schema.union_schema(
            [
                from_str_schema,
                core_schema.list_schema(items_schema=items_schema)
            ],
            serialization=core_schema.plain_serializer_function_ser_schema(
                cls.serialize,
                return_schema=core_schema.str_schema()
            )
        )
        default_value = cls._default()
        if default_value is not PydanticUndefined:
            schema = core_schema.with_default_schema(
                schema,
                default=default_value,
                validate_default=True
            )
        return schema


class PosixSearchPath(ColonSeparatedList[pathlib.Path]):
    """Pydantic field type for POSIX search paths (e.g. ``PATH``) deserializing to ``list[pathlib.Path]``."""

    __module__: str = 'libcanonical.types'

    @classmethod
    def _default(cls) -> Any:
        if cls.default is not PydanticUndefined:
            return cls.default
        return os.environ.get('PATH', PydanticUndefined)