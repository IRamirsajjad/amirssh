"""Linear, random-forest and gradient-boosting price models.

The asking price is the target by default and is never an input feature.  A
transaction-price target is available only when explicitly requested and has
enough non-null observations.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Literal

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from analytics.market import listings_to_frame
from config.settings import Settings, get_settings
from models.schemas import ListingRead, ModelMetrics, PriceEstimate

MODEL_NAMES = ("linear_regression", "random_forest", "gradient_boosting")
NUMERIC_FEATURES = [
    "manufacturing_year", "mileage_km", "engine_displacement", "engine_cylinders",
]
CATEGORICAL_FEATURES = [
    "brand", "model", "trim", "fuel_type", "transmission_type", "city",
    "body_condition", "paint_condition", "accident_history",
]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES


class InsufficientDataError(ValueError):
    """Raised instead of emitting an unsupported price estimate."""


def _feature_row(listing: ListingRead) -> dict[str, object]:
    return {
        "manufacturing_year": listing.manufacturing_year,
        "mileage_km": listing.mileage_km,
        "engine_displacement": listing.engine_displacement,
        "engine_cylinders": listing.engine_cylinders,
        "brand": str(listing.brand or "unknown"),
        "model": str(listing.model or "unknown"),
        "trim": str(listing.trim or "unknown"),
        "fuel_type": str(listing.fuel_type or "unknown"),
        "transmission_type": str(listing.transmission_type or "unknown"),
        "city": str(listing.city or "unknown"),
        "body_condition": str(listing.body_condition or "unknown"),
        "paint_condition": str(listing.paint_condition or "unknown"),
        "accident_history": (
            "unknown" if listing.accident_history is None
            else "yes" if listing.accident_history else "no"
        ),
    }


def _features_from_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Build model features while treating pandas NaN as missing, not text."""

    rows = []
    for _, row in frame.iterrows():
        values: dict[str, object] = {}
        for column in FEATURE_COLUMNS:
            value = row.get(column)
            missing = value is None or (not isinstance(value, (list, dict)) and pd.isna(value))
            if column in CATEGORICAL_FEATURES:
                if column == "accident_history":
                    values[column] = "unknown" if missing else "yes" if bool(value) else "no"
                else:
                    values[column] = "unknown" if missing else str(value)
            else:
                values[column] = None if missing else float(value) if column == "engine_displacement" else int(value)
        rows.append(values)
    return pd.DataFrame(rows, columns=FEATURE_COLUMNS)


def _features_for_listings(listings: Iterable[ListingRead]) -> pd.DataFrame:
    rows = [_feature_row(listing) for listing in listings]
    return pd.DataFrame(rows, columns=FEATURE_COLUMNS)


def _make_pipeline(model_name: str, random_state: int) -> Pipeline:
    numeric_steps = [("imputer", SimpleImputer(strategy="median", keep_empty_features=True))]
    if model_name == "linear_regression":
        numeric_steps.append(("scale", StandardScaler()))
    numeric = Pipeline(numeric_steps)
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value="unknown")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    preprocess = ColumnTransformer([
        ("numeric", numeric, NUMERIC_FEATURES),
        ("categorical", categorical, CATEGORICAL_FEATURES),
    ])
    if model_name == "linear_regression":
        regressor = LinearRegression()
    elif model_name == "random_forest":
        regressor = RandomForestRegressor(
            n_estimators=60, max_depth=12, min_samples_leaf=2,
            random_state=random_state, n_jobs=1,
        )
    elif model_name == "gradient_boosting":
        regressor = GradientBoostingRegressor(
            n_estimators=80, learning_rate=0.05, max_depth=3,
            random_state=random_state,
        )
    else:
        raise ValueError(f"Unknown model: {model_name}")
    return Pipeline([("preprocess", preprocess), ("regressor", regressor)])


@dataclass
class TrainedPriceModel:
    pipeline: Pipeline
    model_name: str
    metrics: ModelMetrics
    comparisons: dict[str, ModelMetrics]
    target_field: str
    training_rows: int
    random_state: int
    min_training_rows: int = 12

    def estimate(
        self,
        listing: ListingRead,
        comparable_count: int,
        min_comparable_listings: int = 3,
    ) -> PriceEstimate:
        if self.training_rows < self.min_training_rows:
            raise InsufficientDataError(
                f"The model has fewer than {self.min_training_rows} training rows"
            )
        if comparable_count < min_comparable_listings:
            raise InsufficientDataError(
                f"At least {min_comparable_listings} comparable listings are required; "
                f"found {comparable_count}"
            )
        features = _features_for_listings([listing])
        prediction = float(self.pipeline.predict(features)[0])
        if not np.isfinite(prediction) or prediction <= 0:
            raise InsufficientDataError("The model produced an invalid non-positive estimate")
        estimated = max(10_000, int(round(prediction / 10_000) * 10_000))
        difference = listing.asking_price_toman - estimated
        difference_percent = difference / estimated * 100
        r2 = self.metrics.r2 if self.metrics.r2 is not None else 0.0
        r2_component = min(1.0, max(0.0, r2))
        comparable_component = min(1.0, comparable_count / 10)
        error_component = min(1.0, max(0.0, 1 - self.metrics.mae / max(listing.asking_price_toman, 1)))
        confidence_score = 0.5 * r2_component + 0.3 * comparable_component + 0.2 * error_component
        confidence = "high" if confidence_score >= 0.70 else "medium" if confidence_score >= 0.40 else "low"
        target_label = "قیمت معامله" if self.target_field == "transaction_price_toman" else "قیمت درخواستی"
        limitations = [
            f"این برآورد بر اساس {target_label} آموزش دیده و قیمت قطعی معامله را تضمین نمی‌کند.",
            "داده‌های محدود، تغییرات بازار و نقص مشخصات می‌توانند دقت برآورد را کاهش دهند.",
            "اختلاف قیمت با آگهی‌های مشابه، به‌تنهایی دلیل گران‌فروشی یا ارزان‌فروشی قطعی نیست.",
        ]
        factors = [
            "سال ساخت، کارکرد، تیپ، شهر، وضعیت بدنه و سابقه تصادف به‌عنوان ویژگی‌های مدل استفاده شده‌اند.",
            f"{comparable_count} آگهی مشابه در محاسبه این برآورد لحاظ شده است.",
            "این عوامل توصیف ویژگی‌های مدل هستند و به‌معنای اثبات رابطه علت و معلولی نیستند.",
        ]
        return PriceEstimate(
            estimated_price_toman=estimated,
            asking_price_toman=listing.asking_price_toman,
            difference_toman=difference,
            difference_percent=difference_percent,
            confidence=confidence,
            confidence_score=confidence_score,
            comparable_count=comparable_count,
            model_name=self.model_name,
            metrics=self.metrics,
            limitations=limitations,
            factors=factors,
        )

    def save(self, path: str | Path) -> Path:
        """Save only to a trusted local path; never load an untrusted model file."""

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)
        return path

    @classmethod
    def load(cls, path: str | Path) -> "TrainedPriceModel":
        # Joblib pickle files are executable content: callers must only load
        # artifacts they created or explicitly trust.
        model = joblib.load(path)
        if not isinstance(model, cls):
            raise ValueError("File does not contain a TrainedPriceModel")
        return model


class PriceModelTrainer:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    def train(
        self,
        listings: Iterable[ListingRead],
        target_field: Literal["asking_price_toman", "transaction_price_toman"] = "asking_price_toman",
    ) -> TrainedPriceModel:
        listings = list(listings)
        frame = listings_to_frame(listings)
        if target_field not in {"asking_price_toman", "transaction_price_toman"}:
            raise ValueError("Unsupported target field")
        if frame.empty:
            raise InsufficientDataError("No listings are available for training")
        frame = frame[pd.to_numeric(frame[target_field], errors="coerce").notna()].copy()
        frame = frame[pd.to_numeric(frame[target_field], errors="coerce") > 0].copy()
        if len(frame) < self.settings.min_training_rows:
            raise InsufficientDataError(
                f"At least {self.settings.min_training_rows} rows with {target_field} are required; "
                f"found {len(frame)}"
            )
        y = pd.to_numeric(frame[target_field], errors="coerce").to_numpy(dtype=float)
        if np.unique(y).size < 2:
            raise InsufficientDataError("Training prices must contain at least two distinct values")
        X = _features_from_frame(frame)
        # The feature frame and target frame must have exactly the same order.
        if len(X) != len(y):
            raise InsufficientDataError("Feature and target rows could not be aligned")
        test_size = max(2, int(round(len(frame) * 0.20)))
        test_size = min(test_size, len(frame) - 4)
        if test_size < 2:
            raise InsufficientDataError("Not enough rows for a holdout evaluation")
        indices = np.arange(len(frame))
        train_indices, test_indices = train_test_split(
            indices, test_size=test_size, random_state=self.settings.random_state
        )
        X_train, X_test = X.iloc[train_indices], X.iloc[test_indices]
        y_train, y_test = y[train_indices], y[test_indices]
        comparisons: dict[str, ModelMetrics] = {}
        for name in MODEL_NAMES:
            pipeline = _make_pipeline(name, self.settings.random_state)
            pipeline.fit(X_train, y_train)
            predictions = pipeline.predict(X_test)
            r2 = float(r2_score(y_test, predictions)) if len(y_test) >= 2 else None
            if r2 is not None and not np.isfinite(r2):
                r2 = None
            comparisons[name] = ModelMetrics(
                mae=float(mean_absolute_error(y_test, predictions)),
                rmse=float(np.sqrt(mean_squared_error(y_test, predictions))),
                r2=r2,
                training_rows=len(train_indices),
                test_rows=len(test_indices),
            )
        selected = min(
            MODEL_NAMES,
            key=lambda name: (comparisons[name].rmse, MODEL_NAMES.index(name)),
        )
        # Evaluation remains holdout-based; the deployable pipeline is refit on
        # all rows only after model selection.
        final_pipeline = _make_pipeline(selected, self.settings.random_state)
        final_pipeline.fit(X, y)
        return TrainedPriceModel(
            pipeline=final_pipeline,
            model_name=selected,
            metrics=comparisons[selected],
            comparisons=comparisons,
            target_field=target_field,
            training_rows=len(frame),
            random_state=self.settings.random_state,
            min_training_rows=self.settings.min_training_rows,
        )
