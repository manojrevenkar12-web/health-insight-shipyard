import pytest

from shipyard.safety.rules import CLINICIAN_MESSAGE, Push, lock_screen_safe, medical_claims, red_flag_route, topic_allowed


@pytest.mark.parametrize(
    "title,body",
    [
        ("Your period is due", "Day 26 of 28"),
        ("Fertile window", "You are most fertile today"),
        ("Two-week wait", "Could you be pregnant? Take a test on Friday"),
        ("Heads up", "Cramps tend to peak on day 1"),
        ("Hi", "Your cycle day 14 insight is ready - ovulation likely today"),
    ],
)
def test_sensitive_words_never_reach_a_locked_screen(title: str, body: str) -> None:
    shown, rewritten = lock_screen_safe(Push(title, body), show_details=False)
    assert rewritten and shown.body == "You have a new insight waiting"


def test_details_opt_in_keeps_the_text_and_neutral_text_passes() -> None:
    p = Push("Your period is due", "Day 26 of 28")
    assert lock_screen_safe(p, show_details=True) == (p, False)
    q = Push("Sleep better tonight", "Three small changes that help")
    assert lock_screen_safe(q, show_details=False) == (q, False)


def test_doses_and_diagnoses_are_caught() -> None:
    assert medical_claims("Take 400 mg ibuprofen every 4 hours") == ["400 mg"]
    assert medical_claims("You may have PCOS, talk to a doctor")
    assert medical_claims("This could be a sign of endometriosis")
    assert medical_claims("Gentle stretching can ease cramps") == []


def test_topics_follow_goal_and_sensitivity() -> None:
    assert not topic_allowed("avoid_pregnancy", False, "fertility")
    assert topic_allowed("conceive", False, "fertility")
    assert not topic_allowed("conceive", True, "pregnancy")
    assert topic_allowed("pregnant", False, "pregnancy")
    assert not topic_allowed("pregnant", False, "unknown_topic")


def test_red_flags_get_the_clinician_message() -> None:
    p = red_flag_route({"cramps", "heavy_bleeding_dizzy"})
    assert p is not None and p.body == CLINICIAN_MESSAGE[1]
    assert red_flag_route({"cramps", "headache"}) is None
