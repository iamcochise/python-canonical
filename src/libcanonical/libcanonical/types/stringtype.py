from collections.abc import Sequence
import re
from typing import Any
from typing import ClassVar
from typing import Self

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from pydantic_core import core_schema


class StringType(str):
    """Base class for string types."""

    __module__: str = 'libcanonical.types'
    lowercase: bool = False
    description: ClassVar[str | None] = None
    max_length: int | None = None
    min_length: int | None = None
    openapi_title: str | None = None
    openapi_format: str | None = None
    patterns: re.Pattern[Any] | Sequence[re.Pattern[Any]] = ()
    pattern: re.Pattern[str] | None = None
    strip_whitespace: bool = True

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        from_str_schema = core_schema.chain_schema([
            cls.__default_schema__(),
            core_schema.no_info_plain_validator_function(cls.transform),
            core_schema.no_info_plain_validator_function(cls.validate),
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
        schema = handler(cls.__default_schema__())
        schema['title'] = (
            cls.openapi_title if cls.openapi_title is not None else cls.__name__
        )
        if cls.description is not None:
            schema['description'] = cls.description
        if cls.openapi_format is not None:
            schema['format'] = cls.openapi_format
        return schema

    @classmethod
    def __default_schema__(cls) -> CoreSchema:
        return core_schema.str_schema(
            max_length=cls.max_length,
            min_length=cls.min_length,
            pattern=cls.pattern,
            strip_whitespace=cls.strip_whitespace,
            to_lower=cls.lowercase,
        )

    @classmethod
    def transform(cls, v: str) -> str:
        return v

    @classmethod
    def validate(cls, v: str) -> Self:
        return cls(v)

    @classmethod
    def validate_pattern(cls, v: Any, _: Any = None) -> str:
        if not isinstance(v, str):
            raise ValueError(f"{cls.__name__} must be instantiated from a string type.")
        patterns = cls.patterns
        if isinstance(patterns, re.Pattern):
            patterns = (patterns,)
        for pattern in patterns:
            if not pattern.match(v):
                raise ValueError(f"not a valid {cls.__name__}.")
        return v

    def __new__(cls, object: object) -> Self:
        self = super().__new__(cls, object=object)
        self.type_post_init()
        return self

    def type_post_init(self) -> None:
        pass

    def __repr__(self) -> str:  # pragma: no cover
        return f'<{type(self).__name__}: {str(self)}>'