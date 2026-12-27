"""English and Persian CSV/Excel header aliases."""

from __future__ import annotations

import re
import unicodedata

from .normalization import normalize_digits

_ALIASES = {
    "brand": {"brand", "make", "برند", "نامبرند"},
    "model": {"model", "مدل", "ناممدل"},
    "trim": {"trim", "variant", "تیپ", "مدلتیپ"},
    "manufacturing_year": {"manufacturing_year", "year", "manufacture_year", "سال ساخت", "سال"},
    "fuel_type": {"fuel_type", "fuel", "سوخت", "نوعسوخت"},
    "transmission_type": {"transmission", "transmission_type", "gearbox", "گیربکس", "نوعگیربکس"},
    "engine_displacement": {"engine_displacement", "engine_size", "حجم موتور", "حجموتر"},
    "engine_cylinders": {"engine_cylinders", "cylinders", "تعداد سیلندر", "تعدادسیلندر"},
    "engine_info": {"engine_info", "engine", "مشخصات موتور", "مشخصاتموتور"},
    "mileage_km": {"mileage_km", "mileage", "km", "کیلومتر", "کارکرد", "کارکردکیلومتر"},
    "asking_price_toman": {"asking_price_toman", "asking_price", "price", "قیمت", "قیمت آگهی", "قیمتآگهی"},
    "transaction_price_toman": {"transaction_price_toman", "transaction_price", "sold_price", "قیمت معامله", "قیمتمعامله"},
    "city": {"city", "شهر", "شهر آگهی", "شهرآگهی"},
    "body_condition": {"body_condition", "body", "وضعیت بدنه", "وضعیتبدنه"},
    "paint_condition": {"paint_condition", "paint", "وضعیت رنگ", "وضعیترنگ"},
    "accident_history": {"accident_history", "accident", "تصادف", "سابقه تصادف", "سابقهتصادف"},
    "source": {"source", "منبع", "نام منبع", "ناممنبع"},
    "source_kind": {"source_kind", "نوع منبع", "نوعمنبع"},
    "external_id": {"external_id", "listing_id", "id", "شناسه آگهی", "شناسهآگهی"},
    "listing_url": {"listing_url", "url", "link", "لینک آگهی", "لینکآگهی", "آدرس آگهی", "آدرسآگهی"},
    "listing_date": {"listing_date", "date", "تاریخ آگهی", "تاریخآگهی"},
    "last_update_date": {"last_update_date", "updated_at", "تاریخ به روزرسانی", "تاریخبهروزرسانی", "تاریخ بروزرسانی"},
}


def _header_key(value: object) -> str:
    text = unicodedata.normalize("NFKC", str(value or ""))
    text = normalize_digits(text).replace("ي", "ی").replace("ك", "ک")
    text = text.replace("‌", "").casefold().strip()
    return re.sub(r"[\s_\-./\\]+", "", text)


_HEADER_LOOKUP = {
    _header_key(alias): field
    for field, aliases in _ALIASES.items()
    for alias in aliases
}
# Canonical English names not explicitly included above.
_HEADER_LOOKUP.update({_header_key(field): field for field in _ALIASES})


def map_headers(headers: list[object]) -> dict[str, str]:
    """Return original-header -> canonical-field mapping; ignore unknown columns."""

    result: dict[str, str] = {}
    for header in headers:
        field = _HEADER_LOOKUP.get(_header_key(header))
        if field:
            result[str(header)] = field
    return result
