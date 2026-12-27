"""Detailed descriptive market analysis."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from analytics.market import MarketAnalyzer

from ..components import bar_chart, line_chart, money, number, persian_date
from ..filters import render_filters


def _comparison_rows(frame: pd.DataFrame) -> list[dict[str, object]]:
    rows = []
    for record in frame.to_dict(orient="records"):
        row = {}
        for key, value in record.items():
            if key in {"average_price_toman", "median_price_toman", "min_price_toman", "max_price_toman"}:
                row[{"average_price_toman": "میانگین", "median_price_toman": "میانه", "min_price_toman": "کمترین", "max_price_toman": "بیشترین"}[key]] = money(value)
            elif key == "count":
                row["تعداد"] = number(value)
            elif key == "body_condition":
                row["وضعیت بدنه"] = value
            elif key == "manufacturing_year":
                row["سال ساخت (میلادی)"] = number(value)
            elif key == "trim":
                row["تیپ"] = "نامشخص" if pd.isna(value) else value
            else:
                row[key] = value
        rows.append(row)
    return rows


def render(context) -> None:
    st.title("تحلیل بازار")
    all_listings = context.service.list_listings()
    if not all_listings:
        st.warning("برای تحلیل، ابتدا آگهی واقعی یا فایل داده خودتان را وارد کنید.")
        return
    filters = render_filters(all_listings, prefix="analysis")
    listings = context.service.list_listings(filters)
    price_field = st.radio(
        "نوع قیمت تحلیلی", ["asking_price_toman", "transaction_price_toman"],
        format_func=lambda x: "قیمت درخواستی" if x == "asking_price_toman" else "قیمت معامله (فقط رکوردهای موجود)",
        horizontal=True,
    )
    analyzer = MarketAnalyzer(listings, price_field=price_field)
    if analyzer.empty:
        st.info("داده کافی برای این انتخاب وجود ندارد.")
        return
    summary = analyzer.summary()
    first, second, third, fourth = st.columns(4)
    first.metric("میانگین", money(summary["average_price_toman"]))
    second.metric("میانه", money(summary["median_price_toman"]))
    third.metric("کمترین", money(summary["min_price_toman"]))
    fourth.metric("بیشترین", money(summary["max_price_toman"]))
    correlation = analyzer.mileage_price_correlation()
    if correlation is None:
        st.info("همبستگی کارکرد و قیمت به تعداد یا تنوع داده کافی ندارد.")
    else:
        direction = "منفی" if correlation < 0 else "مثبت" if correlation > 0 else "نزدیک به صفر"
        st.metric("ضریب همبستگی کارکرد و قیمت", f"{correlation:.3f} ({direction})")
        st.caption("این ضریب توصیفی است و رابطه علت و معلولی یا اثر سایر ویژگی‌ها را اثبات نمی‌کند.")

    st.subheader("توزیع و روند قیمت")
    left, right = st.columns(2)
    with left:
        distribution = analyzer.price_distribution()
        if not distribution.empty:
            st.plotly_chart(bar_chart(distribution, "bin", "count", "توزیع قیمت"), width="stretch")
    with right:
        trend = analyzer.price_trend()
        if not trend.empty:
            trend = trend.copy()
            trend["date_label"] = trend["listing_date"].map(persian_date)
            st.plotly_chart(line_chart(trend, "date_label", "median_price_toman", "میانه قیمت در طول زمان"), width="stretch")

    st.subheader("مقایسه بر اساس سال ساخت")
    years = analyzer.year_comparison()
    if not years.empty:
        st.dataframe(_comparison_rows(years), width="stretch", hide_index=True)
    st.subheader("مقایسه بر اساس وضعیت بدنه")
    conditions = analyzer.condition_comparison()
    if not conditions.empty:
        st.dataframe(_comparison_rows(conditions), width="stretch", hide_index=True)
    st.subheader("مقایسه بر اساس تیپ")
    trims = analyzer.trim_comparison()
    if not trims.empty:
        st.dataframe(_comparison_rows(trims), width="stretch", hide_index=True)
