"""Persian/English text, number, money, boolean and date normalization."""

from __future__ import annotations

import math
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import jdatetime

_DIGIT_TRANSLATION = str.maketrans(
    {
        **{chr(0x06F0 + i): str(i) for i in range(10)},
        **{chr(0x0660 + i): str(i) for i in range(10)},
    }
)
_PERSIAN_MONTHS = {
    "فروردین": 1,
    "اردیبهشت": 2,
    "خرداد": 3,
    "تیر": 4,
    "مرداد": 5,
    "شهریور": 6,
    "مهر": 7,
    "آبان": 8,
    "آذر": 9,
    "دی": 10,
    "بهمن": 11,
    "اسفند": 12,
}


def normalize_digits(value: Any) -> str:
    return str(value).translate(_DIGIT_TRANSLATION)


def normalize_text(value: Any) -> str | None:
    if value is None:
        return None
    text = unicodedata.normalize("NFKC", str(value))
    text = normalize_digits(text)
    text = text.replace("ي", "ی").replace("ك", "ک").replace("‌", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def normalized_key(value: Any) -> str:
    text = normalize_text(value) or ""
    text = unicodedata.normalize("NFKC", text).casefold()
    return re.sub(r"[^\w]+", "", text, flags=re.UNICODE)


def parse_number(value: Any) -> int | float:
    """Parse English/Persian digits and common thousands separators."""

    if value is None or isinstance(value, bool):
        raise ValueError("A numeric value is required")
    if isinstance(value, (int, float)):
        number = float(value)
        if not math.isfinite(number):
            raise ValueError("Numeric value must be finite")
        return int(number) if number.is_integer() else number
    text = normalize_digits(value).strip()
    text = text.replace("٬", "").replace(",", "").replace(" ", "")
    text = text.replace("٫", ".").replace("،", "")
    text = re.sub(r"(?i)(tomans?|rial)", "", text)
    text = text.replace("تومان", "").replace("ريال", "").replace("ریال", "")
    negative = text.startswith("(") and text.endswith(")")
    if negative:
        text = text[1:-1]
    if not re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text):
        raise ValueError(f"Invalid numeric value: {value!r}")
    try:
        number = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid numeric value: {value!r}") from exc
    if negative:
        number = -number
    if number == number.to_integral_value():
        return int(number)
    return float(number)


def parse_integer(value: Any) -> int:
    number = parse_number(value)
    if int(number) != number:
        raise ValueError(f"Expected a whole number, got {value!r}")
    return int(number)


def parse_money_toman(value: Any) -> int:
    """Return an integer Toman value; explicitly convert Rial when labelled."""

    if value is None:
        raise ValueError("Price is required")
    raw = normalize_digits(value)
    is_rial = bool(re.search(r"ريال|ریال|\brial\b", raw, flags=re.IGNORECASE))
    number = parse_number(raw)
    if is_rial:
        rial = Decimal(str(number))
        if rial % 10:
            raise ValueError("Rial price must be divisible by 10 to convert exactly")
        number = int(rial / 10)
    if int(number) != number:
        raise ValueError("Price must be a whole number of Tomans")
    return int(number)


def parse_date(value: Any) -> date:
    """Parse ISO Gregorian or numeric/named Jalali dates.

    Accepted examples: 2024-03-20, 2024/03/20, 1403/01/01 and
    1403/فروردین/01.  Four-digit years below 1700 are interpreted as Jalali;
    this avoids guessing for the application's modern date range.
    """

    if value is None or (isinstance(value, str) and not value.strip()):
        raise ValueError("Date is required")
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if hasattr(value, "to_pydatetime"):
        return value.to_pydatetime().date()
    text = normalize_text(value) or ""
    # Excel datetime cells may be stringified with a midnight time component.
    text = re.sub(r"\s+\d{1,2}:\d{2}(?::\d{2})?$", "", text)
    text = text.replace(".", "/").replace("-", "/")
    text = re.sub(r"\s*/\s*", "/", text)
    match = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", text)
    if match:
        year, month, day = map(int, match.groups())
        if 1200 <= year <= 1699:
            try:
                return jdatetime.date(year, month, day).togregorian()
            except (ValueError, OverflowError) as exc:
                raise ValueError(f"Invalid Jalali date: {value!r}") from exc
        try:
            return date(year, month, day)
        except ValueError as exc:
            raise ValueError(f"Invalid Gregorian date: {value!r}") from exc
    named = re.fullmatch(r"(\d{4})/([^/]+)/(\d{1,2})", text)
    if named and named.group(2) in _PERSIAN_MONTHS:
        year = int(named.group(1))
        month = _PERSIAN_MONTHS[named.group(2)]
        day = int(named.group(3))
        try:
            return jdatetime.date(year, month, day).togregorian()
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"Invalid Jalali date: {value!r}") from exc
    # A day-first Gregorian value is accepted only when unambiguous.
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text)
    if match and int(match.group(1)) > 12:
        day, month, year = map(int, match.groups())
        return date(year, month, day)
    raise ValueError(f"Unsupported date format: {value!r}")


def parse_bool(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        if value in (0, 1):
            return bool(value)
    text = (normalize_text(value) or "").casefold()
    if text in {"", "unknown", "نامشخص", "ندارد اطلاعات"}:
        return None
    if text in {"yes", "true", "1", "بله", "بلی", "آری", "دارم", "تصادف داشته"}:
        return True
    if text in {"no", "false", "0", "خیر", "نه", "ندارم", "ندارد", "بدون تصادف"}:
        return False
    raise ValueError(f"Invalid boolean value: {value!r}")


_BODY_CONDITIONS = {
    "excellent": "excellent", "عالی": "excellent", "خیلی خوب": "excellent", "تمیز": "excellent",
    "good": "good", "خوب": "good", "قابل قبول": "good",
    "fair": "fair", "متوسط": "fair", "معمولی": "fair",
    "poor": "poor", "ضعیف": "poor", "نیازمند تعمیر": "poor",
    "unknown": "unknown", "نامشخص": "unknown", "": "unknown",
}
_PAINT_CONDITIONS = {
    "original": "original", "اصلی": "original", "فابریک": "original",
    "repainted": "repainted", "رنگ شده": "repainted", "رنگ": "repainted",
    "partial": "partial", "بخشی": "partial", "بخشی رنگ شده": "partial",
    "unknown": "unknown", "نامشخص": "unknown", "": "unknown",
}
_FUEL_TYPES = {
    "petrol": "petrol", "benzin": "petrol", "بنزینی": "petrol", "بنزین": "petrol",
    "diesel": "diesel", "گازوییلی": "diesel", "دیزل": "diesel",
    "lpg": "lpg", "گاز": "lpg", "cng": "lpg", "سی ان جی": "lpg",
    "hybrid": "hybrid", "هیبریدی": "hybrid",
    "electric": "electric", "برقی": "electric", "الکتریکی": "electric",
    "unknown": "unknown", "نامشخص": "unknown", "": "unknown",
}
_TRANSMISSION_TYPES = {
    "manual": "manual", "دستی": "manual", "manuel": "manual",
    "automatic": "automatic", "اتوماتیک": "automatic", "اتومات": "automatic",
    "cvt": "cvt", "سی وی تی": "cvt",
    "unknown": "unknown", "نامشخص": "unknown", "": "unknown",
}


def _condition(value: Any, mapping: dict[str, str], label: str) -> str:
    text = normalize_text(value) or "unknown"
    key = text.casefold()
    if key not in mapping:
        raise ValueError(f"Invalid {label}: {value!r}")
    return mapping[key]


def normalize_body_condition(value: Any) -> str:
    return _condition(value, _BODY_CONDITIONS, "body condition")


def normalize_paint_condition(value: Any) -> str:
    return _condition(value, _PAINT_CONDITIONS, "paint condition")


def normalize_fuel_type(value: Any) -> str:
    return _condition(value, _FUEL_TYPES, "fuel type")


def normalize_transmission_type(value: Any) -> str:
    return _condition(value, _TRANSMISSION_TYPES, "transmission type")


def to_persian_digits(value: Any) -> str:
    return normalize_digits(value).translate(
        str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
    )


def format_toman(value: int | float | None) -> str:
    if value is None:
        return "نامشخص"
    return f"{to_persian_digits(f'{int(value):,}')} تومان"


def format_persian_date(value: date | None) -> str:
    if value is None:
        return "نامشخص"
    if isinstance(value, datetime):
        value = value.date()
    elif hasattr(value, "to_pydatetime"):
        value = value.to_pydatetime().date()
    jalali = jdatetime.date.fromgregorian(date=value)
    return to_persian_digits(f"{jalali.year}/{jalali.month:02d}/{jalali.day:02d}")
