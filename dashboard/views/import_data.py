"""User-provided CSV and Excel import view."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from data_import.importer import ListingImporter


def _show_report(report) -> None:
    st.subheader("گزارش واردات")
    columns = st.columns(5)
    columns[0].metric("کل ردیف‌ها", report.total_rows)
    columns[1].metric("افزوده‌شده", report.imported)
    columns[2].metric("تکراری", report.duplicates)
    columns[3].metric("به‌روزرسانی‌شده", report.updated)
    columns[4].metric("خطا", report.failed)
    if report.errors:
        st.error("برخی ردیف‌ها معتبر نبودند؛ ردیف‌های معتبر جداگانه ذخیره شدند.")
        st.dataframe(
            [{"ردیف": issue.row, "خطا": issue.message} for issue in report.errors],
            width="stretch", hide_index=True,
        )
    elif report.total_rows:
        st.success("واردات بدون خطای ارزشیابی انجام شد.")


def render(context) -> None:
    st.title("واردات داده")
    st.info("فایل را خودتان تهیه کنید. این برنامه scraping غیرمجاز یا دور زدن حفاظت وب‌سایت‌ها را انجام نمی‌دهد.")
    uploaded = st.file_uploader("فایل CSV، XLSX یا XLS", type=["csv", "xlsx", "xls"])
    source_name = st.text_input("نام منبع برای رکوردهای بدون منبع", value=uploaded.name if uploaded else "فایل ورودی")
    duplicate_action = st.selectbox(
        "رفتار با آگهی تکراری", ["skip", "update"],
        format_func=lambda x: "رد کردن تکراری" if x == "skip" else "به‌روزرسانی آگهی موجود",
    )
    if st.button("وارد کردن فایل", type="primary", disabled=uploaded is None):
        try:
            uploaded.seek(0)
            report = ListingImporter(context.service).import_file(
                uploaded, source_name=source_name, duplicate_action=duplicate_action
            )
            st.session_state["mai_last_import_report"] = report
        except Exception as exc:
            st.error(f"واردات انجام نشد: {exc}")
    report = st.session_state.get("mai_last_import_report")
    if report is not None:
        _show_report(report)
    with st.expander("قالب و ستون‌های مجاز"):
        st.write("ستون‌های انگلیسی و فارسی پشتیبانی می‌شوند. نمونه زیر داده واقعی نیست و فقط سربرگ‌ها را نشان می‌دهد.")
        template = pd.DataFrame(columns=ListingImporter.template_headers()).to_csv(index=False, encoding="utf-8-sig")
        st.download_button(
            "دانلود قالب خالی CSV", template, file_name="listing_template.csv", mime="text/csv"
        )
        st.code(", ".join(ListingImporter.template_headers()))
    st.caption("تاریخ‌های 2024-03-20، ۱۴۰۳/۰۱/۰۱ و 1403/فروردین/01 پشتیبانی می‌شوند. قیمت ریالی فقط با برچسب ریال و قابل تقسیم بر ده تبدیل می‌شود.")
