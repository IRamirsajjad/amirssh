"""Conservative similarity scoring for buying/selling assessment."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from models.schemas import ListingRead

from data_import.normalization import normalized_key


@dataclass
class ComparableMatch:
    listing: ListingRead
    score: float
    reasons: list[str]


class ComparableFinder:
    def __init__(self, listings: Iterable[ListingRead]):
        self.listings = list(listings)

    def for_listing(self, target: ListingRead, limit: int = 5) -> list[ComparableMatch]:
        target_key = (normalized_key(target.brand), normalized_key(target.model))
        candidates: list[tuple[float, list[str], ListingRead]] = []
        for listing in self.listings:
            if listing.id == target.id:
                continue
            if (normalized_key(listing.brand), normalized_key(listing.model)) != target_key:
                continue
            year_difference = abs(listing.manufacturing_year - target.manufacturing_year)
            mileage_base = max(target.mileage_km, listing.mileage_km, 50_000)
            mileage_ratio = abs(listing.mileage_km - target.mileage_km) / mileage_base
            # Strict candidates first; a second pass below relaxes only mileage.
            if year_difference > 3 or mileage_ratio > 0.65:
                continue
            reasons = ["same model"]
            score = year_difference * 2.0 + mileage_ratio * 3.0
            if year_difference:
                reasons.append("nearby model year")
            if mileage_ratio <= 0.2:
                reasons.append("similar mileage")
            if listing.city == target.city:
                reasons.append("same city")
            else:
                score += 0.4
            if listing.body_condition == target.body_condition:
                reasons.append("same body condition")
            else:
                score += 0.5
            if listing.accident_history == target.accident_history:
                reasons.append("same accident flag")
            else:
                score += 0.7
            candidates.append((score, reasons, listing))
        if len(candidates) < limit:
            # Keep the model/year context but relax the mileage ceiling so a
            # small market can still produce a transparent comparable count.
            existing_ids = {item[2].id for item in candidates}
            for listing in self.listings:
                if listing.id in existing_ids or listing.id == target.id:
                    continue
                if (normalized_key(listing.brand), normalized_key(listing.model)) != target_key:
                    continue
                if abs(listing.manufacturing_year - target.manufacturing_year) > 5:
                    continue
                mileage_ratio = abs(listing.mileage_km - target.mileage_km) / max(
                    target.mileage_km, listing.mileage_km, 50_000
                )
                score = 5.0 + abs(listing.manufacturing_year - target.manufacturing_year) + mileage_ratio * 2
                candidates.append((score, ["same model; relaxed mileage filter"], listing))
                existing_ids.add(listing.id)
        candidates.sort(key=lambda item: (item[0], item[2].id))
        return [ComparableMatch(listing=item[2], score=item[0], reasons=item[1]) for item in candidates[:limit]]

    def price_outliers(
        self, target: ListingRead, threshold: float = 0.15, limit: int = 20
    ) -> tuple[list[ListingRead], list[ListingRead]]:
        """Return asking-price outliers relative to comparable median."""

        matches = self.for_listing(target, limit=max(limit, 10))
        if not matches:
            return [], []
        prices = [match.listing.asking_price_toman for match in matches]
        import numpy as np

        median = float(np.median(prices))
        overpriced, underpriced = [], []
        for match in matches:
            price = match.listing.asking_price_toman
            if price > median * (1 + threshold):
                overpriced.append(match.listing)
            elif price < median * (1 - threshold):
                underpriced.append(match.listing)
        return overpriced[:limit], underpriced[:limit]
