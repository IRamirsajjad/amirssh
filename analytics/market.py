"""Pandas-based descriptive market statistics.

All default prices are asking prices, not claimed transaction prices.  Callers
can explicitly select the transaction column when enough observations exist.
"""

from __future__ import annotations

from typing import Iterable, Literal

import numpy as np
import pandas as pd

from models.schemas import ListingRead

PriceField = Literal["asking_price_toman", "transaction_price_toman"]


def listings_to_frame(listings: Iterable[ListingRead]) -> pd.DataFrame:
    columns = [
        "id", "brand", "model", "trim", "manufacturing_year", "fuel_type",
        "transmission_type", "engine_displacement", "engine_cylinders", "engine_info",
        "mileage_km", "asking_price_toman", "transaction_price_toman", "city",
        "body_condition", "paint_condition", "accident_history", "external_id",
        "listing_url", "listing_date", "last_update_date", "source", "vehicle_id",
        "specification_id",
    ]
    rows = []
    for listing in listings:
        rows.append({column: getattr(listing, column, None) for column in columns})
    return pd.DataFrame(rows, columns=columns)


class MarketAnalyzer:
    def __init__(self, listings: Iterable[ListingRead], price_field: PriceField = "asking_price_toman"):
        self.frame = listings_to_frame(listings)
        if price_field not in {"asking_price_toman", "transaction_price_toman"}:
            raise ValueError("Unsupported price field")
        self.price_field = price_field
        if not self.frame.empty and price_field == "transaction_price_toman":
            self.frame = self.frame[self.frame[price_field].notna()].copy()

    @property
    def empty(self) -> bool:
        return self.frame.empty

    def summary(self) -> dict[str, float | int | None]:
        if self.empty:
            return {
                "listing_count": 0, "vehicle_count": 0, "average_price_toman": None,
                "median_price_toman": None, "min_price_toman": None, "max_price_toman": None,
                "average_mileage_km": None,
            }
        prices = pd.to_numeric(self.frame[self.price_field], errors="coerce").dropna()
        return {
            "listing_count": int(len(self.frame)),
            "vehicle_count": int(self.frame["vehicle_id"].nunique()),
            "average_price_toman": float(prices.mean()) if len(prices) else None,
            "median_price_toman": float(prices.median()) if len(prices) else None,
            "min_price_toman": float(prices.min()) if len(prices) else None,
            "max_price_toman": float(prices.max()) if len(prices) else None,
            "average_mileage_km": float(pd.to_numeric(self.frame["mileage_km"], errors="coerce").mean()),
        }

    def price_distribution(self, bins: int = 10) -> pd.DataFrame:
        if self.empty:
            return pd.DataFrame(columns=["bin", "count", "lower", "upper"])
        prices = pd.to_numeric(self.frame[self.price_field], errors="coerce").dropna()
        if prices.empty:
            return pd.DataFrame(columns=["bin", "count", "lower", "upper"])
        if prices.nunique() == 1:
            return pd.DataFrame([{"bin": "same", "count": int(len(prices)), "lower": float(prices.iloc[0]), "upper": float(prices.iloc[0])}])
        counts, edges = np.histogram(prices, bins=max(1, min(bins, 30)))
        labels = [f"{int(edges[i]):,}–{int(edges[i + 1]):,}" for i in range(len(counts))]
        return pd.DataFrame({
            "bin": labels, "count": counts.astype(int),
            "lower": edges[:-1], "upper": edges[1:],
        })

    def price_trend(self) -> pd.DataFrame:
        if self.empty:
            return pd.DataFrame(columns=["listing_date", "average_price_toman", "median_price_toman", "count"])
        frame = self.frame.dropna(subset=["listing_date", self.price_field]).copy()
        if frame.empty:
            return pd.DataFrame(columns=["listing_date", "average_price_toman", "median_price_toman", "count"])
        result = frame.groupby("listing_date")[self.price_field].agg(
            average_price_toman="mean", median_price_toman="median", count="count"
        ).reset_index().sort_values("listing_date")
        return result

    @staticmethod
    def price_history_trend(history: Iterable[object], price_type: str = "asking") -> pd.DataFrame:
        """Aggregate immutable price observations by their observation date."""

        rows = [
            {"observed_on": item.observed_on, "price": item.price_toman}
            for item in history
            if item.price_type == price_type
        ]
        frame = pd.DataFrame(rows, columns=["observed_on", "price"])
        if frame.empty:
            return pd.DataFrame(columns=["observed_on", "average_price_toman", "median_price_toman", "count"])
        return frame.groupby("observed_on")["price"].agg(
            average_price_toman="mean", median_price_toman="median", count="count"
        ).reset_index().sort_values("observed_on")

    def _group_comparison(self, columns: list[str]) -> pd.DataFrame:
        if self.empty:
            return pd.DataFrame(columns=columns + ["count", "average_price_toman", "median_price_toman", "min_price_toman", "max_price_toman"])
        frame = self.frame.dropna(subset=self.price_field).copy()
        if frame.empty:
            return pd.DataFrame(columns=columns + ["count", "average_price_toman", "median_price_toman", "min_price_toman", "max_price_toman"])
        return frame.groupby(columns, dropna=False)[self.price_field].agg(
            count="count", average_price_toman="mean", median_price_toman="median",
            min_price_toman="min", max_price_toman="max",
        ).reset_index().sort_values("average_price_toman", ascending=False)

    def model_comparison(self) -> pd.DataFrame:
        return self._group_comparison(["brand", "model"])

    def year_comparison(self) -> pd.DataFrame:
        return self._group_comparison(["manufacturing_year"])

    def condition_comparison(self) -> pd.DataFrame:
        return self._group_comparison(["body_condition"])

    def trim_comparison(self) -> pd.DataFrame:
        return self._group_comparison(["brand", "model", "trim"])

    def mileage_price_correlation(self) -> float | None:
        if self.empty:
            return None
        frame = self.frame[["mileage_km", self.price_field]].apply(pd.to_numeric, errors="coerce").dropna()
        if len(frame) < 3 or frame["mileage_km"].nunique() < 2 or frame[self.price_field].nunique() < 2:
            return None
        value = float(frame.corr().iloc[0, 1])
        return value if np.isfinite(value) else None
