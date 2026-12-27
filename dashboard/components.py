"""Persian display helpers shared by dashboard views."""

from __future__ import annotations

from datetime import date
from typing import Iterable

import jdatetime
import pandas as pd
import plotly.express as px
import streamlit as st

from data_import.normalization import format_persian_date, format_toman, to_persian_digits
from models.schemas import ListingRead

BODY_LABELS = {
    "excellent": "عالی", "good": "خوب", "fair": "متوسط", "poor": "ضعیف", "unknown": "نامشخص",
}
PAINT_LABELS = {
    "original": "اصلی", "repainted": "رنگ شده", "partial": "بخشی رنگ شده", "unknown": "نامشخص",
}
FUEL_LABELS = {
    "petrol": "بنزینی", "diesel": "گازوییلی", "lpg": "گاز", "hybrid": "هیبریدی",
    "electric": "برقی", "unknown": "نامشخص",
}
TRANSMISSION_LABELS = {"manual": "دستی", "automatic": "اتوماتیک", "cvt": "CVT", "unknown": "نامشخص"}
CONFIDENCE_LABELS = {"high": "بالا", "medium": "متوسط", "low": "پایین"}
MODEL_LABELS = {
    "linear_regression": "رگرسیون خطی", "random_forest": "جنگل تصادفی",
    "gradient_boosting": "گرادیان بوستینگ",
}
REASON_LABELS = {
    "same model": "همان مدل", "nearby model year": "سال ساخت نزدیک",
    "similar mileage": "کارکرد مشابه", "same city": "همان شهر",
    "same body condition": "وضعیت بدنه مشابه", "same accident flag": "پرچم تصادف مشابه",
    "same model; relaxed mileage filter": "همان مدل؛ فیلتر کارکرد منعطف",
}


def number(value: object) -> str:
    if value is None or pd.isna(value):
        return "نامشخص"
    return to_persian_digits(f"{float(value):,.0f}")


def money(value: object) -> str:
    if value is None or pd.isna(value):
        return "نامشخص"
    return format_toman(int(value))


def persian_date(value: date | None) -> str:
    return format_persian_date(value)


def persian_year(gregorian_year: int) -> str:
    # July avoids the Jalali new-year boundary and represents the model year.
    year = jdatetime.date.fromgregorian(date=date(gregorian_year, 7, 1)).year
    return to_persian_digits(year)


def listing_rows(listings: Iterable[ListingRead]) -> list[dict[str, object]]:
    return [
        {
            "شناسه": item.id,
            "برند": item.brand,
            "مدل": item.model,
            "تیپ": item.trim or "نامشخص",
            "سال ساخت": persian_year(item.manufacturing_year),
            "کارکرد (کیلومتر)": number(item.mileage_km),
            "قیمت درخواستی": money(item.asking_price_toman),
            "قیمت معامله": money(item.transaction_price_toman),
            "شهر": item.city,
            "وضعیت بدنه": BODY_LABELS.get(item.body_condition, item.body_condition),
            "رنگ": PAINT_LABELS.get(item.paint_condition, item.paint_condition),
            "تصادف": "نامشخص" if item.accident_history is None else "دارد" if item.accident_history else "ندارد",
            "منبع": item.source,
            "تاریخ آگهی": persian_date(item.listing_date),
        }
        for item in listings
    ]


def show_listings(listings: Iterable[ListingRead], title: str | None = None) -> None:
    rows = listing_rows(listings)
    if title:
        st.subheader(title)
    if not rows:
        st.info("آگهی‌ای برای نمایش وجود ندارد.")
        return
    st.dataframe(rows, width="stretch", hide_index=True)


def style_figure(figure, title: str | None = None):
    figure.update_layout(
        title=title,
        font={"family": "Tahoma, Segoe UI, sans-serif"},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin={"l": 40, "r": 40, "t": 60, "b": 40},
        legend={"orientation": "h"},
    )
    return figure


def line_chart(frame: pd.DataFrame, x: str, y: str, title: str):
    figure = px.line(frame, x=x, y=y, markers=True, title=title)
    return style_figure(figure, title)


def bar_chart(frame: pd.DataFrame, x: str, y: str, title: str, color: str | None = None):
    figure = px.bar(frame, x=x, y=y, color=color, title=title)
    return style_figure(figure, title)


def show_recent_changes(history: Iterable[object]) -> None:
    rows = []
    for item in history:
        listing = item.listing
        vehicle = listing.specification.vehicle
        rows.append({
            "خودرو": f"{vehicle.brand} {vehicle.model}",
            "نوع قیمت": "درخواستی" if item.price_type == "asking" else "معامله",
            "قیمت": money(item.price_toman),
            "تاریخ": persian_date(item.observed_on),
        })
    if rows:
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.info("تغییر قیمتی ثبت نشده است.")


def translate_reason(reason: str) -> str:
    return REASON_LABELS.get(reason, reason)
