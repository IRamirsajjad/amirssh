"""Buying and selling listing assessment."""

from __future__ import annotations

import streamlit as st

from machine_learning.estimator import InsufficientDataError
from services.price_service import PriceEstimationService

from ..components import (
    CONFIDENCE_LABELS, MODEL_LABELS, money, number, show_listings, translate_reason,
)


def _model_table(model) -> list[dict[str, object]]:
    rows = []
    for name, metrics in model.comparisons.items():
        rows.append({
            "مدل": MODEL_LABELS.get(name, name), "MAE": money(metrics.mae),
            "RMSE": money(metrics.rmse),
            "R²": "نامشخص" if metrics.r2 is None else f"{metrics.r2:.3f}",
            "داده آموزش": number(metrics.training_rows), "داده آزمون": number(metrics.test_rows),
        })
    return rows


def _show_assessment(assessment) -> None:
    estimate = assessment.estimate
    st.subheader("برآورد ارزش بازار")
    st.warning("این برآورد آماری است و قیمت قطعی معامله یا تضمین ارزش خودرو نیست.")
    first, second, third = st.columns(3)
    first.metric("برآورد مدل", money(estimate.estimated_price_toman))
    second.metric("قیمت درخواستی", money(estimate.asking_price_toman))
    third.metric(
        "اختلاف (آگهی − برآورد)",
        f"{money(estimate.difference_toman)} ({estimate.difference_percent:.1f}٪)",
    )
    st.write(f"اطمینان مدل: **{CONFIDENCE_LABELS[estimate.confidence]}** | آگهی‌های مشابه: **{number(estimate.comparable_count)}** | مدل: **{MODEL_LABELS.get(estimate.model_name, estimate.model_name)}**")
    st.write(f"MAE: {money(estimate.metrics.mae)} | RMSE: {money(estimate.metrics.rmse)} | R²: {estimate.metrics.r2 if estimate.metrics.r2 is not None else 'نامشخص'}")
    with st.expander("محدودیت‌ها و عوامل مؤثر"):
        st.markdown("**محدودیت‌های داده‌محور:**")
        for item in estimate.limitations:
            st.markdown(f"- {item}")
        st.markdown("**عوامل استفاده‌شده در مدل (نه اثبات علت):**")
        for item in estimate.factors:
            st.markdown(f"- {item}")


def render(context) -> None:
    st.title("دستیار خرید و فروش")
    listings = context.service.list_listings()
    if not listings:
        st.warning("برای ارزیابی، ابتدا آگهی‌ها را ثبت یا وارد کنید.")
        return
    price_service = PriceEstimationService(context.settings)
    selected_id = st.selectbox(
        "انتخاب آگهی", [item.id for item in listings],
        format_func=lambda listing_id: next(
            f"{item.brand} {item.model} | {item.manufacturing_year} | {money(item.asking_price_toman)}"
            for item in listings if item.id == listing_id
        ),
    )
    target = next(item for item in listings if item.id == selected_id)
    st.subheader("مشخصات آگهی انتخابی")
    show_listings([target])
    matches = price_service.similar_listings(listings, target, limit=5)
    st.subheader("آگهی‌های مشابه")
    if matches:
        rows = []
        for match in matches:
            item = match.listing
            rows.append({
                "شناسه": item.id, "خودرو": f"{item.brand} {item.model}",
                "سال": item.manufacturing_year, "کارکرد": number(item.mileage_km),
                "قیمت درخواستی": money(item.asking_price_toman),
                "دلیل شباهت": "، ".join(translate_reason(reason) for reason in match.reasons),
            })
        st.dataframe(rows, width="stretch", hide_index=True)
    else:
        st.info("آگهی مشابه کافی پیدا نشد؛ برآورد مدل در دسترس نخواهد بود.")
    overpriced, underpriced = price_service.price_outliers(listings, target)
    left, right = st.columns(2)
    with left:
        st.markdown("**احتمالاً گران‌تر از مشابه‌ها (فقط قیمت درخواستی)**")
        show_listings(overpriced[:5])
    with right:
        st.markdown("**احتمالاً ارزان‌تر از مشابه‌ها (فقط قیمت درخواستی)**")
        show_listings(underpriced[:5])

    st.divider()
    st.subheader("آموزش و برآورد مدل")
    target_field = st.selectbox(
        "هدف آموزش", ["asking_price_toman", "transaction_price_toman"],
        format_func=lambda x: "قیمت درخواستی" if x == "asking_price_toman" else "قیمت معامله",
    )
    if st.button("آموزش و مقایسه سه مدل", type="primary"):
        try:
            with st.spinner("در حال آموزش و ارزیابی مدل‌ها..."):
                model = price_service.train(listings, target_field=target_field)
            st.session_state["mai_price_model"] = model
            st.success("مدل‌ها آموزش و ارزیابی شدند.")
        except InsufficientDataError as exc:
            st.error(f"داده کافی نیست: {exc}")
        except Exception as exc:
            st.error(f"آموزش مدل انجام نشد: {exc}")
    model = st.session_state.get("mai_price_model")
    if model is not None and model.target_field != target_field:
        st.warning("هدف آموزش تغییر کرده است؛ برای برآورد با این هدف، مدل را دوباره آموزش دهید.")
        model = None
    if model is not None:
        st.dataframe(_model_table(model), width="stretch", hide_index=True)
        if st.button("ارزیابی آگهی انتخابی"):
            try:
                assessment = price_service.assess(model, listings, target)
                st.session_state["mai_assessment"] = assessment
            except InsufficientDataError as exc:
                st.error(f"برآورد انجام نشد: {exc}")
            except Exception as exc:
                st.error(f"ارزیابی انجام نشد: {exc}")
        assessment = st.session_state.get("mai_assessment")
        if assessment is not None and assessment.listing.id == target.id:
            _show_assessment(assessment)
        elif assessment is not None:
            st.info("برای مشاهده برآورد، آگهی انتخابی را تغییر دهید و دوباره ارزیابی کنید.")
    else:
        st.info("برای برآورد، ابتدا داده کافی وارد کنید و سه مدل را آموزش دهید. حداقل ۱۲ ردیف و تعداد مشخصی آگهی مشابه لازم است.")
