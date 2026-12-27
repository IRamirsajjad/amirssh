"""Streamlit application navigation."""

from __future__ import annotations

import streamlit as st

from .context import get_context
from .styles import apply_rtl_css
from .views import analysis, assistant, entry, import_data, manage, overview


def main() -> None:
    st.set_page_config(
        page_title="Mashhad Auto Intelligence",
        page_icon="🚗",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    apply_rtl_css()
    try:
        context = get_context()
    except Exception as exc:
        st.error(f"راه‌اندازی پایگاه‌داده انجام نشد: {exc}")
        st.info("فایل log را بررسی کنید و مطمئن شوید پوشه داده قابل نوشتن است.")
        return
    with st.sidebar:
        st.title("Mashhad Auto Intelligence")
        st.caption("هوش بازار خودرو — نسخه اولیه محلی")
        page = st.radio(
            "بخش‌ها",
            ["داشبورد", "ثبت آگهی", "واردات داده", "تحلیل بازار", "دستیار خرید و فروش", "مدیریت داده"],
        )
        st.divider()
        st.caption("داده‌ها محلی و متعلق به شما هستند. هیچ داده نمونه‌ای به‌عنوان بازار واقعی نمایش داده نمی‌شود.")
    views = {
        "داشبورد": overview.render,
        "ثبت آگهی": entry.render,
        "واردات داده": import_data.render,
        "تحلیل بازار": analysis.render,
        "دستیار خرید و فروش": assistant.render,
        "مدیریت داده": manage.render,
    }
    views[page](context)


if __name__ == "__main__":
    main()
