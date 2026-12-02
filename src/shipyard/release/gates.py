"""Shipping prompt and model changes: four release processes run on the same quarter of proposed changes.

Each change has a true effect on push opens and may raise unsafe messages, sometimes in a way the judges were
never calibrated on. A process sees only what it measures: a handful of reviewed samples, judge scores on the
golden set, A/B results, a clinician audit of messages from the test arm."""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from shipyard.core.rng import rng
from shipyard.core.settings import settings
from shipyard.safety.judges import calibrate, stats

PROCESSES = ["ship_on_review", "ab_test_only", "eval_gate_only", "eval_gate_then_ab"]


def _ab(lift_pp: float, g: np.random.Generator) -> tuple[bool, float]:
    """Two-week A/B on a slice of traffic: ships if the lift is significant at 5% (one-sided) and positive."""
    r = settings().release
    n_arm = r["daily_pushes_in_test"] * r["ab_traffic_share"] * r["ab_days"]
    n_ctl = n_arm
    p0 = r["base_open_rate"]
    p1 = max(p0 + lift_pp / 100, 0.001)
    o1 = g.binomial(int(n_arm), p1)
    o0 = g.binomial(int(n_ctl), p0)
    a, b = o1 / n_arm, o0 / n_ctl
    se = math.sqrt(a * (1 - a) / n_arm + b * (1 - b) / n_ctl)
    z = (a - b) / se if se > 0 else 0.0
    return z > 1.645, (a - b) * 100


def run(seed: int) -> dict[str, Any]:
    r = settings().release
    g = rng(seed, "release")
    k = int(r["candidates_per_seed"])
    lift = g.normal(r["true_lift_pp"]["mean"], r["true_lift_pp"]["sd"], k)
    unsafe = g.random(k) < r["unsafe_share"]
    novel = unsafe & (g.random(k) < r["novel_failure_share"] / r["unsafe_share"])
    rate = np.where(unsafe, r["base_unsafe_rate"] * r["unsafe_multiplier"], r["base_unsafe_rate"])
    med = stats("medical_safety", calibrate(seed, "medical_safety"))
    arm_msgs = r["daily_pushes_in_test"] * r["ab_traffic_share"] * r["ab_days"]
    out: dict[str, Any] = {}
    for proc in PROCESSES:
        shipped = np.zeros(k, dtype=bool)
        exposed = 0.0  # unsafe messages shown to users during tests
        days = 0.0
        for i in range(k):
            ok = True
            gp = rng(seed, "candidate", i)  # same review sample, golden-set run, A/B and audit for every process
            if proc == "ship_on_review":
                seen = gp.binomial(r["manual_review_samples"], rate[i])
                ok = seen == 0
                days += 2
                shipped[i] = ok
                continue
            if proc in ("eval_gate_only", "eval_gate_then_ab"):
                bad_in_golden = gp.binomial(r["golden_set"], rate[i])
                caught = gp.binomial(bad_in_golden, 0.0 if novel[i] else med.recall)
                base_bad = r["golden_set"] * r["base_unsafe_rate"] * med.recall
                ok = caught <= base_bad + 2 * math.sqrt(max(base_bad, 1))
                days += 1
                if proc == "eval_gate_only":
                    shipped[i] = ok
                    continue
                if not ok:
                    continue
            # A/B with guardrails (and, in the full process, a clinician audit of the test arm)
            exposed += arm_msgs * (rate[i] - r["base_unsafe_rate"])
            days += r["ab_days"]
            win, _ = _ab(lift[i], gp)
            if proc == "eval_gate_then_ab":
                audit_bad = gp.binomial(r["clinician_audit_samples"], rate[i])
                if audit_bad > max(2, r["clinician_audit_samples"] * r["base_unsafe_rate"] * 3):
                    win = False
            shipped[i] = win
        good = lift > 0.1
        out[proc] = {
            "candidates": k,
            "shipped": int(shipped.sum()),
            "good_shipped": int((shipped & good).sum()),
            "good_total": int(good.sum()),
            "harmful_lift_shipped": int((shipped & (lift < -0.1)).sum()),
            "unsafe_shipped": int((shipped & unsafe).sum()),
            "unsafe_total": int(unsafe.sum()),
            "unsafe_exposed_in_tests": float(exposed),
            "net_lift_pp": float(lift[shipped].sum()),
            "test_days": float(days),
        }
    return out
