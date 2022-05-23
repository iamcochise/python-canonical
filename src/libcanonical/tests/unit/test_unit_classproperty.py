import pytest

from libcanonical.code import classproperty


class BaseSample:
    prefix = 'base'

    @classproperty
    def description(cls) -> str:
        """Return a description based on the accessed class."""
        return f'{cls.prefix}:{cls.__name__}' # type: ignore

    @classproperty
    def failing(cls) -> str:
        """Raise an error to verify exception propagation."""
        raise RuntimeError(f'boom:{cls.__name__}') # type: ignore


class SubSample(BaseSample):
    prefix = 'sub'


def test_classproperty_access_on_class_and_instance():
    assert BaseSample.description == 'base:BaseSample'
    assert BaseSample().description == 'base:BaseSample'


def test_classproperty_resolves_subclass():
    assert SubSample.description == 'sub:SubSample'
    assert SubSample().description == 'sub:SubSample'


def test_classproperty_evaluates_dynamically():
    class DynamicSample:
        count = 0

        @classproperty
        def next_count(cls) -> int:
            cls.count += 1
            return cls.count

    assert DynamicSample.next_count == 1
    assert DynamicSample.next_count == 2
    assert DynamicSample().next_count == 3


def test_classproperty_propagates_exceptions():
    with pytest.raises(RuntimeError, match='boom:BaseSample'):
        _ = BaseSample.failing

    with pytest.raises(RuntimeError, match='boom:SubSample'):
        _ = SubSample().failing