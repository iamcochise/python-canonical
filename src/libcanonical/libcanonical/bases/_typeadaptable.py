from typing import TypeVar

import pydantic

from libcanonical.code import classproperty


T = TypeVar('T')


class TypeAdaptable:

    @classproperty
    def adapter(cls: T) -> pydantic.TypeAdapter[T]:
        return pydantic.TypeAdapter(cls)