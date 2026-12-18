"""Rule-based business insight (SRS FR-7). It only formats numbers it is given."""

MAX_WORDS = 150  # SRS FR-7: at most 150 words


def pkr(value: float) -> str:
    return "PKR " + f"{round(value):,}"


def pct(value: float) -> str:
    return f"{abs(value):.1f}%"


def build_rule_based_insight(f: dict) -> str:
    """Turn the facts of one business into a few plain sentences.

    The most important sentences come first, so if the 150-word limit is reached,
    only the least important ones are dropped.
    """
    sentences = [
        f"Your sales total {pkr(f['total_revenue'])} over {f['days_of_data']} days.",
        f"{f['top_product']} is your best-selling product, with {f['top_units']:,} units sold.",
    ]

    growth = f.get("growth_rate")
    if growth is not None:
        if growth > 1:
            sentences.append(
                f"Revenue grew by {pct(growth)} in the latest full month compared with the month before."
            )
        elif growth < -1:
            sentences.append(
                f"Revenue fell by {pct(growth)} in the latest full month compared with the month before. "
                "Check your prices, stock and promotions."
            )
        else:
            sentences.append("Revenue was steady in the latest full month, within 1% of the month before.")

    if f.get("best_weekday"):
        sentences.append(
            f"{f['best_weekday']} is your strongest day, about {pct(f['best_weekday_lift'])} above "
            "your average day. Keep enough stock and staff ready for it."
        )

    forecast_total = f.get("forecast_total")
    change = f.get("forecast_change")
    if forecast_total is not None:
        if change is None:
            sentences.append(f"The forecast for the next 30 days is {pkr(forecast_total)}.")
        elif change > 5:
            sentences.append(
                f"The forecast for the next 30 days is {pkr(forecast_total)}, about {pct(change)} above "
                "the last 30 days. Consider stocking up on your top products."
            )
        elif change < -5:
            sentences.append(
                f"The forecast for the next 30 days is {pkr(forecast_total)}, about {pct(change)} below "
                "the last 30 days. Consider a promotion to keep sales up."
            )
        else:
            sentences.append(
                f"The forecast for the next 30 days is {pkr(forecast_total)}, "
                "about the same as the last 30 days."
            )

        if f.get("baseline_used"):
            sentences.append(
                "No forecasting model beat the simple baseline on your data, "
                "so treat the forecast as a rough guide."
            )
        elif f.get("forecast_accuracy") is not None and f["forecast_accuracy"] < 75:
            sentences.append(
                f"The forecast accuracy is {f['forecast_accuracy']:.1f}%, "
                "so treat it as a guide, not a promise."
            )

    kept, words = [], 0
    for sentence in sentences:
        count = len(sentence.split())
        if words + count > MAX_WORDS:
            break
        kept.append(sentence)
        words += count
    return " ".join(kept)