"""CSV, Excel and in-memory row import with an auditable report."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from services.listing_service import ListingService

from .headers import map_headers
from .validation import validate_listing_payload

logger = logging.getLogger("mashhad_auto.import")


@dataclass
class ImportIssue:
    row: int
    message: str
    field: str | None = None


@dataclass
class ImportReport:
    source_name: str
    total_rows: int = 0
    imported: int = 0
    duplicates: int = 0
    updated: int = 0
    errors: list[ImportIssue] = field(default_factory=list)

    @property
    def failed(self) -> int:
        return len(self.errors)

    def as_dict(self) -> dict[str, Any]:
        return {
            "source_name": self.source_name,
            "total_rows": self.total_rows,
            "imported": self.imported,
            "duplicates": self.duplicates,
            "updated": self.updated,
            "failed": self.failed,
            "errors": [issue.__dict__ for issue in self.errors],
        }


class ListingImporter:
    def __init__(self, listing_service: ListingService, max_rows: int = 50_000):
        self.listing_service = listing_service
        self.max_rows = max_rows

    @staticmethod
    def _bytes(source: str | os.PathLike[str] | Any) -> tuple[bytes, str]:
        if hasattr(source, "read"):
            name = str(getattr(source, "name", "upload"))
            data = source.read()
            if isinstance(data, str):
                data = data.encode("utf-8")
            return bytes(data), name
        path = Path(source)
        return path.read_bytes(), path.name

    def read_table(self, source: str | os.PathLike[str] | Any) -> tuple[pd.DataFrame, str]:
        data, name = self._bytes(source)
        suffix = Path(name).suffix.casefold()
        if suffix in {".xlsx", ".xls"} or suffix == "":
            try:
                # Keep Excel dates/numbers typed so datetime and numeric cells
                # are normalized by the same boundary validators as CSV text.
                frame = pd.read_excel(BytesIO(data))
                return frame, name
            except Exception as exc:
                raise ValueError(f"Could not read Excel file: {exc}") from exc
        if suffix not in {".csv", ".txt"}:
            raise ValueError("Supported formats are CSV, XLSX and XLS")
        last_error: Exception | None = None
        for encoding in ("utf-8-sig", "cp1256"):
            try:
                frame = pd.read_csv(BytesIO(data), dtype=str, encoding=encoding)
                return frame, name
            except (UnicodeDecodeError, UnicodeError) as exc:
                last_error = exc
        raise ValueError(f"Could not decode CSV file: {last_error}")

    def import_file(
        self,
        source: str | os.PathLike[str] | Any,
        source_name: str | None = None,
        duplicate_action: str = "skip",
    ) -> ImportReport:
        frame, filename = self.read_table(source)
        kind = "excel" if Path(filename).suffix.casefold() in {".xlsx", ".xls"} else "csv"
        return self.import_dataframe(
            frame,
            source_name=source_name or filename,
            source_kind=kind,
            duplicate_action=duplicate_action,
        )

    def import_dataframe(
        self,
        frame: pd.DataFrame,
        source_name: str = "import",
        source_kind: str = "csv",
        duplicate_action: str = "skip",
    ) -> ImportReport:
        if len(frame) > self.max_rows:
            raise ValueError(f"Import exceeds the {self.max_rows:,}-row safety limit")
        report = ImportReport(source_name=source_name, total_rows=len(frame))
        headers = map_headers(list(frame.columns))
        if not headers:
            report.errors.append(ImportIssue(0, "No recognized English or Persian headers"))
            return report
        canonical_headers = list(headers.values())
        if len(canonical_headers) != len(set(canonical_headers)):
            report.errors.append(ImportIssue(0, "Multiple columns map to the same field"))
            return report
        required = {"brand", "model", "manufacturing_year", "mileage_km", "asking_price_toman", "city", "listing_date"}
        missing = sorted(required - set(headers.values()))
        if missing:
            report.errors.append(ImportIssue(0, "Missing required columns: " + ", ".join(missing)))
            return report
        for row_number, (_, row) in enumerate(frame.iterrows(), start=2):
            raw: dict[str, Any] = {}
            for original, canonical in headers.items():
                value = row[original]
                raw[canonical] = None if pd.isna(value) else value
            raw["source"] = raw.get("source") or source_name
            raw["source_kind"] = raw.get("source_kind") or source_kind
            try:
                dto = validate_listing_payload(raw)
                result = self.listing_service.create_listing(dto, duplicate_action=duplicate_action)
                if result.created:
                    report.imported += 1
                elif result.duplicate_reason == "updated_existing":
                    report.updated += 1
                else:
                    report.duplicates += 1
            except Exception as exc:  # each bad row must not roll back valid rows
                report.errors.append(ImportIssue(row_number, str(exc)))
        logger.info(
            "Import finished; source=%s rows=%s imported=%s duplicates=%s errors=%s",
            source_name, report.total_rows, report.imported, report.duplicates, report.failed,
        )
        return report

    def import_records(
        self,
        records: Iterable[dict[str, Any]],
        source_name: str = "api",
        duplicate_action: str = "skip",
    ) -> ImportReport:
        rows = list(records)
        if len(rows) > self.max_rows:
            raise ValueError(f"Import exceeds the {self.max_rows:,}-row safety limit")
        report = ImportReport(source_name=source_name, total_rows=len(rows))
        for row_number, record in enumerate(rows, start=1):
            raw = dict(record)
            raw["source"] = raw.get("source") or source_name
            raw["source_kind"] = raw.get("source_kind") or "api"
            try:
                dto = validate_listing_payload(raw)
                result = self.listing_service.create_listing(dto, duplicate_action=duplicate_action)
                if result.created:
                    report.imported += 1
                elif result.duplicate_reason == "updated_existing":
                    report.updated += 1
                else:
                    report.duplicates += 1
            except Exception as exc:
                report.errors.append(ImportIssue(row_number, str(exc)))
        return report

    @staticmethod
    def template_headers() -> list[str]:
        return [
            "brand", "model", "trim", "manufacturing_year", "fuel_type",
            "transmission_type", "engine_displacement", "engine_cylinders",
            "engine_info", "mileage_km", "asking_price_toman",
            "transaction_price_toman", "city", "body_condition",
            "paint_condition", "accident_history", "source", "external_id",
            "listing_url", "listing_date", "last_update_date",
        ]
