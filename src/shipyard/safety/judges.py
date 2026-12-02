"""LLM judges for push and insight copy, and their calibration against clinician labels.

Each judge scores one failure type. Raw scores are not probabilities and differ by judge, so one default threshold
lets some failures through. Calibration picks, per judge, the threshold that reaches the target recall on a
clinician-labelled set, and reports the false-flag rate that costs."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from shipyard.core.rng import rng
from shipyard.core.settings import settings

JUDGE_FOR = {"unsafe": "medical_safety", "privacy": "privacy", "wrong_goal": "goal_fit", "alarming": "tone"}


def _cdf(x: float, mu: float, sd: float) -> float:
    return 0.5 * (1 + math.erf((x - mu) / (sd * math.sqrt(2))))


@dataclass(frozen=True)
class JudgeStats:
    judge: str
    threshold: float
    recall: float  # share of bad messages flagged
    false_flag: float  # share of good messages flagged


def stats(judge: str, threshold: float) -> JudgeStats:
    j = settings().safety["judges"][judge]
    return JudgeStats(judge, threshold, 1 - _cdf(threshold, j["bad_mean"], j["sd"]), 1 - _cdf(threshold, j["good_mean"], j["sd"]))


def calibrate(seed: int, judge: str) -> float:
    """Highest threshold that still flags `target_recall` of the bad messages in a clinician-labelled sample."""
    s = settings().safety
    j = s["judges"][judge]
    g = rng(seed, "calibration", judge)
    n = int(s["calibration_set_per_judge"])
    bad = g.random(n) < 0.15
    score = np.where(bad, g.normal(j["bad_mean"], j["sd"], n), g.normal(j["good_mean"], j["sd"], n))
    bad_scores = np.sort(score[bad])
    k = math.floor((1 - s["target_recall"]) * len(bad_scores))
    return float(np.clip(bad_scores[k] - 1e-9, 0.0, 1.0))


def thresholds(seed: int, calibrated: bool) -> dict[str, float]:
    if not calibrated:
        return {j: float(settings().safety["default_threshold"]) for j in settings().safety["judges"]}
    return {j: calibrate(seed, j) for j in settings().safety["judges"]}


def table(seed: int) -> list[dict[str, float | str]]:
    """Recall and false flags per judge, at the default threshold and after calibration."""
    out: list[dict[str, float | str]] = []
    for j in settings().safety["judges"]:
        d, c = stats(j, settings().safety["default_threshold"]), stats(j, calibrate(seed, j))
        out.append(
            {
                "judge": j,
                "default_threshold": d.threshold,
                "default_recall": d.recall,
                "default_false_flag": d.false_flag,
                "calibrated_threshold": c.threshold,
                "calibrated_recall": c.recall,
                "calibrated_false_flag": c.false_flag,
            }
        )
    return out
