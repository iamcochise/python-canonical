import datetime
import re
from typing import Any
from typing import Self

from pydantic import GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema
from pydantic_core import core_schema


__all__: list[str] = [
    'NumericDate'
]


ASN_GENERALIZED: re.Pattern[str] = re.compile(
    r'\A(?P<base>[0-9]{4}(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])(?:[01][0-9]|2[0-3])[0-5][0-9][0-5][0-9])(?:\.(?P<frac>[0-9]+))?Z\Z'
)

ASN_UTCTIME: re.Pattern[str] = re.compile(
    r'\A(?P<yy>[0-9]{2})(?P<rest>(?:0[1-9]|1[0-2])(?:0[1-9]|[12][0-9]|3[01])(?:[01][0-9]|2[0-3])[0-5][0-9][0-5][0-9])Z\Z'
)


class NumericDate(datetime.datetime):
    __module__: str = 'libcanonical.types'

    @classmethod
    def __get_pydantic_core_schema__(cls, *_: Any) -> CoreSchema:
        return core_schema.json_or_python_schema(
            json_schema=core_schema.chain_schema([
                core_schema.int_schema(
                    strict=True,
                    ge=0
                ),
                core_schema.no_info_plain_validator_function(cls.validate)
            ]),
            python_schema=core_schema.union_schema([
                core_schema.chain_schema([
                    core_schema.is_instance_schema(int),
                    core_schema.no_info_plain_validator_function(cls.validate)
                ]),
                core_schema.chain_schema([
                    core_schema.is_instance_schema(str),
                    core_schema.no_info_plain_validator_function(cls.fromstring),
                    core_schema.no_info_plain_validator_function(cls.validate_epoch)
                ]),
                core_schema.chain_schema([
                    core_schema.is_instance_schema(datetime.datetime),
                    core_schema.no_info_plain_validator_function(cls.validate_epoch)
                ])
            ]),
            serialization=core_schema.plain_serializer_function_ser_schema(
                function=cls.serialize
            )
        )

    @classmethod
    def __get_pydantic_json_schema__(
        cls,
        _: CoreSchema,
        handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        return handler(core_schema.int_schema())

    @classmethod
    def validate(cls, v: Any) -> Self:
        """Validate an unsigned integer Unix timestamp and return a UTC NumericDate."""
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("NumericDate must be an integer.")
        if v < 0:
            raise ValueError("NumericDate must be an unsigned integer.")
        try:
            return cls.fromtimestamp(v, tz=datetime.timezone.utc)
        except (OverflowError, OSError, ValueError) as e:
            raise ValueError(f"NumericDate timestamp out of range: {v}") from e

    @classmethod
    def validate_epoch(cls, v: datetime.datetime):
        """Validate that a datetime is on or after the Unix epoch in UTC."""
        if v.tzinfo is None:
            v = v.replace(tzinfo=datetime.timezone.utc)
        else:
            v = v.astimezone(datetime.timezone.utc)
        if v.year < 1970:
            raise ValueError("NumericDate must be on or after 1970-01-01T00:00:00Z.")
        if type(v) is not cls:
            return cls(
                v.year,
                v.month,
                v.day,
                v.hour,
                v.minute,
                v.second,
                v.microsecond,
                tzinfo=v.tzinfo,
                fold=v.fold
            )
        return v

    @classmethod
    def fromstring(cls, v: str) -> Self:
        nd = None 
        if v.isascii() and v.isdigit():
            return cls.validate(int(v))
        if match := ASN_GENERALIZED.match(v):
            nd = cls.strptime(match.group('base'), '%Y%m%d%H%M%S').replace(
                tzinfo=datetime.timezone.utc
            )
            frac = match.group('frac')
            if frac and int(frac[0]) >= 5:
                nd += datetime.timedelta(seconds=1)
        if match := ASN_UTCTIME.match(v):
            yy = int(match.group('yy'))
            year = 1900 + yy if yy >= 50 else 2000 + yy
            return cls.strptime(f"{year}{match.group('rest')}", '%Y%m%d%H%M%S').replace(
                tzinfo=datetime.timezone.utc
            )
        if nd is None:
            raise ValueError(f"Unable to parse as datetime: {v}")
        return nd

    def is_unix_epoch(self) -> bool:
        """Return True if this datetime is on or after 1970-01-01."""
        return self.year >= 1970

    def serialize(self) -> int:
        """Serialize this NumericDate to an integer Unix timestamp."""
        return int(self.timestamp())