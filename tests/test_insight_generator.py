from app.services.insight_generator import build_rule_based_insight


def facts(**changes):
    base = {
        "total_revenue": 14496550.0,
        "days_of_data": 365,
        "top_product": "Power Bank",
        "top_units": 1369,
        "growth_rate": 8.5,
        "best_weekday": "Saturday",
        "best_weekday_lift": 35.2,
        "forecast_total": 1211519.0,
        "forecast_change": 12.3,
        "forecast_accuracy": 82.3,
        "baseline_used": False,
    }
    base.update(changes)
    return base


def test_full_insight_mentions_the_key_facts():
    text = build_rule_based_insight(facts())
    assert "PKR 14,496,550" in text and "365 days" in text
    assert "Power Bank is your best-selling product, with 1,369 units sold." in text
    assert "grew by 8.5%" in text
    assert "Saturday is your strongest day, about 35.2% above" in text
    assert "PKR 1,211,519" in text and "12.3% above the last 30 days" in text
    assert len(text.split()) <= 150


def test_falling_revenue_and_a_lower_forecast_get_suggestions():
    text = build_rule_based_insight(facts(growth_rate=-6.0, forecast_change=-9.5))
    assert "fell by 6.0%" in text
    assert "9.5% below the last 30 days" in text
    assert "promotion" in text


def test_steady_numbers_are_called_steady():
    text = build_rule_based_insight(facts(growth_rate=0.4, forecast_change=2.0))
    assert "steady" in text
    assert "about the same as the last 30 days" in text


def test_minimal_facts_give_only_the_two_basic_sentences():
    text = build_rule_based_insight(
        facts(
            growth_rate=None,
            best_weekday=None,
            best_weekday_lift=None,
            forecast_total=None,
            forecast_change=None,
            forecast_accuracy=None,
        )
    )
    assert text.count(".") == 2
    assert "forecast" not in text.lower() and "strongest" not in text and "Revenue" not in text


def test_a_baseline_forecast_is_called_a_rough_guide():
    assert "rough guide" in build_rule_based_insight(facts(baseline_used=True))


def test_low_accuracy_gets_a_warning():
    text = build_rule_based_insight(facts(forecast_accuracy=70.0))
    assert "70.0%" in text and "not a promise" in text


def test_the_150_word_limit_drops_the_last_sentences():
    text = build_rule_based_insight(facts(top_product="word " * 200))
    assert len(text.split()) <= 150
    assert text.startswith("Your sales total")