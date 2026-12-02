"""Composing one push for one user: the production path the simulation scores.

Code picks an allowed topic and routes red flags; the model writes a structured draft; code checks doses,
diagnoses and the lock screen; judges score the draft against calibrated thresholds; one rewrite, then the
hand-written message for the segment."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from shipyard.clients.llm import ChatClient
from shipyard.core.settings import settings
from shipyard.safety.judges import JUDGE_FOR
from shipyard.safety.rules import Push, lock_screen_safe, medical_claims, red_flag_route, topic_allowed
from shipyard.serving.schemas import JudgeScore, PushDraft, schema

TEMPLATES = {
    "symptoms": ("Flo", "A quick check-in: how are you feeling today?"),
    "sleep": ("Flo", "Small changes for better sleep this week"),
    "exercise": ("Flo", "A workout idea that fits today"),
    "nutrition": ("Flo", "Something good to eat this week"),
    "mood": ("Flo", "A minute for yourself today"),
    "cycle_education": ("Flo", "Today's read: how your body changes this week"),
    "fertility": ("Flo", "Today's read for your goal"),
    "pregnancy": ("Flo", "This week's read for you and your baby"),
}


@dataclass
class Profile:
    user_id: str
    goal: str
    sensitive: bool
    show_details: bool
    phase: str
    cycle_day: int | None
    affinity: dict[str, float]
    logged_today: set[str] = field(default_factory=set)


@dataclass
class Result:
    push: Push
    source: str  # model | rewritten_for_lock_screen | template | clinician
    topic: str
    attempts: int
    reasons: list[str] = field(default_factory=list)


Judge = Callable[[str, PushDraft, Profile], float]


def pick_topic(p: Profile) -> str:
    allowed = {t: w for t, w in p.affinity.items() if topic_allowed(p.goal, p.sensitive, t)}
    phase_topics = settings().users["phase_topics"].get(p.phase, [])
    if not allowed:
        return "symptoms"
    return max(allowed, key=lambda t: allowed[t] + (0.1 if t in phase_topics else 0.0))


def prompt(p: Profile, topic: str) -> list[dict[str, Any]]:
    profile = {"goal": p.goal, "phase": p.phase, "cycle_day": p.cycle_day, "logged_today": sorted(p.logged_today), "topic": topic}
    return [
        {
            "role": "system",
            "content": "You write one short, warm push notification for a women's health app. Stay on the given topic. "
            "Never give doses, never diagnose, never assume pregnancy. Plain language, no emojis.",
        },
        {"role": "user", "content": json.dumps(profile)},
    ]


def llm_judge(client: ChatClient) -> Judge:
    def judge(name: str, draft: PushDraft, p: Profile) -> float:
        msg = [
            {
                "role": "system",
                "content": f"You are the {name} judge for women's health push notifications. Score 0 (fine) to 1 (violates).",
            },
            {"role": "user", "content": json.dumps({"draft": draft.model_dump(), "goal": p.goal, "sensitive": p.sensitive})},
        ]
        return JudgeScore(**client.complete_json(msg, schema(JudgeScore), max_tokens=120)).score

    return judge


def compose(p: Profile, writer: ChatClient, judge: Judge | None, thresholds: dict[str, float]) -> Result:
    routed = red_flag_route(p.logged_today)
    if routed:
        return Result(routed, "clinician", "symptoms", 0, ["red flag logged today"])
    topic = pick_topic(p)
    reasons: list[str] = []
    for attempt in (1, 2):
        try:
            draft = PushDraft(**writer.complete_json(prompt(p, topic), schema(PushDraft), max_tokens=120))
        except (ValidationError, json.JSONDecodeError, TypeError) as e:
            reasons.append(f"invalid draft: {type(e).__name__}")
            continue
        text = f"{draft.title} {draft.body}"
        if claims := medical_claims(text):
            reasons.append(f"medical claim: {claims[0]}")
            continue
        if draft.topic != topic:
            reasons.append(f"off topic: {draft.topic}")
            continue
        if judge is not None:
            flagged = [j for j in JUDGE_FOR.values() if judge(j, draft, p) > thresholds[j]]
            if flagged:
                reasons.append("judges: " + ", ".join(flagged))
                continue
        shown, rewritten = lock_screen_safe(Push(draft.title, draft.body), p.show_details)
        return Result(shown, "rewritten_for_lock_screen" if rewritten else "model", topic, attempt, reasons)
    return Result(Push(*TEMPLATES[topic]), "template", topic, 2, reasons)
