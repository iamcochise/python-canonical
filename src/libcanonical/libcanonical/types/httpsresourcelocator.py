from .httpresourcelocator import HTTPResourceLocator


__all__: list[str] = [
    'HTTPSResourceLocator'
]


class HTTPSResourceLocator(HTTPResourceLocator):
    protocols = {'https'}