from datetime import date

import pytest

from data_import.normalization import (
    format_persian_date, parse_bool, parse_date, parse_integer, parse_money_toman,
    parse_number, normalize_text,
)
from data_import.validation import validate_listing_payload


def test_persian_numbers_and_money():
    assert parse_number("۱٬۲۰۰٬۰۰۰") == 1_200_000
    assert parse_integer("۸۰,۰۰۰") == 80_000
    assert parse_money_toman("۵۵۰٬۰۰۰٬۰۰۰ تومان") == 550_000_000
    assert parse_money_toman("12,000,000 ریال") == 1_200_000
    assert parse_money_toman("12,000,000 rial") == 1_200_000


def test_dates_and_persian_calendar():
    assert parse_date("۲۰۲۴/۰۳/۲۰") == date(2024, 3, 20)
    assert parse_date("۱۴۰۳/۰۱/۰۱") == date(2024, 3, 20)
    assert parse_date("1403/فروردین/01") == date(2024, 3, 20)
    assert format_persian_date(date(2024, 3, 20)) == "۱۴۰۳/۰۱/۰۱"


def test_text_bool_and_validation_year():
    assert normalize_text("  پژو   ۲۰۶ ") == "پژو 206"
    assert parse_bool("بله") is True
    assert parse_bool("ندارد") is False
    assert parse_bool("نامشخص") is None
    payload = {
        "brand": "پژو", "model": "206", "manufacturing_year": "۱۳۹۹",
        "mileage_km": "۸۰٬۰۰۰", "asking_price_toman": "۵۰۰٬۰۰۰٬۰۰۰",
        "city": "مشهد", "listing_date": "۱۴۰۳/۰۱/۰۱",
    }
    validated = validate_listing_payload(payload)
    assert validated.manufacturing_year == 2020
    assert validated.listing_date == date(2024, 3, 20)


def test_invalid_values_are_not_silently_accepted():
    with pytest.raises(ValueError):
        parse_date("not-a-date")
    with pytest.raises(ValueError):
        parse_money_toman("۱۲۳ ریال")
    with pytest.raises(ValueError):
        parse_number(" twelve ")
