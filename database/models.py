"""Normalized persistence model for vehicles, variants and advertisements."""

from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    name_key: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(30), nullable=False, default="manual")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    listings: Mapped[list["Listing"]] = relationship(back_populates="source")


class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (
        UniqueConstraint("brand", "model", name="uq_vehicle_brand_model"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    normalized_key: Mapped[str] = mapped_column(String(220), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    specifications: Mapped[list["VehicleSpecification"]] = relationship(
        back_populates="vehicle", cascade="all, delete-orphan"
    )


class VehicleSpecification(Base):
    __tablename__ = "vehicle_specifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    vehicle_id: Mapped[int] = mapped_column(
        ForeignKey("vehicles.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    variant_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    trim: Mapped[str | None] = mapped_column(String(120))
    manufacturing_year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    fuel_type: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    transmission_type: Mapped[str] = mapped_column(
        String(30), nullable=False, default="unknown"
    )
    engine_displacement: Mapped[float | None] = mapped_column(Float)
    engine_cylinders: Mapped[int | None] = mapped_column(Integer)
    engine_info: Mapped[str | None] = mapped_column(String(300))

    vehicle: Mapped[Vehicle] = relationship(back_populates="specifications")
    listings: Mapped[list["Listing"]] = relationship(back_populates="specification")


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        UniqueConstraint("source_id", "external_id", name="uq_listing_source_external"),
        Index("ix_listings_spec_price", "specification_id", "asking_price_toman"),
        Index("ix_listings_city_price", "city", "asking_price_toman"),
        Index("ix_listings_mileage", "mileage_km"),
        Index("ix_listings_listing_date", "listing_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    specification_id: Mapped[int] = mapped_column(
        ForeignKey("vehicle_specifications.id", ondelete="RESTRICT"), nullable=False
    )
    source_id: Mapped[int] = mapped_column(
        ForeignKey("sources.id", ondelete="RESTRICT"), nullable=False
    )
    mileage_km: Mapped[int] = mapped_column(Integer, nullable=False)
    asking_price_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_price_toman: Mapped[int | None] = mapped_column(Integer)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    body_condition: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    paint_condition: Mapped[str] = mapped_column(String(30), nullable=False, default="unknown")
    accident_history: Mapped[bool | None] = mapped_column(Boolean)
    external_id: Mapped[str | None] = mapped_column(String(200))
    listing_url: Mapped[str | None] = mapped_column(String(2000), unique=True)
    listing_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    last_update_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    specification: Mapped[VehicleSpecification] = relationship(
        back_populates="listings"
    )
    source: Mapped[Source] = relationship(back_populates="listings")
    price_history: Mapped[list["PriceHistory"]] = relationship(
        back_populates="listing",
        cascade="all, delete-orphan",
        order_by="PriceHistory.observed_on",
    )

    @property
    def vehicle(self) -> Vehicle:
        return self.specification.vehicle


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (
        UniqueConstraint(
            "listing_id",
            "price_type",
            "observed_on",
            "price_toman",
            name="uq_price_history_observation",
        ),
        Index("ix_price_history_listing_date", "listing_id", "observed_on"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"), nullable=False
    )
    price_type: Mapped[str] = mapped_column(String(20), nullable=False, default="asking")
    price_toman: Mapped[int] = mapped_column(Integer, nullable=False)
    observed_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    listing: Mapped[Listing] = relationship(back_populates="price_history")


# Import models so Alembic can discover all tables.
__all__ = ["Source", "Vehicle", "VehicleSpecification", "Listing", "PriceHistory"]
