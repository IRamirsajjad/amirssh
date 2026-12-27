"""Validated contracts shared by import, services, analytics and the UI."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

BodyCondition = Literal["excellent", "good", "fair", "poor", "unknown"]
PaintCondition = Literal["original", "repainted", "partial", "unknown"]
FuelType = Literal["petrol", "diesel", "lpg", "hybrid", "electric", "unknown"]
TransmissionType = Literal["manual", "automatic", "cvt", "unknown"]


class ListingCreate(BaseModel):
    """Flat import/manual-entry DTO; the service splits it into entities."""

    model_config = ConfigDict(extra="ignore")

    brand: str = Field(min_length=1, max_length=100)
    model: str = Field(min_length=1, max_length=100)
    trim: str | None = Field(default=None, max_length=120)
    manufacturing_year: int = Field(ge=1900, le=2100)
    fuel_type: FuelType = "unknown"
    transmission_type: TransmissionType = "unknown"
    engine_displacement: float | None = Field(default=None, gt=0, le=20)
    engine_cylinders: int | None = Field(default=None, ge=1, le=16)
    engine_info: str | None = Field(default=None, max_length=300)

    mileage_km: int = Field(ge=0, le=10_000_000)
    asking_price_toman: int = Field(gt=0, le=10_000_000_000_000)
    transaction_price_toman: int | None = Field(
        default=None, gt=0, le=10_000_000_000_000
    )
    city: str = Field(min_length=1, max_length=100)
    body_condition: BodyCondition = "unknown"
    paint_condition: PaintCondition = "unknown"
    accident_history: bool | None = None

    source: str = Field(default="manual", min_length=1, max_length=120)
    source_kind: str = Field(default="manual", max_length=30)
    external_id: str | None = Field(default=None, max_length=200)
    listing_url: str | None = Field(default=None, max_length=2000)
    listing_date: date = Field(default_factory=date.today)
    last_update_date: date | None = None

    @field_validator("listing_url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        if value and not value.startswith(("https://", "http://")):
            raise ValueError("Listing URL must use http or https")
        return value


class ListingFilters(BaseModel):
    """Optional filters; None means no restriction."""

    brand: str | None = None
    model: str | None = None
    manufacturing_year: int | None = None
    min_mileage_km: int | None = Field(default=None, ge=0)
    max_mileage_km: int | None = Field(default=None, ge=0)
    min_price_toman: int | None = Field(default=None, ge=0)
    max_price_toman: int | None = Field(default=None, ge=0)
    city: str | None = None
    body_condition: str | None = None


class ListingRead(BaseModel):
    """Safe, flat representation used by tables and exports."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    brand: str
    model: str
    trim: str | None
    manufacturing_year: int
    mileage_km: int
    asking_price_toman: int
    transaction_price_toman: int | None
    city: str
    body_condition: str
    paint_condition: str
    accident_history: bool | None
    specification_id: int
    vehicle_id: int
    fuel_type: str
    transmission_type: str
    engine_displacement: float | None
    engine_cylinders: int | None
    engine_info: str | None
    source: str
    listing_url: str | None
    listing_date: date
    last_update_date: date | None

    @classmethod
    def from_listing(cls, listing) -> "ListingRead":
        specification = listing.specification
        vehicle = specification.vehicle
        return cls(
            id=listing.id,
            brand=vehicle.brand,
            model=vehicle.model,
            trim=specification.trim,
            manufacturing_year=specification.manufacturing_year,
            mileage_km=listing.mileage_km,
            asking_price_toman=listing.asking_price_toman,
            transaction_price_toman=listing.transaction_price_toman,
            city=listing.city,
            body_condition=listing.body_condition,
            paint_condition=listing.paint_condition,
            accident_history=listing.accident_history,
            specification_id=listing.specification_id,
            vehicle_id=specification.vehicle_id,
            fuel_type=specification.fuel_type,
            transmission_type=specification.transmission_type,
            engine_displacement=specification.engine_displacement,
            engine_cylinders=specification.engine_cylinders,
            engine_info=specification.engine_info,
            source=listing.source.name,
            listing_url=listing.listing_url,
            listing_date=listing.listing_date,
            last_update_date=listing.last_update_date,
        )


class ModelMetrics(BaseModel):
    mae: float
    rmse: float
    r2: float | None
    training_rows: int
    test_rows: int


class PriceEstimate(BaseModel):
    estimated_price_toman: int
    asking_price_toman: int
    difference_toman: int
    difference_percent: float
    confidence: Literal["low", "medium", "high"]
    confidence_score: float = Field(ge=0, le=1)
    comparable_count: int
    model_name: str
    metrics: ModelMetrics
    limitations: list[str]
    factors: list[str]
