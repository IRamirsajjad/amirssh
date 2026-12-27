"""Convert untrusted row/manual values into a validated listing DTO."""

from __future__ import annotations

from typing import Any

from pydantic import ValidationError

from models.schemas import ListingCreate

from .normalization import (
    normalize_body_condition,
    normalize_fuel_type,
    normalize_paint_condition,
    normalize_text,
    normalize_transmission_type,
    parse_bool,
    parse_date,
    parse_integer,
    parse_money_toman,
    parse_number,
)

_TEXT_FIELDS = (
    "brand", "model", "trim", "engine_info", "city", "source", "source_kind",
    "external_id", "listing_url",
)
_OPTIONAL_TEXT_FIELDS = {"trim", "engine_info", "external_id", "listing_url"}


def validate_listing_payload(payload: dict[str, Any]) -> ListingCreate:
    """Normalize aliases' values and raise a useful validation error."""

    if not isinstance(payload, dict):
        raise ValueError("Listing row must be an object")
    cleaned: dict[str, Any] = dict(payload)
    for field in _TEXT_FIELDS:
        if field in cleaned:
            cleaned[field] = normalize_text(cleaned[field])
            if field in _OPTIONAL_TEXT_FIELDS and not cleaned[field]:
                cleaned[field] = None
    for field in ("brand", "model", "city"):
        if not cleaned.get(field):
            raise ValueError(f"{field} is required")
    cleaned["source"] = cleaned.get("source") or "manual"
    cleaned["source_kind"] = cleaned.get("source_kind") or "manual"

    for field in ("manufacturing_year", "mileage_km", "engine_cylinders"):
        if field in cleaned and cleaned[field] not in (None, ""):
            cleaned[field] = parse_integer(cleaned[field])
    if "manufacturing_year" in cleaned:
        # Specification years are stored in the Gregorian calendar, like ISO
        # dates.  A Jalali year is converted at its first day.
        year = cleaned["manufacturing_year"]
        if 1200 <= year <= 1699:
            import jdatetime

            cleaned["manufacturing_year"] = jdatetime.date(year, 1, 1).togregorian().year
    if "engine_displacement" in cleaned and cleaned["engine_displacement"] not in (None, ""):
        cleaned["engine_displacement"] = parse_number(cleaned["engine_displacement"])
    else:
        cleaned["engine_displacement"] = None
    if "engine_cylinders" in cleaned and cleaned["engine_cylinders"] in (None, ""):
        cleaned["engine_cylinders"] = None

    for field in ("asking_price_toman", "transaction_price_toman"):
        if field in cleaned and cleaned[field] not in (None, ""):
            cleaned[field] = parse_money_toman(cleaned[field])
        elif field == "transaction_price_toman":
            cleaned[field] = None
    if "mileage_km" not in cleaned or cleaned["mileage_km"] in (None, ""):
        raise ValueError("mileage_km is required")
    if "asking_price_toman" not in cleaned or cleaned["asking_price_toman"] in (None, ""):
        raise ValueError("asking_price_toman is required")

    cleaned["body_condition"] = normalize_body_condition(cleaned.get("body_condition"))
    cleaned["paint_condition"] = normalize_paint_condition(cleaned.get("paint_condition"))
    cleaned["fuel_type"] = normalize_fuel_type(cleaned.get("fuel_type"))
    cleaned["transmission_type"] = normalize_transmission_type(
        cleaned.get("transmission_type")
    )
    cleaned["accident_history"] = parse_bool(cleaned.get("accident_history"))
    cleaned["listing_date"] = parse_date(cleaned.get("listing_date"))
    if cleaned.get("last_update_date") in (None, ""):
        cleaned["last_update_date"] = None
    else:
        cleaned["last_update_date"] = parse_date(cleaned["last_update_date"])
    try:
        return ListingCreate.model_validate(cleaned)
    except ValidationError as exc:
        raise ValueError("; ".join(error["msg"] for error in exc.errors())) from exc
