from typing import Any
from typing import Callable
from typing import Generic
from typing import TypeVar


C = TypeVar('C')
T = TypeVar('T')


class _classproperty(Generic[T]):
    func: Callable[..., T]

    def __init__(self, func: Any):
        self.func = func # type: ignore

    def __get__(self, _: Any, cls: Any) -> T:
        return self.func(cls)


def classproperty(
    func: Callable[..., T]
) -> _classproperty[T]:
    """Allows the declaration of properties on classes."""
    return _classproperty(func)