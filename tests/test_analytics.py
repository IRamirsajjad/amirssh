from types import SimpleNamespace

from analytics.market import MarketAnalyzer


def test_market_statistics_and_comparisons(synthetic_listings):
    analyzer = MarketAnalyzer(synthetic_listings)
    summary = analyzer.summary()
    assert summary["listing_count"] == 30
    assert summary["average_price_toman"] > 0
    assert summary["median_price_toman"] > 0
    assert not analyzer.price_trend().empty
    assert not analyzer.model_comparison().empty
    assert not analyzer.year_comparison().empty
    assert analyzer.mileage_price_correlation() is not None
    assert not analyzer.price_distribution().empty


def test_empty_and_transaction_analysis(synthetic_listings):
    empty = MarketAnalyzer([])
    assert empty.summary()["listing_count"] == 0
    transactions = MarketAnalyzer(synthetic_listings, price_field="transaction_price_toman")
    assert transactions.empty


def test_price_history_trend_uses_observation_dates():
    from datetime import date

    history = [
        SimpleNamespace(price_type="asking", price_toman=100, observed_on=date(2024, 1, 1)),
        SimpleNamespace(price_type="asking", price_toman=120, observed_on=date(2024, 1, 1)),
        SimpleNamespace(price_type="asking", price_toman=150, observed_on=date(2024, 2, 1)),
        SimpleNamespace(price_type="transaction", price_toman=999, observed_on=date(2024, 2, 1)),
    ]
    trend = MarketAnalyzer.price_history_trend(history)
    assert list(trend["observed_on"]) == [date(2024, 1, 1), date(2024, 2, 1)]
    assert trend.iloc[0]["average_price_toman"] == 110
    assert trend.iloc[1]["average_price_toman"] == 150
