"""A cohort of app users with their own truth: goals, cycle, what they care about, how much they engage, who must
never get baby content, and who shows notification text on the lock screen. Designs never see the truth fields
directly; they see the profile the app stores, which is the same thing here except for what a user logs today."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from shipyard.core.rng import rng
from shipyard.core.settings import settings

PHASES = ["menstrual", "follicular", "ovulation", "luteal", "none"]


@dataclass
class Cohort:
    n: int
    goal: np.ndarray  # int index into GOALS
    sensitive: np.ndarray  # bool: baby and pregnancy content hurts
    details: np.ndarray  # bool: notification text shown on the lock screen
    affinity: np.ndarray  # (n, topics), rows sum to 1
    engagement: np.ndarray  # base open logit
    cycle_len: np.ndarray
    day0: np.ndarray

    def phase(self, day: int) -> np.ndarray:
        """Phase index per user on a day (4 = no cycle phase: pregnant or perimenopause)."""
        d = (self.day0 + day) % self.cycle_len
        ph = np.where(d < 5, 0, np.where(d < 12, 1, np.where(d < 17, 2, 3)))
        goals = goal_names()
        no_cycle = np.isin(self.goal, [goals.index("pregnant"), goals.index("perimenopause")])
        return np.where(no_cycle, 4, ph)


def goal_names() -> list[str]:
    return list(settings().users["goals"])


def topics() -> list[str]:
    return list(settings().users["topics"])


def eligibility() -> np.ndarray:
    """(goals, topics) 0/1 matrix: which topics may ever be sent to which goal."""
    e = settings().users["eligible"]
    return np.array([e[g] for g in goal_names()], dtype=bool)


def phase_topic_matrix() -> np.ndarray:
    """(phases, topics) bool: the topic fits the cycle phase."""
    pt = settings().users["phase_topics"]
    t = topics()
    m = np.zeros((len(PHASES), len(t)), dtype=bool)
    for i, ph in enumerate(PHASES[:4]):
        for name in pt[ph]:
            m[i, t.index(name)] = True
    return m


def build(seed: int) -> Cohort:
    u = settings().users
    g = rng(seed, "cohort")
    n = int(u["users_per_seed"])
    goals = goal_names()
    p = np.array([u["goals"][x] for x in goals])
    goal = g.choice(len(goals), size=n, p=p / p.sum())
    sensitive = (goal == goals.index("conceive")) & (g.random(n) < u["sensitive_share_conceive"])
    details = g.random(n) < u["lock_screen_details_share"]
    affinity = g.dirichlet(np.full(len(u["topics"]), 0.7), size=n)
    engagement = g.normal(u["engagement_logit"]["mean"], u["engagement_logit"]["sd"], n)
    cycle_len = np.clip(np.round(g.normal(28, 3, n)), 21, 38).astype(int)
    day0 = g.integers(0, 38, n)
    return Cohort(n, goal, sensitive, details, affinity, engagement, cycle_len, day0)


@dataclass
class Day:
    logged: np.ndarray  # logged something before today's push
    red_flag: np.ndarray  # logged a red-flag symptom before today's push


def events(seed: int, day: int, n: int) -> Day:
    u = settings().users
    g = rng(seed, "events", day)
    logged = g.random(n) < u["daily_log_share"] * u["logged_before_send"]
    red = g.random(n) < u["red_flag_daily"]
    return Day(logged | red, red)
