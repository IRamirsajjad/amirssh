"""RTL and modest responsive styling for Streamlit."""

import streamlit as st


def apply_rtl_css() -> None:
    st.markdown(
        """
        <style>
        html, body, [class*="css"], [data-testid="stApp"] {
            direction: rtl;
            text-align: right;
            font-family: Tahoma, "Segoe UI", sans-serif;
        }
        [data-testid="stSidebar"] { direction: rtl; text-align: right; }
        [data-testid="stMetric"] { direction: rtl; text-align: right; }
        [data-testid="stDataFrame"] { direction: ltr; text-align: left; }
        h1, h2, h3, h4, p, label { direction: rtl; }
        .block-container { padding-top: 2rem; padding-bottom: 2rem; }
        .mai-note {
            border-right: 4px solid #d97706;
            background: #fffbeb;
            padding: .8rem 1rem;
            border-radius: .4rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
