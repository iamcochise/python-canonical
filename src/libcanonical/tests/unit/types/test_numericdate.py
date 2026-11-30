import datetime

import pytest
from pydantic import TypeAdapter
from pydantic import ValidationError

from libcanonical.types import NumericDate


def test_validate_timestamps_and_errors():
    zero = NumericDate.validate(0)
    assert type(zero) is NumericDate
    assert zero == datetime.datetime(1970, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)
    assert zero.is_unix_epoch() is True
    assert zero.serialize() == 0

    ts = NumericDate.validate(1700000000)
    assert type(ts) is NumericDate
    assert ts.serialize() == 1700000000

    with pytest.raises(ValueError, match='unsigned integer'):
        NumericDate.validate(-1)

    with pytest.raises(ValueError, match='must be an integer'):
        NumericDate.validate(True)

    with pytest.raises(ValueError, match='out of range'):
        NumericDate.validate(10**20)


def test_fromstring_digits_and_asn_generalized():
    from_digits = NumericDate.fromstring('1700000000')
    assert type(from_digits) is NumericDate
    assert from_digits.serialize() == 1700000000

    from_asn = NumericDate.fromstring('20261130182700Z')
    assert type(from_asn) is NumericDate
    assert from_asn == datetime.datetime(2026, 11, 30, 18, 27, 0, tzinfo=datetime.timezone.utc)

    rounded_down = NumericDate.fromstring('20261130182700.499Z')
    assert rounded_down == datetime.datetime(2026, 11, 30, 18, 27, 0, tzinfo=datetime.timezone.utc)

    rounded_up = NumericDate.fromstring('20261130235959.500Z')
    assert rounded_up == datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)

    for invalid in ('', 'abc', '20261130182700', '20261130182700Zextra', '20260230120000Z', '20261301120000Z'):
        with pytest.raises(ValueError):
            NumericDate.fromstring(invalid)


def test_validate_epoch_and_is_unix_epoch():
    naive = datetime.datetime(2026, 11, 30, 12, 0, 0)
    converted = NumericDate.validate_epoch(naive)
    assert type(converted) is NumericDate
    assert converted.tzinfo == datetime.timezone.utc

    plus_two = datetime.timezone(datetime.timedelta(hours=2))
    aware_valid = datetime.datetime(1970, 1, 1, 2, 0, 0, tzinfo=plus_two)
    converted_utc = NumericDate.validate_epoch(aware_valid)
    assert converted_utc.serialize() == 0

    existing = NumericDate.validate(100)
    assert NumericDate.validate_epoch(existing) is existing

    pre_epoch = NumericDate(1969, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc)
    assert pre_epoch.is_unix_epoch() is False
    with pytest.raises(ValueError, match='1970-01-01'):
        NumericDate.validate_epoch(pre_epoch)

    aware_pre_epoch_tz = datetime.datetime(1970, 1, 1, 1, 0, 0, tzinfo=plus_two)
    with pytest.raises(ValueError, match='1970-01-01'):
        NumericDate.validate_epoch(aware_pre_epoch_tz)


def test_pydantic_python_json_serialization_and_schema():
    adapter = TypeAdapter(NumericDate)

    from_int = adapter.validate_python(1700000000)
    assert type(from_int) is NumericDate
    assert from_int.serialize() == 1700000000

    from_str_digits = adapter.validate_python('1700000000')
    assert type(from_str_digits) is NumericDate
    assert from_str_digits == from_int

    from_str_asn = adapter.validate_python('20261130182700Z')
    assert type(from_str_asn) is NumericDate
    assert from_str_asn == datetime.datetime(2026, 11, 30, 18, 27, 0, tzinfo=datetime.timezone.utc)

    from_dt = adapter.validate_python(datetime.datetime(2026, 11, 30, 18, 27, 0, tzinfo=datetime.timezone.utc))
    assert type(from_dt) is NumericDate
    assert from_dt == from_str_asn

    assert adapter.validate_python(from_int) is from_int

    from_json = adapter.validate_json('1700000000')
    assert type(from_json) is NumericDate
    assert from_json == from_int

    assert adapter.dump_python(from_int) == 1700000000
    assert adapter.dump_json(from_int) == b'1700000000'
    assert adapter.json_schema() == {'type': 'integer'}

    for invalid_py in (-1, True, '19691231235959Z', 'invalid', datetime.datetime(1969, 1, 1), []): # type: ignore
        with pytest.raises(ValidationError):
            adapter.validate_python(invalid_py)

    for invalid_json in ('-1', '"1700000000"', 'true', '1.5'):
        with pytest.raises(ValidationError):
            adapter.validate_json(invalid_json)


def test_fromstring_utctime():
    utc_2026 = NumericDate.fromstring('261130175803Z')
    assert type(utc_2026) is NumericDate
    assert utc_2026 == datetime.datetime(2026, 11, 30, 17, 58, 3, tzinfo=datetime.timezone.utc)

    utc_1999 = NumericDate.fromstring('991231235959Z')
    assert utc_1999 == datetime.datetime(1999, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc)

    adapter = TypeAdapter(NumericDate)
    assert adapter.validate_python('261130175803Z') == utc_2026
    with pytest.raises(ValidationError):
        adapter.validate_python('691231235959Z')