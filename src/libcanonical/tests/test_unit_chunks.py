from libcanonical.utils import chunks


def test_chunks():
    l = list(range(10))
    for c in chunks(l, 2):
        assert len(c) == 2