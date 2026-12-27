"""Shared, cached application context."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from config.settings import Settings, get_settings
from database.session import Database, get_database
from services.listing_service import ListingService


@dataclass
class AppContext:
    settings: Settings
    database: Database
    service: ListingService


@st.cache_resource(show_spinner=False)
def get_context() -> AppContext:
    settings = get_settings()
    database = get_database()
    database.initialize()
    return AppContext(settings=settings, database=database, service=ListingService(database))
