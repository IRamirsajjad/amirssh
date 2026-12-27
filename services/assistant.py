"""Buying/selling assessment use case."""

from __future__ import annotations

from dataclasses import dataclass

from analytics.comparable import ComparableFinder
from machine_learning.estimator import InsufficientDataError, TrainedPriceModel
from models.schemas import ListingRead, PriceEstimate


@dataclass
class ListingAssessment:
    listing: ListingRead
    estimate: PriceEstimate
    similar_listings: list[ListingRead]
    overpriced: list[ListingRead]
    underpriced: list[ListingRead]


class ListingAssistant:
    def __init__(self, model: TrainedPriceModel, listings: list[ListingRead], min_comparables: int = 3):
        self.model = model
        self.listings = listings
        self.min_comparables = min_comparables

    def assess(self, listing: ListingRead) -> ListingAssessment:
        finder = ComparableFinder(self.listings)
        matches = finder.for_listing(listing, limit=max(5, self.min_comparables))
        if len(matches) < self.min_comparables:
            raise InsufficientDataError(
                f"At least {self.min_comparables} comparable listings are required; found {len(matches)}"
            )
        estimate = self.model.estimate(listing, len(matches), self.min_comparables)
        overpriced, underpriced = finder.price_outliers(listing)
        return ListingAssessment(
            listing=listing,
            estimate=estimate,
            similar_listings=[match.listing for match in matches],
            overpriced=overpriced,
            underpriced=underpriced,
        )
