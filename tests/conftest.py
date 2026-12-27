from __future__ import annotations

from datetime import date, timedelta

import pytest

from database.session import Database
from services.listing_service import ListingService


@pytest.fixture
def database(tmp_path):
    db = Database(f"sqlite:///{tmp_path / 'test.db'}")
    db.initialize()
    yield db
    db.close()


@pytest.fixture
def service(database):
    return ListingService(database)


def synthetic_payload(index: int = 0, **overrides) -> dict:
    """A clearly labelled synthetic fixture, never real market data."""

    payload = {
        "brand": "پژو", "model": "206", "trim": "TY5" if index % 2 else "V8",
        "manufacturing_year": 2018 + index % 5,
        "fuel_type": "petrol", "transmission_type": "manual",
        "engine_displacement": 1.6, "engine_cylinders": 4,
        "mileage_km": 30_000 + index * 7_000,
        "asking_price_toman": 400_000_000 + index * 15_000_000 + (index % 5) * 20_000_000,
        "transaction_price_toman": None,
        "city": "مشهد", "body_condition": "good" if index % 3 else "excellent",
        "paint_condition": "original", "accident_history": False,
        "source": "synthetic-test", "external_id": f"synthetic-{index}",
        "listing_url": None, "listing_date": date(2024, 1, 1) + timedelta(days=index),
        "last_update_date": None,
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def synthetic_listings(service):
    for index in range(30):
        service.create_listing(synthetic_payload(index))
    return service.list_listings()
