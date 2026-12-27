"""Market overview dashboard."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from analytics.market import MarketAnalyzer, listings_to_frame

from ..components import (
    bar_chart, line_chart, money, number, persian_date, show_listings,
    show_recent_changes, style_figure,
)
from ..filters import render_filters


def _model_table(frame: pd.DataFrame) -> list[dict[str, object]]:
    return [
        {
            "برند": row["brand"], "مدل": row["model"], "تعداد": number(row["count"]),
            "میانگین": money(row["average_price_toman"]), "میانه": money(row["median_price_toman"]),
            "کمترین": money(row["min_price_toman"]), "بیشترین": money(row["max_price_toman"]),
        }
        for row in frame.to_dict(orient="records")
    ]


def render(context) -> None:
    st.title("داشبورد بازار خودرو مشهد")
    st.caption("آمار اولیه بر اساس قیمت‌های درخواستی است؛ قیمت معامله فقط در صورت ثبت نمایش داده می‌شود.")
    all_listings = context.service.list_listings()
    if not all_listings:
        st.warning("هنوز آگهی‌ای ثبت نشده است. از بخش «ثبت آگهی» یا «واردات داده» شروع کنید.")
        return
    filters = render_filters(all_listings)
    listings = context.service.list_listings(filters)
    analyzer = MarketAnalyzer(listings)
    summary = analyzer.summary()
    if analyzer.empty:
        st.info("هیچ آگهی‌ای با این فیلترها مطابقت ندارد.")
        return
    metric_columns = st.columns(4)
    metric_columns[0].metric("تعداد آگهی‌ها", number(summary["listing_count"]))
    metric_columns[1].metric("مدل‌های ثبت‌شده", number(context.service.count_vehicles()))
    metric_columns[2].metric("میانگین قیمت درخواستی", money(summary["average_price_toman"]))
    metric_columns[3].metric("میانه قیمت درخواستی", money(summary["median_price_toman"]))

    st.subheader("روند و مقایسه بازار")
    price_history = context.service.recent_price_history(limit=None)
    history_trend = MarketAnalyzer.price_history_trend(price_history)
    listing_trend = analyzer.price_trend()
    if not history_trend.empty:
        trend = history_trend
        trend_x = "observed_on"
        trend_title = "میانگین تغییرات ثبت‌شده قیمت درخواستی"
    else:
        trend = listing_trend
        trend_x = "listing_date"
        trend_title = "میانگین قیمت درخواستی بر اساس تاریخ آگهی"
    if not trend.empty:
        trend = trend.copy()
        trend["date_label"] = trend[trend_x].map(persian_date)
    models = analyzer.model_comparison()
    left, right = st.columns(2)
    with left:
        if not trend.empty:
            st.plotly_chart(
                line_chart(trend, "date_label", "average_price_toman", trend_title),
                width="stretch",
            )
    with right:
        if not models.empty:
            chart_models = models.head(8).copy()
            chart_models["model_label"] = chart_models["brand"] + " " + chart_models["model"]
            st.plotly_chart(
                bar_chart(chart_models, "model_label", "average_price_toman", "پرمیانگین‌ترین مدل‌ها"),
                width="stretch",
            )

    distribution = analyzer.price_distribution()
    mileage = listings_to_frame(listings)
    left, right = st.columns(2)
    with left:
        if not distribution.empty:
            st.plotly_chart(
                bar_chart(distribution, "bin", "count", "توزیع قیمت درخواستی"),
                width="stretch",
            )
    with right:
        if not mileage.empty:
            figure = px.scatter(
                mileage, x="mileage_km", y="asking_price_toman",
                color="body_condition", hover_name="model",
                hover_data=["brand", "manufacturing_year", "city"],
                labels={"mileage_km": "کارکرد (کیلومتر)", "asking_price_toman": "قیمت درخواستی (تومان)"},
                title="رابطه کارکرد و قیمت",
            )
            st.plotly_chart(style_figure(figure), width="stretch")

    st.subheader("مدل‌های گران و ارزان")
    left, right = st.columns(2)
    with left:
        st.markdown("**گران‌ترین مدل‌ها**")
        st.dataframe(_model_table(models.head(5)), width="stretch", hide_index=True)
    with right:
        st.markdown("**ارزان‌ترین مدل‌ها**")
        affordable = models.sort_values("average_price_toman").head(5)
        st.dataframe(_model_table(affordable), width="stretch", hide_index=True)

    st.subheader("آخرین آگهی‌های فیلترشده")
    show_listings(listings[:10])
    st.subheader("تغییرات اخیر قیمت")
    show_recent_changes(price_history[:8])
