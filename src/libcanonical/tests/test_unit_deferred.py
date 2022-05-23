from types import SimpleNamespace
from typing import Any
import pytest

# Adjust import path to the module containing Deferred
from libcanonical.utils import Deferred


def test_deferred_does_not_resolve_on_init() -> None:
    """Verify Deferred evaluates lazily and does not call resolve during __init__."""
    calls = 0

    def resolve() -> str:
        nonlocal calls
        calls += 1
        return "value"

    _ = Deferred(resolve)
    assert calls == 0


def test_deferred_str_resolves_once_and_caches() -> None:
    """Verify __str__ invokes resolve once on first access and reuses the cached result."""
    calls = 0

    def resolve() -> int:
        nonlocal calls
        calls += 1
        return 42

    deferred = Deferred(resolve)

    assert str(deferred) == "42"
    assert str(deferred) == "42"
    assert calls == 1


def test_deferred_getattr_resolves_once_and_caches() -> None:
    """Verify __getattr__ invokes resolve once and delegates attributes from cache."""
    calls = 0

    def resolve() -> SimpleNamespace:
        nonlocal calls
        calls += 1
        return SimpleNamespace(name="alice", role="admin")

    deferred = Deferred(resolve)

    assert deferred.name == "alice"
    assert deferred.role == "admin"
    assert calls == 1


def test_deferred_getattr_then_str_shares_cache() -> None:
    """Verify calling __str__ after __getattr__ does not re-evaluate resolve."""
    calls = 0

    def resolve() -> str:
        nonlocal calls
        calls += 1
        return "hello"

    deferred = Deferred(resolve)

    assert deferred.upper() == "HELLO"
    assert str(deferred) == "hello"
    assert calls == 1


def test_deferred_str_then_getattr_shares_cache() -> None:
    """Verify calling __getattr__ after __str__ does not re-evaluate resolve."""
    calls = 0

    def resolve() -> str:
        nonlocal calls
        calls += 1
        return "hello"

    deferred = Deferred(resolve)

    assert str(deferred) == "hello"
    assert deferred.upper() == "HELLO"
    assert calls == 1


@pytest.mark.parametrize("falsy_value", [None, False, 0, ""])
def test_deferred_caches_none_and_falsy_values(falsy_value: Any) -> None:
    """Verify the NOT_AVAILABLE sentinel prevents re-resolving None or falsy results."""
    calls = 0

    def resolve() -> Any:
        nonlocal calls
        calls += 1
        return falsy_value

    deferred = Deferred(resolve)

    assert str(deferred) == str(falsy_value)
    assert deferred.__class__ is Deferred  # Sanity check on object itself
    assert type(deferred.real if falsy_value is False or falsy_value == 0 else deferred.__doc__) is not Deferred
    assert str(deferred) == str(falsy_value)
    assert calls == 1


def test_deferred_getattr_missing_attribute_raises_attribute_error() -> None:
    """Verify missing attributes raise AttributeError without clearing the cached object."""
    calls = 0

    def resolve() -> SimpleNamespace:
        nonlocal calls
        calls += 1
        return SimpleNamespace(existing=1)

    deferred = Deferred(resolve)

    with pytest.raises(AttributeError):
        _ = deferred.missing

    with pytest.raises(AttributeError):
        _ = deferred.also_missing

    assert deferred.existing == 1
    assert calls == 1


def test_deferred_resolver_exception_propagates_and_allows_retry() -> None:
    """Verify an exception in resolve does not cache a result and allows subsequent retry."""
    calls = 0

    def flaky_resolve() -> str:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("temporary failure")
        return "recovered"

    deferred = Deferred(flaky_resolve)

    with pytest.raises(RuntimeError, match="temporary failure"):
        _ = str(deferred)

    assert str(deferred) == "recovered"
    assert calls == 2