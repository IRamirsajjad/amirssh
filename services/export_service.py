"""Tabular exports for user-provided and analysed listing data."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

from analytics.market import listings_to_frame
from models.schemas import ListingRead


class ExportService:
    def __init__(self, exports_dir: Path):
        self.exports_dir = Path(exports_dir)
        self.exports_dir.mkdir(parents=True, exist_ok=True)

    def listings_csv(self, listings: Iterable[ListingRead]) -> bytes:
        frame = listings_to_frame(listings)
        return frame.to_csv(index=False).encode("utf-8-sig")

    def listings_excel(self, listings: Iterable[ListingRead]) -> bytes:
        from io import BytesIO

        buffer = BytesIO()
        listings_to_frame(listings).to_excel(buffer, index=False, engine="openpyxl")
        return buffer.getvalue()

    def save_csv(self, listings: Iterable[ListingRead], filename: str = "listings.csv") -> Path:
        path = self.exports_dir / Path(filename).name
        path.write_bytes(self.listings_csv(listings))
        return path
