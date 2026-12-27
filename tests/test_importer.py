from __future__ import annotations

import pandas as pd

from data_import.importer import ListingImporter
from data_import.headers import map_headers

from .conftest import synthetic_payload


def test_csv_import_report_and_duplicate(service, tmp_path):
    rows = [synthetic_payload(0), synthetic_payload(1), synthetic_payload(0)]
    # The third row is an exact duplicate of the first, including its external id.
    frame = pd.DataFrame(rows)
    path = tmp_path / "synthetic.csv"
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    report = ListingImporter(service).import_file(path, source_name="synthetic-test")
    assert report.total_rows == 3
    assert report.imported == 2
    assert report.duplicates == 1
    assert report.failed == 0


def test_persian_headers_and_bad_row(service, tmp_path):
    frame = pd.DataFrame([{
        "برند": "پژو", "مدل": "206", "سال ساخت": "۱۳۹۹", "کیلومتر": "۸۰٬۰۰۰",
        "قیمت آگهی": "۵۰۰٬۰۰۰٬۰۰۰", "شهر": "مشهد", "تاریخ آگهی": "۱۴۰۳/۰۱/۰۱",
    }, {
        "برند": "پژو", "مدل": "206", "سال ساخت": "invalid", "کیلومتر": "۱",
        "قیمت آگهی": "۲", "شهر": "مشهد", "تاریخ آگهی": "۱۴۰۳/۰۱/۰۱",
    }])
    path = tmp_path / "persian.xlsx"
    frame.to_excel(path, index=False, engine="openpyxl")
    assert map_headers(list(frame.columns))["برند"] == "brand"
    report = ListingImporter(service).import_file(path)
    assert report.imported == 1
    assert report.failed == 1


def test_empty_template_has_no_fake_market_rows(service):
    report = ListingImporter(service).import_dataframe(pd.DataFrame(columns=["brand"]))
    assert report.imported == 0
    assert report.failed == 1
