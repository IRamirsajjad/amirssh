from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from config.settings import get_settings
from database.session import Database, get_database
from dashboard.context import get_context

from .conftest import synthetic_payload


@pytest.fixture(autouse=True)
def reset_application_caches():
    get_context.clear()
    get_database.cache_clear()
    get_settings.cache_clear()
    yield
    get_context.clear()
    get_database.cache_clear()
    get_settings.cache_clear()


def _app():
    return AppTest.from_file(Path(__file__).parents[1] / "app.py", default_timeout=60)


def test_empty_dashboard_renders_without_exception(tmp_path, monkeypatch):
    monkeypatch.delenv("MAI_DATABASE_URL", raising=False)
    monkeypatch.setenv("MAI_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("MAI_EXPORTS_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("MAI_LOGS_DIR", str(tmp_path / "logs"))
    app = _app()
    app.run()
    assert not app.exception
    assert any("داشبورد" in item.value for item in app.title)


def test_all_populated_pages_render_without_exception(tmp_path, monkeypatch):
    database_path = tmp_path / "populated.db"
    database_url = f"sqlite:///{database_path}"
    monkeypatch.setenv("MAI_DATABASE_URL", database_url)
    monkeypatch.setenv("MAI_EXPORTS_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("MAI_LOGS_DIR", str(tmp_path / "logs"))
    database = Database(database_url)
    database.initialize()
    from services.listing_service import ListingService

    service = ListingService(database)
    for index in range(15):
        service.create_listing(synthetic_payload(index))
    database.close()

    app = _app()
    app.run()
    for page in ["داشبورد", "ثبت آگهی", "واردات داده", "تحلیل بازار", "دستیار خرید و فروش", "مدیریت داده"]:
        app.sidebar.radio[0].set_value(page)
        app.run()
        assert not app.exception, (page, [item.message for item in app.exception])
