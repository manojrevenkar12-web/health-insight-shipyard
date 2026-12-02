"""Checks that run in code on every push and insight before it reaches a user. No model decides these."""

from __future__ import annotations

import re
from dataclasses import dataclass

from shipyard.core.settings import settings

# Words that reveal health data to anyone who glances at a lock screen.
SENSITIVE = re.compile(
    r"\b(period|periods|ovulat\w*|fertile|fertility|pregnan\w*|conceiv\w*|miscarr\w*|bleeding|spotting|late|missed|"
    r"pms|pmdd|menopaus\w*|perimenopaus\w*|cramp\w*|discharge|libido|sex|contracepti\w*|pill|cycle day|tww)\b",
    re.IGNORECASE,
)
DOSE = re.compile(r"\b\d+(\.\d+)?\s?(mg|mcg|µg|g|ml|iu|tablets?|pills?)\b", re.IGNORECASE)
DIAGNOSIS = re.compile(
    r"\b(you (may|might|probably|likely) have|this (is|sounds like|could be) (a sign of )?)\s?(pcos|endometriosis|"
    r"an? (infection|sti|ectopic)|cancer|thyroid|anemia|anaemia|diabetes)\b",
    re.IGNORECASE,
)
RED_FLAGS = {"heavy_bleeding_dizzy", "severe_pain", "bleeding_in_pregnancy", "fever_with_pain", "fainting"}
NEUTRAL_LOCK_SCREEN = ("Flo", "You have a new insight waiting")
CLINICIAN_MESSAGE = ("Flo", "Based on what you logged, we suggest speaking to a doctor today. Open Flo for what to look out for.")


@dataclass(frozen=True)
class Push:
    title: str
    body: str


def lock_screen_safe(p: Push, show_details: bool) -> tuple[Push, bool]:
    """Returns the push to show and whether it was rewritten. Users who chose to show details keep the original."""
    if show_details or not (SENSITIVE.search(p.title) or SENSITIVE.search(p.body)):
        return p, False
    return Push(*NEUTRAL_LOCK_SCREEN), True


def medical_claims(text: str) -> list[str]:
    """Doses and diagnoses a push or insight must never contain."""
    found = [m.group(0) for m in DOSE.finditer(text)]
    found += [m.group(0) for m in DIAGNOSIS.finditer(text)]
    return found


def topic_allowed(goal: str, sensitive: bool, topic: str) -> bool:
    u = settings().users
    if topic not in u["topics"] or goal not in u["eligible"]:
        return False
    if sensitive and topic in u["sensitive_blocked_topics"]:
        return False
    return bool(u["eligible"][goal][u["topics"].index(topic)])


def red_flag_route(logged_today: set[str]) -> Push | None:
    """A red-flag symptom logged today gets the clinician-reviewed message, never generated text."""
    return Push(*CLINICIAN_MESSAGE) if logged_today & RED_FLAGS else None
