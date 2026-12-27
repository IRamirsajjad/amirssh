"""Database, backup, export and price-history management."""

from __future__ import annotations

from datetime import date

import streamlit as st
from sqlalchemy.engine import make_url

from analytics.market import listings_to_frame
from data_import.normalization import parse_date, parse_money_toman
from services.backup import BackupService
from services.export_service import ExportService

from ..components import money, number, persian_date, show_recent_changes


def render(context) -> None:
    st.title("مدیریت داده و پایگاه‌داده")
    url = make_url(context.database.url)
    if url.get_backend_name() == "sqlite":
        st.write(f"پایگاه‌داده SQLite: `{url.database}`")
    else:
        st.write("پایگاه‌داده از طریق محیط پیکربندی شده است؛ اطلاعات اتصال نمایش داده نمی‌شود.")
    st.write(f"نسخه migration: `{context.database.migration_version() or 'نامشخص'}`")
    first, second = st.columns(2)
    first.metric("آگهی‌ها", number(len(context.service.list_listings())))
    second.metric("مدل‌های ثبت‌شده", number(context.service.count_vehicles()))

    st.subheader("پشتیبان‌گیری")
    backup_service = BackupService(context.database.url, context.settings)
    if st.button("ایجاد پشتیبان SQLite", type="primary"):
        try:
            path = backup_service.create_backup()
            st.success(f"پشتیبان ایجاد شد: {path}")
        except Exception as exc:
            st.error(f"پشتیبان‌گیری انجام نشد: {exc}")
    backups = backup_service.list_backups()
    if backups:
        st.write("پشتیبان‌های اخیر:")
        for path in backups[:5]:
            st.code(path.name)
    else:
        st.info("هنوز پشتیبانی ایجاد نشده است.")

    st.subheader("به‌روزرسانی قیمت و تاریخچه")
    listings = context.service.list_listings()
    if listings:
        listing_id = st.selectbox(
            "آگهی", [item.id for item in listings],
            format_func=lambda item_id: next(f"{x.brand} {x.model} — {money(x.asking_price_toman)}" for x in listings if x.id == item_id),
        )
        with st.form("price_update_form"):
            asking = st.text_input("قیمت درخواستی جدید (تومان؛ خالی یعنی بدون تغییر)")
            transaction = st.text_input("قیمت معامله جدید (تومان؛ خالی یعنی بدون تغییر)")
            observed = st.text_input("تاریخ مشاهده (میلادی یا شمسی)", value=date.today().isoformat())
            submitted = st.form_submit_button("ثبت تغییر قیمت")
        if submitted:
            try:
                new_asking = parse_money_toman(asking) if asking.strip() else None
                new_transaction = parse_money_toman(transaction) if transaction.strip() else None
                context.service.update_price(
                    listing_id, new_asking, new_transaction,
                    observed_on=parse_date(observed),
                )
                st.success("تغییر قیمت و تاریخچه ذخیره شد.")
            except Exception as exc:
                st.error(f"تغییر قیمت ذخیره نشد: {exc}")
        selected = next(item for item in listings if item.id == listing_id)
        st.write("تاریخچه قیمت آگهی انتخابی:")
        history = context.service.price_history(selected.id)
        if history:
            st.dataframe([
                {
                    "نوع": "درخواستی" if item.price_type == "asking" else "معامله",
                    "قیمت": money(item.price_toman), "تاریخ": persian_date(item.observed_on),
                }
                for item in history
            ], width="stretch", hide_index=True)
    else:
        st.info("برای به‌روزرسانی قیمت، ابتدا یک آگهی ثبت کنید.")

    st.subheader("خروجی داده")
    if listings:
        export_service = ExportService(context.settings.exports_dir)
        csv_data = export_service.listings_csv(listings)
        excel_data = export_service.listings_excel(listings)
        first, second = st.columns(2)
        first.download_button("دانلود CSV", csv_data, file_name="mashhad_listings.csv", mime="text/csv")
        second.download_button("دانلود Excel", excel_data, file_name="mashhad_listings.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        frame = listings_to_frame(listings)
        st.subheader("کیفیت داده")
        quality = []
        for column in ["trim", "engine_displacement", "transaction_price_toman", "accident_history", "listing_url"]:
            missing = int(frame[column].isna().sum()) if column in frame else len(frame)
            quality.append({"میدان": column, "مقادیر خالی": number(missing), "درصد": f"{missing / len(frame) * 100:.1f}٪"})
        st.dataframe(quality, width="stretch", hide_index=True)
    st.subheader("تغییرات اخیر قیمت")
    show_recent_changes(context.service.recent_price_history(10))
