"""Manual listing entry."""

from __future__ import annotations

from datetime import date

import streamlit as st

from ..components import BODY_LABELS, FUEL_LABELS, PAINT_LABELS, TRANSMISSION_LABELS


def render(context) -> None:
    st.title("ثبت دستی آگهی")
    st.caption("همه مقادیر را می‌توانید به فارسی یا انگلیسی وارد کنید. فیلدهای ستاره‌دار ضروری هستند.")
    with st.form("manual_listing_form"):
        first, second, third = st.columns(3)
        brand = first.text_input("برند *", placeholder="مثال: پژو")
        model = second.text_input("مدل *", placeholder="مثال: 206")
        trim = third.text_input("تیپ", placeholder="مثال: TY5")
        year = first.text_input("سال ساخت * (میلادی یا شمسی)", value=str(date.today().year))
        mileage = second.text_input("کارکرد (کیلومتر) *", placeholder="مثال: ۸۰٬۰۰۰")
        city = third.text_input("شهر *", value="مشهد")
        fuel = first.selectbox("نوع سوخت", list(FUEL_LABELS), format_func=lambda x: FUEL_LABELS[x])
        transmission = second.selectbox("گیربکس", list(TRANSMISSION_LABELS), format_func=lambda x: TRANSMISSION_LABELS[x])
        engine_size = third.text_input("حجم موتور (لیتر)")
        cylinders = first.text_input("تعداد سیلندر")
        engine_info = second.text_input("مشخصات موتور")
        body = third.selectbox("وضعیت بدنه", list(BODY_LABELS), format_func=lambda x: BODY_LABELS[x])
        paint = first.selectbox("وضعیت رنگ", list(PAINT_LABELS), format_func=lambda x: PAINT_LABELS[x])
        accident = second.selectbox(
            "سابقه تصادف", ["unknown", "yes", "no"],
            format_func=lambda x: {"unknown": "نامشخص", "yes": "دارد", "no": "ندارد"}[x],
        )
        asking = first.text_input("قیمت درخواستی (تومان) *", placeholder="مثال: ۵۵۰٬۰۰۰٬۰۰۰")
        transaction = second.text_input("قیمت معامله (تومان؛ اختیاری)")
        source = third.text_input("منبع", value="دستی")
        external_id = first.text_input("شناسه منبع/آگهی")
        url = second.text_input("لینک آگهی (http/https)")
        listing_date = third.text_input("تاریخ آگهی * (میلادی یا شمسی)", value=date.today().isoformat())
        updated = first.text_input("تاریخ آخرین به‌روزرسانی")
        submitted = st.form_submit_button("ذخیره آگهی", type="primary")
    if submitted:
        payload = {
            "brand": brand, "model": model, "trim": trim,
            "manufacturing_year": year, "mileage_km": mileage, "city": city,
            "fuel_type": fuel, "transmission_type": transmission,
            "engine_displacement": engine_size, "engine_cylinders": cylinders,
            "engine_info": engine_info, "body_condition": body,
            "paint_condition": paint, "accident_history": accident,
            "asking_price_toman": asking, "transaction_price_toman": transaction,
            "source": source, "source_kind": "manual", "external_id": external_id,
            "listing_url": url, "listing_date": listing_date,
            "last_update_date": updated,
        }
        try:
            result = context.service.create_listing(payload)
            if result.created:
                st.success(f"آگهی با شناسه {result.listing.id} ذخیره شد.")
            elif result.duplicate_reason == "updated_existing":
                st.info("آگهی تکراری بود؛ اطلاعات و تاریخچه قیمت آن به‌روزرسانی شد.")
            else:
                st.warning("این آگهی قبلاً ثبت شده است؛ برای جلوگیری از تکرار ذخیره نشد.")
        except Exception as exc:
            st.error(f"آگهی ذخیره نشد: {exc}")
