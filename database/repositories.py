"""Database queries and entity persistence used by application services."""

from __future__ import annotations

from datetime import date
from typing import Iterable

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from models.schemas import ListingCreate, ListingFilters

from .models import Listing, PriceHistory, Source, Vehicle, VehicleSpecification


def _listing_options():
    return (
        joinedload(Listing.specification).joinedload(VehicleSpecification.vehicle),
        joinedload(Listing.source),
        selectinload(Listing.price_history),
    )


def _variant_key(dto: ListingCreate) -> str:
    values = (
        dto.brand, dto.model, dto.trim or "", str(dto.manufacturing_year),
        dto.fuel_type, dto.transmission_type,
        "" if dto.engine_displacement is None else str(dto.engine_displacement),
        "" if dto.engine_cylinders is None else str(dto.engine_cylinders),
        dto.engine_info or "",
    )
    from data_import.normalization import normalized_key

    return "|".join(normalized_key(value) for value in values)


class ListingRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_or_create_source(self, dto: ListingCreate) -> Source:
        from data_import.normalization import normalized_key

        key = normalized_key(dto.source)
        source = self.session.scalar(select(Source).where(Source.name_key == key))
        if source is None:
            source = Source(name=dto.source, name_key=key, kind=dto.source_kind)
            self.session.add(source)
            self.session.flush()
        return source

    def get_or_create_specification(self, dto: ListingCreate) -> VehicleSpecification:
        from data_import.normalization import normalized_key

        vehicle_key = f"{normalized_key(dto.brand)}|{normalized_key(dto.model)}"
        vehicle = self.session.scalar(
            select(Vehicle).where(Vehicle.normalized_key == vehicle_key)
        )
        if vehicle is None:
            vehicle = Vehicle(
                brand=dto.brand, model=dto.model, normalized_key=vehicle_key
            )
            self.session.add(vehicle)
            self.session.flush()
        variant_key = _variant_key(dto)
        specification = self.session.scalar(
            select(VehicleSpecification).where(
                VehicleSpecification.variant_key == variant_key
            )
        )
        if specification is None:
            specification = VehicleSpecification(
                vehicle=vehicle,
                variant_key=variant_key,
                trim=dto.trim,
                manufacturing_year=dto.manufacturing_year,
                fuel_type=dto.fuel_type,
                transmission_type=dto.transmission_type,
                engine_displacement=dto.engine_displacement,
                engine_cylinders=dto.engine_cylinders,
                engine_info=dto.engine_info,
            )
            self.session.add(specification)
            self.session.flush()
        return specification

    def find_duplicate(self, dto: ListingCreate) -> Listing | None:
        """Look up duplicates without creating orphan vehicles/specifications."""

        from data_import.normalization import normalized_key

        if dto.listing_url:
            duplicate = self.session.scalar(
                select(Listing).where(Listing.listing_url == dto.listing_url)
            )
            if duplicate:
                return duplicate
        source = self.session.scalar(
            select(Source).where(Source.name_key == normalized_key(dto.source))
        )
        if dto.external_id and source is not None:
            duplicate = self.session.scalar(
                select(Listing).where(
                    Listing.source_id == source.id,
                    Listing.external_id == dto.external_id,
                )
            )
            if duplicate:
                return duplicate
        vehicle_key = f"{normalized_key(dto.brand)}|{normalized_key(dto.model)}"
        vehicle = self.session.scalar(
            select(Vehicle).where(Vehicle.normalized_key == vehicle_key)
        )
        if vehicle is None:
            return None
        specification = self.session.scalar(
            select(VehicleSpecification).where(
                VehicleSpecification.vehicle_id == vehicle.id,
                VehicleSpecification.variant_key == _variant_key(dto),
            )
        )
        if specification is None:
            return None
        # A conservative exact-row key catches repeated file imports without
        # treating ordinary similar advertisements as duplicates.
        return self.session.scalar(
            select(Listing).where(
                Listing.specification_id == specification.id,
                Listing.mileage_km == dto.mileage_km,
                Listing.asking_price_toman == dto.asking_price_toman,
                Listing.city == dto.city,
                Listing.listing_date == dto.listing_date,
            )
        )

    def record_price(
        self, listing: Listing, price_type: str, price_toman: int, observed_on: date
    ) -> None:
        """Insert an observation once, preserving idempotent re-imports."""

        exists = self.session.scalar(
            select(PriceHistory.id).where(
                PriceHistory.listing_id == listing.id,
                PriceHistory.price_type == price_type,
                PriceHistory.observed_on == observed_on,
                PriceHistory.price_toman == price_toman,
            )
        )
        if exists is None:
            self.session.add(PriceHistory(
                listing=listing, price_type=price_type,
                price_toman=price_toman, observed_on=observed_on,
            ))

    def create_listing(
        self, dto: ListingCreate, specification: VehicleSpecification, source: Source
    ) -> Listing:
        listing = Listing(
            specification=specification,
            source=source,
            mileage_km=dto.mileage_km,
            asking_price_toman=dto.asking_price_toman,
            transaction_price_toman=dto.transaction_price_toman,
            city=dto.city,
            body_condition=dto.body_condition,
            paint_condition=dto.paint_condition,
            accident_history=dto.accident_history,
            external_id=dto.external_id,
            listing_url=dto.listing_url,
            listing_date=dto.listing_date,
            last_update_date=dto.last_update_date or dto.listing_date,
        )
        self.session.add(listing)
        self.session.flush()
        self.record_price(
            listing, "asking", dto.asking_price_toman, dto.listing_date
        )
        if dto.transaction_price_toman is not None:
            self.record_price(
                listing, "transaction", dto.transaction_price_toman,
                dto.last_update_date or dto.listing_date,
            )
        self.session.flush()
        return listing

    def update_from_dto(self, listing: Listing, dto: ListingCreate) -> None:
        specification = self.get_or_create_specification(dto)
        source = self.get_or_create_source(dto)
        old_asking = listing.asking_price_toman
        old_transaction = listing.transaction_price_toman
        listing.specification = specification
        listing.source = source
        listing.mileage_km = dto.mileage_km
        listing.asking_price_toman = dto.asking_price_toman
        listing.transaction_price_toman = dto.transaction_price_toman
        listing.city = dto.city
        listing.body_condition = dto.body_condition
        listing.paint_condition = dto.paint_condition
        listing.accident_history = dto.accident_history
        listing.external_id = dto.external_id
        listing.listing_url = dto.listing_url
        listing.listing_date = dto.listing_date
        listing.last_update_date = dto.last_update_date or dto.listing_date
        observed_on = listing.last_update_date
        if old_asking != dto.asking_price_toman:
            self.record_price(
                listing, "asking", dto.asking_price_toman, observed_on
            )
        if old_transaction != dto.transaction_price_toman and dto.transaction_price_toman is not None:
            self.record_price(
                listing, "transaction", dto.transaction_price_toman, observed_on
            )
        self.session.flush()

    def get(self, listing_id: int) -> Listing | None:
        return self.session.scalar(
            select(Listing).where(Listing.id == listing_id).options(*_listing_options())
        )

    def all(self, filters: ListingFilters | None = None) -> list[Listing]:
        query: Select[tuple[Listing]] = select(Listing).options(*_listing_options())
        if filters:
            query = self._apply_filters(query, filters)
        return list(self.session.scalars(query.order_by(Listing.listing_date.desc(), Listing.id.desc())).unique().all())

    @staticmethod
    def _apply_filters(query: Select[tuple[Listing]], filters: ListingFilters) -> Select[tuple[Listing]]:
        from data_import.normalization import normalize_text

        query = query.join(Listing.specification).join(VehicleSpecification.vehicle)
        if filters.brand:
            brand = normalize_text(filters.brand) or ""
            query = query.where(func.lower(Vehicle.brand) == brand.casefold())
        if filters.model:
            model = normalize_text(filters.model) or ""
            query = query.where(func.lower(Vehicle.model) == model.casefold())
        if filters.manufacturing_year is not None:
            query = query.where(VehicleSpecification.manufacturing_year == filters.manufacturing_year)
        if filters.min_mileage_km is not None:
            query = query.where(Listing.mileage_km >= filters.min_mileage_km)
        if filters.max_mileage_km is not None:
            query = query.where(Listing.mileage_km <= filters.max_mileage_km)
        if filters.min_price_toman is not None:
            query = query.where(Listing.asking_price_toman >= filters.min_price_toman)
        if filters.max_price_toman is not None:
            query = query.where(Listing.asking_price_toman <= filters.max_price_toman)
        if filters.city:
            city = normalize_text(filters.city) or ""
            query = query.where(func.lower(Listing.city) == city.casefold())
        if filters.body_condition:
            query = query.where(Listing.body_condition == filters.body_condition)
        return query

    def count_vehicles(self) -> int:
        return int(self.session.scalar(select(func.count(Vehicle.id))) or 0)

    def recent_price_history(self, limit: int | None = 10) -> list[PriceHistory]:
        query = (
            select(PriceHistory)
            .options(
                joinedload(PriceHistory.listing).joinedload(Listing.specification).joinedload(VehicleSpecification.vehicle),
                joinedload(PriceHistory.listing).joinedload(Listing.source),
            )
            .order_by(PriceHistory.created_at.desc(), PriceHistory.id.desc())
        )
        if limit is not None:
            query = query.limit(limit)
        return list(self.session.scalars(query).unique().all())

    def price_history(self, listing_id: int) -> list[PriceHistory]:
        return list(
            self.session.scalars(
                select(PriceHistory)
                .where(PriceHistory.listing_id == listing_id)
                .order_by(PriceHistory.observed_on, PriceHistory.id)
            ).all()
        )
