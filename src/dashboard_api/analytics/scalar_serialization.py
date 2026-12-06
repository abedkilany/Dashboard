"""Lossless, explicitly typed wire encoding for analytics scalar values.

JSON has one untyped string category and a binary floating-point number model.
Analytics DTOs therefore encode scalar values as a small tagged object before
JSON serialization. The tag distinguishes Decimal/date/datetime from ordinary
text and keeps bool distinct from int; Decimal wire text is parsed directly as
Decimal and never passes through float.
"""

from __future__ import annotations

import math
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Annotated, TypeAlias

from pydantic import PlainSerializer, PlainValidator


class AnalyticsScalarKind(StrEnum):
    BOOLEAN = "boolean"
    INTEGER = "integer"
    FLOAT = "float"
    DECIMAL = "decimal"
    TEXT = "text"
    DATE = "date"
    DATETIME = "datetime"


_WIRE_TAG = "$scalar"
_DECIMAL_TEXT = re.compile(r"^-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?$")

AnalyticsScalarValue: TypeAlias = bool | int | float | Decimal | str | date | datetime


def _kind_for(value: object) -> AnalyticsScalarKind:
    if type(value) is bool:
        return AnalyticsScalarKind.BOOLEAN
    if type(value) is int:
        return AnalyticsScalarKind.INTEGER
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("analytics float must be finite")
        return AnalyticsScalarKind.FLOAT
    if type(value) is Decimal:
        if not value.is_finite():
            raise ValueError("analytics decimal must be finite")
        return AnalyticsScalarKind.DECIMAL
    if type(value) is str:
        return AnalyticsScalarKind.TEXT
    if type(value) is datetime:
        return AnalyticsScalarKind.DATETIME
    if type(value) is date:
        return AnalyticsScalarKind.DATE
    raise ValueError("unsupported analytics scalar type")


def analytics_scalar_to_wire(value: AnalyticsScalarValue) -> dict[str, str | int | float | bool]:
    """Encode a scalar with a kind tag; decimal/date values use exact text."""
    kind = _kind_for(value)
    if kind is AnalyticsScalarKind.DECIMAL:
        wire_value: str | int | float | bool = str(value)
    elif kind in {AnalyticsScalarKind.DATE, AnalyticsScalarKind.DATETIME}:
        wire_value = value.isoformat()  # type: ignore[union-attr]
    else:
        wire_value = value  # type: ignore[assignment]
    return {_WIRE_TAG: kind.value, "value": wire_value}


def _decode_decimal(value: object) -> Decimal:
    if type(value) is not str or _DECIMAL_TEXT.fullmatch(value) is None:
        raise ValueError("decimal scalar requires canonical decimal text")
    try:
        decoded = Decimal(value)
    except InvalidOperation:
        raise ValueError("invalid decimal scalar") from None
    if not decoded.is_finite() or str(decoded) != value:
        raise ValueError("decimal scalar must be finite and canonically encoded")
    return decoded


def _decode_tagged_scalar(value: object) -> object:
    if not isinstance(value, dict) or set(value) != {_WIRE_TAG, "value"}:
        raise ValueError("scalar wire value requires an explicit kind tag")
    tag = value[_WIRE_TAG]
    raw = value["value"]
    if type(tag) is not str:
        raise ValueError("scalar kind tag must be text")
    try:
        kind = AnalyticsScalarKind(tag)
    except ValueError:
        raise ValueError("unsupported analytics scalar kind") from None

    if kind is AnalyticsScalarKind.BOOLEAN:
        if type(raw) is not bool:
            raise ValueError("boolean scalar must use a JSON boolean")
        return raw
    if kind is AnalyticsScalarKind.INTEGER:
        if type(raw) is not int:
            raise ValueError("integer scalar must use a JSON integer")
        return raw
    if kind is AnalyticsScalarKind.FLOAT:
        if type(raw) is not float or not math.isfinite(raw):
            raise ValueError("float scalar must use a finite JSON number")
        return raw
    if kind is AnalyticsScalarKind.DECIMAL:
        return _decode_decimal(raw)
    if kind is AnalyticsScalarKind.TEXT:
        if type(raw) is not str:
            raise ValueError("text scalar must use a JSON string")
        return raw
    if kind is AnalyticsScalarKind.DATE:
        if type(raw) is not str:
            raise ValueError("date scalar must use ISO text")
        try:
            decoded_date = date.fromisoformat(raw)
        except ValueError:
            raise ValueError("invalid date scalar") from None
        if decoded_date.isoformat() != raw:
            raise ValueError("date scalar must use canonical ISO text")
        return decoded_date
    if type(raw) is not str:
        raise ValueError("datetime scalar must use ISO text")
    try:
        decoded_datetime = datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError("invalid datetime scalar") from None
    if decoded_datetime.isoformat() != raw:
        raise ValueError("datetime scalar must use canonical ISO text")
    return decoded_datetime


def validate_analytics_scalar(value: object) -> AnalyticsScalarValue:
    """Validate either a native scalar or an explicitly tagged JSON scalar."""
    if isinstance(value, dict):
        value = _decode_tagged_scalar(value)
    _kind_for(value)
    return value  # type: ignore[return-value]


def serialize_analytics_scalar(value: object) -> dict[str, object]:
    """Pydantic plain serializer used by scalar DTO fields and collections."""
    return analytics_scalar_to_wire(validate_analytics_scalar(value))


def analytics_numeric_as_float(value: object) -> float | None:
    """Return a finite plotting coordinate for a supported numeric scalar.

    This is a deliberately lossy display projection for chart coordinates.
    The typed scalar itself remains Decimal/int/float for labels and exports.
    Booleans, text, dates, missing values, non-finite numbers, and Decimal
    values outside the finite float range return ``None`` rather than becoming
    a misleading zero or infinity.
    """
    if type(value) not in {int, float, Decimal}:
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Decimal) and not value.is_finite():
        return None
    try:
        projected = float(value)
    except (OverflowError, ValueError):
        return None
    if type(value) is Decimal and value != 0 and projected == 0.0:
        return None
    return projected if math.isfinite(projected) else None


AnalyticsScalarWire: TypeAlias = Annotated[
    AnalyticsScalarValue,
    PlainValidator(validate_analytics_scalar),
    PlainSerializer(
        serialize_analytics_scalar,
        return_type=dict[str, object],
        when_used="json",
    ),
]
