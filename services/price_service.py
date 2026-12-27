"""Price estimation and listing-assessment application use cases."""

from __future__ import annotations

from typing import Iterable, Literal

from analytics.comparable import ComparableFinder, ComparableMatch
from machine_learning.estimator import PriceModelTrainer, TrainedPriceModel
from config.settings import Settings, get_settings
from models.schemas import ListingRead

from .assistant import ListingAssessment, ListingAssistant


class PriceEstimationService:
    """Keep modelling and similarity business logic out of Streamlit views."""

    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        self.trainer = PriceModelTrainer(self.settings)

    def train(
        self,
        listings: Iterable[ListingRead],
        target_field: Literal["asking_price_toman", "transaction_price_toman"] = "asking_price_toman",
    ) -> TrainedPriceModel:
        return self.trainer.train(listings, target_field=target_field)

    def similar_listings(
        self, listings: Iterable[ListingRead], target: ListingRead, limit: int = 5
    ) -> list[ComparableMatch]:
        return ComparableFinder(listings).for_listing(target, limit=limit)

    def price_outliers(
        self, listings: Iterable[ListingRead], target: ListingRead,
        threshold: float = 0.15, limit: int = 20,
    ) -> tuple[list[ListingRead], list[ListingRead]]:
        return ComparableFinder(listings).price_outliers(target, threshold=threshold, limit=limit)

    def assess(
        self, model: TrainedPriceModel, listings: list[ListingRead], listing: ListingRead
    ) -> ListingAssessment:
        return ListingAssistant(
            model, listings, min_comparables=self.settings.min_comparable_listings
        ).assess(listing)
