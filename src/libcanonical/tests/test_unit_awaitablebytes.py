import pytest

from libcanonical.types import AwaitableBytes


@pytest.mark.asyncio
async def test_await_bytes():
    v = AwaitableBytes(b'000')
    assert await v == b'000'