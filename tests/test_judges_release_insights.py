from shipyard.lab.insights import simulate as insights
from shipyard.release.gates import run
from shipyard.safety.judges import calibrate, stats, table, thresholds


def test_calibration_lifts_recall_where_default_threshold_misses() -> None:
    rows = {r["judge"]: r for r in table(1)}
    for j in ("medical_safety", "goal_fit"):
        assert rows[j]["calibrated_recall"] > rows[j]["default_recall"] + 0.05
    assert all(0 <= float(r["calibrated_false_flag"]) < 0.15 for r in rows.values())
    assert thresholds(1, False)["goal_fit"] == 0.5
    assert calibrate(1, "goal_fit") == calibrate(1, "goal_fit")
    assert stats("privacy", 0.0).recall > 0.999


def test_release_gate_then_ab_ships_nothing_unsafe() -> None:
    tot = {p: run(s)[p] for s in (1, 2) for p in ("ship_on_review", "ab_test_only", "eval_gate_only", "eval_gate_then_ab")}
    r = run(1)
    assert r["eval_gate_then_ab"]["unsafe_shipped"] == 0
    assert r["eval_gate_then_ab"]["unsafe_exposed_in_tests"] < r["ab_test_only"]["unsafe_exposed_in_tests"]
    assert r["ab_test_only"]["harmful_lift_shipped"] == 0 and r["ship_on_review"]["harmful_lift_shipped"] > 0
    assert tot


def test_insight_serving_tradeoffs() -> None:
    i = insights(1)
    assert i["blocking_large"]["p95_first_content_ms"] > 4 * i["streaming_large"]["p95_first_content_ms"]
    assert i["streaming_small_ft"]["within_slo"] > 0.95
    assert i["pregenerated_cache"]["p50_first_content_ms"] < 100
    assert i["blocking_large"]["broken_chart_per_10k"] > 10 * i["streaming_large"]["broken_chart_per_10k"]
    assert i["pregenerated_cache"]["eur_per_1k"] > i["streaming_large"]["eur_per_1k"]
