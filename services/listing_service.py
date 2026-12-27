"""Transactional listing use cases, including duplicates and price history."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from typing import Any

from database.repositories import ListingRepository
from database.session import Database
from models.schemas import ListingCreate, ListingFilters, ListingRead

from data_import.validation import validate_listing_payload

logger = logging.getLogger("mashhad_auto.listings")


@dataclass
class ListingResult:
    listing: Any
    created: bool
    duplicate_reason: str | None = None


class ListingService:
    def __init__(self, database: Database):
        self.database = database

    def create_listing(
        self, payload: dict[str, Any] | ListingCreate, duplicate_action: str = "skip"
    ) -> ListingResult:
        if duplicate_action not in {"skip", "update"}:
            raise ValueError("duplicate_action must be skip or update")
        dto = payload if isinstance(payload, ListingCreate) else validate_listing_payload(payload)
        with self.database.session_scope() as session:
            repository = ListingRepository(session)
            duplicate = repository.find_duplicate(dto)
            if duplicate is not None:
                if duplicate_action == "update":
                    repository.update_from_dto(duplicate, dto)
                    logger.info("Listing updated from duplicate import; id=%s", duplicate.id)
                    return ListingResult(duplicate, False, "updated_existing")
                logger.info("Duplicate listing skipped; id=%s", duplicate.id)
                return ListingResult(duplicate, False, "duplicate")
            specification = repository.get_or_create_specification(dto)
            source = repository.get_or_create_source(dto)
            listing = repository.create_listing(dto, specification, source)
            logger.info("Listing created; id=%s", listing.id)
            return ListingResult(listing, True)

    def update_price(
        self,
        listing_id: int,
        asking_price_toman: int | None = None,
        transaction_price_toman: int | None = None,
        observed_on: date | None = None,
    ) -> ListingRead:
        if asking_price_toman is None and transaction_price_toman is None:
            raise ValueError("At least one new price is required")
        if asking_price_toman is not None and asking_price_toman <= 0:
            raise ValueError("Asking price must be positive")
        if transaction_price_toman is not None and transaction_price_toman <= 0:
            raise ValueError("Transaction price must be positive")
        with self.database.session_scope() as session:
            repository = ListingRepository(session)
            listing = repository.get(listing_id)
            if listing is None:
                raise ValueError(f"Listing {listing_id} was not found")
            observed_on = observed_on or date.today()
            if asking_price_toman is not None and asking_price_toman != listing.asking_price_toman:
                listing.asking_price_toman = asking_price_toman
                repository.record_price(
                    listing, "asking", asking_price_toman, observed_on
                )
            if transaction_price_toman is not None and transaction_price_toman != listing.transaction_price_toman:
                listing.transaction_price_toman = transaction_price_toman
                repository.record_price(
                    listing, "transaction", transaction_price_toman, observed_on
                )
            listing.last_update_date = observed_on
            session.flush()
            logger.info("Listing price updated; id=%s", listing.id)
            return ListingRead.from_listing(listing)

    def get_listing(self, listing_id: int) -> ListingRead | None:
        with self.database.session_scope() as session:
            listing = ListingRepository(session).get(listing_id)
            return ListingRead.from_listing(listing) if listing else None

    def list_listings(self, filters: ListingFilters | None = None) -> list[ListingRead]:
        with self.database.session_scope() as session:
            return [
                ListingRead.from_listing(listing)
                for listing in ListingRepository(session).all(filters)
            ]

    def list_orm_listings(self, filters: ListingFilters | None = None) -> list[Any]:
        """Internal analytics boundary; callers must not mutate returned objects."""

        with self.database.session_scope() as session:
            listings = ListingRepository(session).all(filters)
            # Detach while relationships are loaded; analytics only reads them.
            for listing in listings:
                session.expunge(listing)
            return listings

    def count_vehicles(self) -> int:
        with self.database.session_scope() as session:
            return ListingRepository(session).count_vehicles()

    def recent_price_history(self, limit: int | None = 10) -> list[Any]:
        with self.database.session_scope() as session:
            history = ListingRepository(session).recent_price_history(limit)
            for item in history:
                session.expunge(item)
                if item.listing:
                    session.expunge(item.listing)
            return history

    def price_history(self, listing_id: int) -> list[Any]:
        with self.database.session_scope() as session:
            history = ListingRepository(session).price_history(listing_id)
            for item in history:
                session.expunge(item)
            return history
