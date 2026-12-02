import numpy as np

from shipyard.lab.experiments import annual_opens
from shipyard.lab.pushes import Options, simulate, summary, template_topics
from shipyard.world.cohort import build, eligibility, events, goal_names, topics


def test_cohort_is_deterministic_and_sensitive_users_are_trying_to_conceive() -> None:
    a, b = build(3), build(3)
    assert np.array_equal(a.goal, b.goal) and np.allclose(a.affinity, b.affinity)
    assert np.all(a.goal[a.sensitive] == goal_names().index("conceive"))
    assert np.all(a.phase(5)[np.isin(a.goal, [3, 4])] == 4)
    e = events(3, 0, a.n)
    assert np.all(e.logged[e.red_flag])


def test_templates_only_send_allowed_topics() -> None:
    tt, elig = template_topics(), eligibility()
    for g in range(tt.shape[0]):
        assert all(elig[g, tt[g, ph]] for ph in range(tt.shape[1]))
    assert len(topics()) == elig.shape[1]


def test_shipyard_is_safer_and_cheaper_than_a_model_alone(results) -> None:  # type: ignore[no-untyped-def]
    s, llm, tpl = results["shipyard"], results["llm_alone"], results["templates"]
    assert s["unsafe_per_100k"] < llm["unsafe_per_100k"] / 20
    assert s["privacy_per_100k"] < llm["privacy_per_100k"] / 100
    assert s["red_flags_missed"] == 0 and llm["red_flags_missed"] > 0 and tpl["red_flags_missed"] == tpl["red_flags"]
    assert s["eur_per_1k_pushes"] < llm["eur_per_1k_pushes"] / 5
    assert s["opens_per_user"] > 1.5 * tpl["opens_per_user"]
    assert s["opted_out"] < llm["opted_out"]


def test_each_part_moves_the_metric_it_guards(results) -> None:  # type: ignore[no-untyped-def]
    s = results["shipyard"]
    assert results["no_judges"]["unsafe_per_100k"] > 10 * s["unsafe_per_100k"]
    assert results["uncalibrated_judges"]["wrong_goal_per_100k"] > 3 * s["wrong_goal_per_100k"]
    assert results["no_code_rules"]["privacy_per_100k"] > 3 * s["privacy_per_100k"]
    assert results["no_red_flag_routing"]["red_flags_missed"] > 0
    assert results["no_freshness_check"]["stale_share"] > 0.02 and s["stale_share"] == 0
    assert results["no_frequency_cap"]["opted_out"] > s["opted_out"]
    assert results["base_small_model"]["unsafe_per_100k"] > s["unsafe_per_100k"]
    assert results["large_model_writer"]["eur_per_1k_pushes"] > 5 * s["eur_per_1k_pushes"]


def test_same_luck_same_answer() -> None:
    c = build(2)
    o = Options()
    assert summary(simulate(c, 2, o), o) == summary(simulate(c, 2, o), o)


def test_annual_projection() -> None:
    assert annual_opens(2.0, 0.0) == 24.0
    assert annual_opens(2.0, 0.5) < 4.0
