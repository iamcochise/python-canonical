import pytest

from libcanonical.types import AwaitableBool


@pytest.mark.asyncio
@pytest.mark.parametrize("i", [True, False])
async def test_await_bool(i: bool):
    v = AwaitableBool(i)
    assert await v == i