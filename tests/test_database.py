from datetime import date

from database.models import Listing, PriceHistory, Vehicle, VehicleSpecification
from database.repositories import ListingRepository
from models.schemas import ListingFilters
from services.listing_service import ListingService

from .conftest import synthetic_payload


def test_migration_and_normalized_entities(database, service):
    assert database.migration_version() == "001_initial"
    result = service.create_listing(synthetic_payload(0))
    assert result.created
    assert result.listing.id == 1
    with database.session_scope() as session:
        assert session.query(Vehicle).count() == 1
        assert session.query(VehicleSpecification).count() == 1
        assert session.query(Listing).count() == 1
        assert session.query(PriceHistory).count() == 1


def test_duplicate_url_and_price_history(service):
    first = service.create_listing(synthetic_payload(0, listing_url="https://example.test/car/1"))
    duplicate = service.create_listing(synthetic_payload(1, listing_url="https://example.test/car/1"))
    assert not duplicate.created
    assert duplicate.duplicate_reason == "duplicate"
    updated = service.update_price(first.listing.id, asking_price_toman=450_000_000, observed_on=date(2024, 2, 1))
    assert updated.asking_price_toman == 450_000_000
    history = service.price_history(first.listing.id)
    assert [item.price_toman for item in history] == [400_000_000 + 0, 450_000_000]
    assert len(history) == 2


def test_filters_and_specification_reuse(service):
    service.create_listing(synthetic_payload(0))
    service.create_listing(synthetic_payload(1, manufacturing_year=2022, mileage_km=90_000))
    reads = service.list_listings()
    assert len(reads) == 2
    assert reads[0].vehicle_id == reads[1].vehicle_id
    assert reads[0].specification_id != reads[1].specification_id
    filtered = service.list_listings(ListingFilters(manufacturing_year=2022))
    assert len(filtered) == 1
    assert len(service.list_listings(ListingFilters(brand="  پژو  "))) == 2


def test_skipped_duplicate_does_not_create_orphan_variant(database, service):
    service.create_listing(synthetic_payload(0))
    service.create_listing(synthetic_payload(99, listing_url="https://example.test/existing"))
    # Use the same URL as an existing row but a new specification; the lookup
    # must happen before any new variant is inserted.
    service.create_listing(synthetic_payload(100, listing_url="https://example.test/existing"))
    with database.session_scope() as session:
        assert session.query(VehicleSpecification).count() == 2


def test_price_observation_is_idempotent(service):
    result = service.create_listing(synthetic_payload(0))
    service.update_price(result.listing.id, asking_price_toman=450_000_000, observed_on=date(2024, 2, 1))
    service.update_price(result.listing.id, asking_price_toman=450_000_000, observed_on=date(2024, 2, 1))
    assert len(service.price_history(result.listing.id)) == 2


def test_exact_row_is_duplicate_across_source_labels(service):
    first = service.create_listing(synthetic_payload(0, source="first-file"))
    second = service.create_listing(synthetic_payload(0, source="second-file"))
    assert first.created
    assert not second.created
    assert second.duplicate_reason == "duplicate"
    assert len(service.list_listings()) == 1
