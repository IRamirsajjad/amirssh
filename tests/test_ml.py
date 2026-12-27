import pytest

from analytics.comparable import ComparableFinder
from machine_learning.estimator import InsufficientDataError, PriceModelTrainer
from services.assistant import ListingAssistant


def test_model_comparison_and_conservative_estimate(synthetic_listings):
    model = PriceModelTrainer().train(synthetic_listings)
    assert set(model.comparisons) == {"linear_regression", "random_forest", "gradient_boosting"}
    for metrics in model.comparisons.values():
        assert metrics.mae >= 0
        assert metrics.rmse >= 0
    matches = ComparableFinder(synthetic_listings).for_listing(synthetic_listings[0])
    estimate = model.estimate(synthetic_listings[0], len(matches))
    assert estimate.estimated_price_toman > 0
    assert estimate.comparable_count == len(matches)
    assessment = ListingAssistant(model, synthetic_listings).assess(synthetic_listings[0])
    assert assessment.similar_listings


def test_insufficient_data_is_refused(synthetic_listings):
    with pytest.raises(InsufficientDataError):
        PriceModelTrainer().train(synthetic_listings[:2])
    with pytest.raises(InsufficientDataError):
        PriceModelTrainer().train(synthetic_listings, target_field="transaction_price_toman")
    model = PriceModelTrainer().train(synthetic_listings)
    with pytest.raises(InsufficientDataError):
        model.estimate(synthetic_listings[0], comparable_count=0)


def test_model_round_trip_for_trusted_local_artifact(synthetic_listings, tmp_path):
    model = PriceModelTrainer().train(synthetic_listings)
    path = model.save(tmp_path / "model.joblib")
    loaded = type(model).load(path)
    assert loaded.model_name == model.model_name
    assert loaded.training_rows == model.training_rows
    assert loaded.estimate(synthetic_listings[0], comparable_count=3).estimated_price_toman > 0
