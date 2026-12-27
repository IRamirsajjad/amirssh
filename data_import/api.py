"""Generic authorized HTTP API import boundary.

This adapter does not know about or bypass any platform.  It only performs a
caller-configured GET to an official API endpoint and feeds JSON rows through
the same validation/import pipeline as user-provided files.
"""

from __future__ import annotations

import json
import os
from typing import Any
from urllib.request import Request, urlopen

from services.listing_service import ListingService

from .importer import ImportReport


class AuthorizedAPIImporter:
    def __init__(self, listing_service: ListingService, timeout_seconds: int = 20):
        self.listing_service = listing_service
        self.timeout_seconds = timeout_seconds

    def import_endpoint(
        self,
        endpoint_url: str,
        source_name: str,
        token_env: str | None = None,
        duplicate_action: str = "skip",
    ) -> ImportReport:
        if not endpoint_url.startswith("https://"):
            raise ValueError("Authorized API endpoint must use HTTPS")
        headers = {"Accept": "application/json", "User-Agent": "MashhadAutoIntelligence/1.0"}
        if token_env:
            token = os.getenv(token_env)
            if not token:
                raise ValueError(f"Environment variable {token_env} is not set")
            headers["Authorization"] = f"Bearer {token}"
        request = Request(endpoint_url, headers=headers, method="GET")
        with urlopen(request, timeout=self.timeout_seconds) as response:
            payload: Any = json.loads(response.read().decode("utf-8"))
        if isinstance(payload, dict):
            payload = payload.get("results", payload.get("listings", []))
        if not isinstance(payload, list) or not all(isinstance(row, dict) for row in payload):
            raise ValueError("API response must be a list of listing objects or a results/listings list")
        from .importer import ListingImporter

        return ListingImporter(self.listing_service).import_records(
            payload, source_name=source_name, duplicate_action=duplicate_action
        )
