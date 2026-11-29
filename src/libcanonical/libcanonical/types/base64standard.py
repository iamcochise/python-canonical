import base64
from typing import TypeVar

import pydantic

from .base64 import Base64


__all__: list[str] = [
    'StandardBase64'
]

E = TypeVar('E')


class StandardBase64(Base64):
    type_name = 'StandardBase64'

    @classmethod
    def _b64decode(cls, value: bytes | str, decoder: type[E] = bytes) -> E:
        adapter = pydantic.TypeAdapter(decoder)
        return adapter.validate_python(base64.b64decode(value))

    @classmethod
    def _b64encode(
        cls,
        buf: bytes | str,
        encoding: str = 'utf-8',
        encoder: type[E] = bytes
    ) -> E:
        adapter = pydantic.TypeAdapter(encoder)
        if isinstance(buf, str):
            buf = str.encode(buf, encoding=encoding)
        return adapter.validate_python(base64.b64encode(buf))