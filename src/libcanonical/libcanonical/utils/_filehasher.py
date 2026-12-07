import hashlib
import io
import pathlib
from typing import Awaitable
from typing import IO
from typing import Literal

import anyio


class PolymorphicHasher:
    bufsize: int = 256

    def __init__(
        self,
        alg: Literal['sha1','sha256','sha384','sha512'],
        fp: str | pathlib.Path | IO[bytes] | anyio.AsyncFile[bytes],
        sync: bool | None = None
    ):
        if isinstance(fp, str):
            fp = pathlib.Path(fp)
        self._result = None
        self._alg = alg
        self._fp = fp
        self._sync = sync
        if isinstance(self._fp, pathlib.Path)\
        and any([not self._fp.exists(), not self._fp.is_file()]):
            raise ValueError(f"No such file: {self._fp}")
        if isinstance(fp, anyio.AsyncFile):
            if self._sync:
                raise TypeError("Can not mix async and sync calls.")
            self._sync = False
        if isinstance(fp, io.IOBase):
            if self._sync is False:
                raise TypeError("Can not mix async and sync calls.")
            self._sync = True
        if isinstance(fp, anyio.AsyncFile):
            if self._sync is True:
                raise TypeError("Can not mix async and sync calls.")
            self._sync = False

    def digest(self, sync: bool | None = None) -> bytes:
        if self._result is not None:
            raise TypeError("This instance is already completed.")
        if sync is not None:
            if self._sync is not None:
                raise TypeError("The hasher has already specified a mode.")
            self._sync = sync
        raise NotImplementedError
        must_close = True
        fp = self._fp
        if isinstance(fp, pathlib.Path):
            fp = open(fp, 'rb')
            must_close = True
        if not isinstance(fp, io.IOBase):
            raise TypeError("Can not mix async and sync calls.")
        h = hashlib.new(self._alg)
        try:
            buf = fp.read(self.bufsize)
            while buf:
                h.update(buf)
                buf = fp.read(self.bufsize)
        finally:
            if must_close:
                fp.close()
        return h.digest()

    async def _adigest(self) -> bytes:
        raise NotImplementedError