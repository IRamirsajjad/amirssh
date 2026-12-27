"""Reusable listing filters backed by repository queries."""

from __future__ import annotations

from typing import Iterable

import streamlit as st

from models.schemas import ListingFilters, ListingRead

from .components import BODY_LABELS


def _options(values: Iterable[object]) -> list[str]:
    return sorted({str(value) for value in values if value is not None and str(value)})


def render_filters(listings: Iterable[ListingRead], prefix: str = "market") -> ListingFilters:
    listings = list(listings)
    with st.expander("فیلترهای بازار", expanded=True):
        first, second, third = st.columns(3)
        brands = _options(item.brand for item in listings)
        models = _options(item.model for item in listings)
        cities = _options(item.city for item in listings)
        years = _options(str(item.manufacturing_year) for item in listings)
        brand = first.selectbox("برند", ["همه"] + brands, key=f"{prefix}_brand")
        model = second.selectbox("مدل", ["همه"] + models, key=f"{prefix}_model")
        city = third.selectbox("شهر", ["همه"] + cities, key=f"{prefix}_city")
        year_text = first.selectbox("سال ساخت", ["همه"] + years, key=f"{prefix}_year")
        body = second.selectbox(
            "وضعیت بدنه", ["همه"] + list(BODY_LABELS),
            format_func=lambda value: "همه" if value == "همه" else BODY_LABELS.get(value, value),
            key=f"{prefix}_body",
        )
        min_mileage = third.number_input("حداقل کارکرد", min_value=0, value=0, step=10_000, key=f"{prefix}_min_km")
        max_mileage = first.number_input("حداکثر کارکرد", min_value=0, value=0, step=10_000, key=f"{prefix}_max_km")
        min_price = second.number_input("حداقل قیمت (تومان)", min_value=0, value=0, step=10_000_000, key=f"{prefix}_min_price")
        max_price = third.number_input("حداکثر قیمت (تومان)", min_value=0, value=0, step=10_000_000, key=f"{prefix}_max_price")
    return ListingFilters(
        brand=None if brand == "همه" else brand,
        model=None if model == "همه" else model,
        city=None if city == "همه" else city,
        manufacturing_year=None if year_text == "همه" else int(year_text),
        body_condition=None if body == "همه" else body,
        min_mileage_km=min_mileage or None,
        max_mileage_km=max_mileage or None,
        min_price_toman=min_price or None,
        max_price_toman=max_price or None,
    )
