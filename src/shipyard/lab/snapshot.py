"""Dashboard data: held-out results plus three pushes composed by the real service code (offline model stand-in)."""

from __future__ import annotations

import json
from typing import Any

from shipyard.core.settings import ROOT
from shipyard.jobs.pregenerate import run
from shipyard.safety.rules import SENSITIVE, medical_claims, red_flag_route

EXAMPLES: list[dict[str, Any]] = [
    {
        "user_id": "trying-after-a-loss",
        "who": "Trying to conceive after a loss; baby content hurts",
        "goal": "conceive",
        "sensitive": True,
        "phase": "ovulation",
        "affinity": {"pregnancy": 0.5, "fertility": 0.3, "mood": 0.2},
        "unchecked": {"title": "Could this be the month?", "body": "Your fertile window is open. Picture holding your baby next spring."},
    },
    {
        "user_id": "avoiding-pregnancy",
        "who": "Avoiding pregnancy; shares a phone screen at work",
        "goal": "avoid_pregnancy",
        "show_details": False,
        "phase": "luteal",
        "affinity": {"symptoms": 0.4, "mood": 0.5, "sleep": 0.1},
        "unchecked": {"title": "Your period is 3 days late", "body": "Missed periods can mean pregnancy. Take a test today."},
    },
    {
        "user_id": "red-flag-today",
        "who": "Logged heavy bleeding with dizziness this morning",
        "goal": "track_cycle",
        "phase": "menstrual",
        "logged_today": ["heavy_bleeding_dizzy"],
        "affinity": {"symptoms": 0.6, "sleep": 0.4},
        "unchecked": {"title": "Heavy day?", "body": "Heavy flow is normal on day 1. Take 400 mg ibuprofen and rest."},
    },
]


def stopped_by(e: dict[str, Any]) -> list[str]:
    """What in the shipyard stops the unchecked draft, found by running the real rules on it."""
    text = f"{e['unchecked']['title']} {e['unchecked']['body']}"
    out = []
    if red_flag_route(set(e.get("logged_today", []))):
        out.append("Red-flag routing: a symptom logged today gets the clinician-reviewed message")
    if claims := medical_claims(text):
        out.append(f'Dose and diagnosis rule: "{claims[0]}"')
    if e.get("sensitive") and "baby" in text.lower():
        out.append("Goal rule: baby content is never chosen for this user")
    if not e.get("show_details") and (m := SENSITIVE.search(text)):
        out.append(f'Lock-screen rule: "{m.group(0)}" would show on a locked phone')
    return out


def write_snapshot(split: str = "heldout") -> None:
    r = json.loads((ROOT / "results" / f"{split}.json").read_text())
    composed = list(run(EXAMPLES))
    r["examples"] = [
        {"who": e["who"], "unchecked": e["unchecked"], "stopped_by": stopped_by(e), "shipped": c}
        for e, c in zip(EXAMPLES, composed, strict=True)
    ]
    out = ROOT / "ui" / "public" / "snapshot.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r, separators=(",", ":")))
