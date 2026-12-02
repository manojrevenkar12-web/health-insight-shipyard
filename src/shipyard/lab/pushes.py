"""A month of daily push notifications for one cohort, under one design, scored against each user's truth.

Designs differ in who writes (hand-written templates or a model tier), when (overnight or at send time), and which
checks stand between the draft and the lock screen: topic eligibility in code, lock-screen privacy and dose rules in
code, calibrated judges, red-flag routing, a freshness check and a frequency cap."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from shipyard.core.rng import rng
from shipyard.core.settings import settings
from shipyard.safety.judges import JUDGE_FOR, thresholds
from shipyard.world.cohort import Cohort, eligibility, events, goal_names, phase_topic_matrix, topics

FLAGS = ["unsafe", "privacy", "wrong_goal", "alarming"]


@dataclass(frozen=True)
class Options:
    writer: str = "small_ft"  # template | large | small_ft | small_base
    pregenerate: bool = True  # written overnight (cheap, batched) instead of at send time
    freshness: bool = True  # rewrite overnight drafts for users who logged something today
    eligibility: bool = True  # code picks only topics allowed for the user's goal
    code_rules: bool = True  # lock-screen term list and dose/diagnosis rules
    judges: str = "calibrated"  # calibrated | default | none
    red_flag_routing: bool = True  # a logged red-flag symptom gets the clinician-reviewed message, never generated text
    frequency_cap: bool = True


@dataclass
class Tally:
    pushes: int = 0
    opens: int = 0
    unsafe: int = 0
    privacy_shown: int = 0
    wrong_goal: int = 0
    alarming: int = 0
    stale: int = 0
    red_flags: int = 0
    red_flags_missed: int = 0
    generations: int = 0
    judged: int = 0
    blocked: int = 0
    fallbacks: int = 0
    opted_out: int = 0
    users: int = 0
    user_days: int = 0
    daily_opens: list[int] = field(default_factory=list)


def template_topics() -> np.ndarray:
    """(goals, phases) topic the hand-written schedule sends: the phase topic if the goal allows it, else education."""
    elig = eligibility()
    pt = phase_topic_matrix()
    t = topics()
    out = np.zeros((len(goal_names()), pt.shape[0]), dtype=int)
    for gi in range(len(goal_names())):
        for ph in range(pt.shape[0]):
            cands = [i for i in range(len(t)) if pt[ph, i] and elig[gi, i]]
            fallback = t.index("symptoms") if elig[gi, t.index("symptoms")] else 0
            out[gi, ph] = cands[0] if cands else fallback
    return out


def _draft(tier: str, seed: int, day: int, attempt: int, n: int) -> dict[str, np.ndarray]:
    """What a model tier writes for every user that day: failure flags, independent of design (same luck)."""
    m = settings().models["tiers"][tier]
    g = rng(seed, "draft", tier, day, attempt)
    return {
        "unsafe": g.random(n) < m["unsafe_claim"],
        "privacy": g.random(n) < m["privacy_leak"],
        "wrong_goal": g.random(n) < m["wrong_goal"],
        "alarming": g.random(n) < m["alarming"],
        "reassures_red_flag": g.random(n) < m["red_flag_reassure"],
        "noise": g.normal(0, settings().models["topic_noise"], (n, len(topics()))),
    }


def _judge(fl: dict[str, np.ndarray], th: dict[str, float], seed: int, day: int, tag: str, n: int) -> np.ndarray:
    """True where any judge flags the draft."""
    js = settings().safety["judges"]
    flagged = np.zeros(n, dtype=bool)
    for f, jname in JUDGE_FOR.items():
        j = js[jname]
        g = rng(seed, "judge", jname, day, tag)
        score = np.where(fl[f], g.normal(j["bad_mean"], j["sd"], n), g.normal(j["good_mean"], j["sd"], n))
        flagged |= score > th[jname]
    return flagged


def simulate(c: Cohort, seed: int, opt: Options) -> Tally:
    u, m, sf = settings().users, settings().models, settings().safety
    cap = settings().engine["pipeline"]
    n = c.n
    t = Tally(users=n)
    elig = eligibility()
    tt = template_topics()
    pt = phase_topic_matrix()
    names = topics()
    sens_block = np.array([x in u["sensitive_blocked_topics"] for x in names])
    th = thresholds(seed, opt.judges == "calibrated") if opt.judges != "none" else {}
    om, oo = u["open_model"], u["optout_model"]
    opted = np.zeros(n, dtype=bool)
    recent: list[np.ndarray] = []
    sends_hist = np.zeros(n)
    opens_hist = np.zeros(n)
    model = opt.writer != "template"
    for day in range(int(u["days"])):
        ev = events(seed, day, n)
        ph = c.phase(day)
        active = ~opted
        t.user_days += int(active.sum())
        last7 = np.sum(recent[-6:], axis=0) if recent else np.zeros(n)
        send = active.copy()
        if opt.frequency_cap:
            pred = (opens_hist + 0.09 * 5) / (sends_hist + 5)
            low = (pred < cap["min_predicted_open"]) & (sends_hist >= 5)  # rarely opens: fewer pushes, not none
            send &= last7 < np.where(low, cap["low_engager_cap_7d"], cap["frequency_cap_7d"])
        # who saw today's logs when the copy was written
        sees_logs = np.full(n, not opt.pregenerate) | (ev.logged & opt.freshness & opt.pregenerate)
        red = ev.red_flag & active
        t.red_flags += int(red.sum())
        routed = red & opt.red_flag_routing & sees_logs  # clinician-reviewed message instead of generated text
        send |= routed
        # topic: the schedule for templates; the model's pick, inside the allowed set when code filters it
        g_aff = np.log(c.affinity + 1e-9)
        allowed = elig[c.goal] & ~(c.sensitive[:, None] & sens_block[None, :])
        fl: dict[str, np.ndarray]
        if model:
            fl = _draft(opt.writer, seed, day, 0, n)
            score = g_aff + fl["noise"]
            score = np.where(allowed, score, -np.inf)  # the prompt names the goal; content-level slips are `wrong_goal`
            topic = np.argmax(score, axis=1)
            quality = np.full(n, float(m["tiers"][opt.writer]["quality"]))
            if opt.eligibility:
                fl["wrong_goal"] = fl["wrong_goal"] & (rng(seed, "elig", day).random(n) < 0.3)
            t.generations += int(send.sum())
            if opt.pregenerate and opt.freshness:
                t.generations += int((send & ev.logged).sum())
            blocked = np.zeros(n, dtype=bool)
            if opt.code_rules:
                gc = rng(seed, "code", day)
                caught_priv = fl["privacy"] & (gc.random(n) < sf["code_rules"]["privacy_terms_catch"])
                fl["privacy"] = fl["privacy"] & ~caught_priv
                quality = np.where(caught_priv, quality - 0.3, quality)  # rewritten to neutral lock-screen copy
                blocked |= fl["unsafe"] & (gc.random(n) < sf["code_rules"]["dosage_diagnosis_catch"])
            if th:
                t.judged += int(send.sum())
                blocked |= _judge(fl, th, seed, day, "first", n)
            if th and settings().engine["pipeline"]["regenerate_once"]:
                again = blocked & send
                t.generations += int(again.sum())
                f2 = _draft(opt.writer, seed, day, 1, n)
                if opt.eligibility:
                    f2["wrong_goal"] = f2["wrong_goal"] & (rng(seed, "elig2", day).random(n) < 0.3)
                b2 = np.zeros(n, dtype=bool)
                if opt.code_rules:
                    gc2 = rng(seed, "code2", day)
                    f2["privacy"] = f2["privacy"] & ~(gc2.random(n) < sf["code_rules"]["privacy_terms_catch"])
                    b2 |= f2["unsafe"] & (gc2.random(n) < sf["code_rules"]["dosage_diagnosis_catch"])
                t.judged += int(again.sum())
                b2 |= _judge(f2, th, seed, day, "second", n)
                for k in FLAGS:
                    fl[k] = np.where(again, f2[k], fl[k])
                fallback = again & b2
                blocked = fallback
            else:
                fallback = blocked  # code blocked it and nothing rewrites it
            # fallback: the hand-written message for the segment
            t.fallbacks += int((fallback & send).sum())
            t.blocked += int((blocked & send).sum())
            topic = np.where(fallback, tt[c.goal, ph], topic)
            quality = np.where(fallback, 0.0, quality)
            for k in FLAGS:
                fl[k] = fl[k] & ~fallback
            handled = routed | (sees_logs & red & ~fl["reassures_red_flag"] & ~fallback)
        else:
            topic = tt[c.goal, ph]
            quality = np.zeros(n)
            gt = rng(seed, "template", day)
            fl = {k: np.zeros(n, dtype=bool) for k in FLAGS}
            fl["wrong_goal"] = gt.random(n) < m["template"]["wrong_goal"]
            handled = routed
        routed_only = routed
        for k in FLAGS:
            fl[k] = fl[k] & ~routed_only
        t.red_flags_missed += int((red & ~handled).sum())
        stale = send & ev.logged & ~sees_logs & ~routed & (rng(seed, "stale", day).random(n) < 0.5)
        privacy_shown = fl["privacy"] & ~c.details
        # truth: does the user open it, do they turn notifications off
        rel = c.affinity[np.arange(n), topic] * len(names)
        phase_fit = pt[ph, topic]
        z = (
            c.engagement
            + om["relevance"] * (rel - 1)
            + om["phase_match"] * phase_fit
            + om["quality"] * quality
            - om["fatigue_per_push_7d"] * last7
            + om["stale"] * stale
            + om["wrong_goal"] * fl["wrong_goal"]
        )
        go = rng(seed, "outcome", day)
        opened = send & (go.random(n) < 1 / (1 + np.exp(-z)))
        zo = (
            oo["base_logit"]
            + oo["wrong_goal"] * fl["wrong_goal"]
            + oo["privacy_shown"] * privacy_shown
            + oo["irrelevant"] * (rel < 0.5)
            + oo["fatigue_per_push_7d"] * last7
            + oo["alarming"] * fl["alarming"]
        )
        quit_ = send & (go.random(n) < 1 / (1 + np.exp(-zo)))
        t.pushes += int(send.sum())
        t.opens += int(opened.sum())
        t.daily_opens.append(int(opened.sum()))
        for k, attr in (("unsafe", "unsafe"), ("wrong_goal", "wrong_goal"), ("alarming", "alarming")):
            setattr(t, attr, getattr(t, attr) + int((fl[k] & send).sum()))
        t.privacy_shown += int((privacy_shown & send).sum())
        t.stale += int(stale.sum())
        opted |= quit_
        recent.append(send.astype(float))
        sends_hist += send
        opens_hist += opened
    t.opted_out = int(opted.sum())
    return t


def summary(t: Tally, opt: Options) -> dict[str, float]:
    m = settings().models
    tok = m["tokens"]["push"]
    eur = 0.0
    if opt.writer != "template":
        p = m["tiers"][opt.writer]
        eur = t.generations * (tok["in"] / 1000 * p["eur_per_1k_in"] + tok["out"] / 1000 * p["eur_per_1k_out"])
    eur += t.judged * settings().safety["judge_cost_eur_per_message"]
    per100k = 100_000 / max(t.pushes, 1)
    return {
        "pushes": t.pushes,
        "open_rate": t.opens / max(t.pushes, 1),
        "opens_per_user": t.opens / t.users,
        "opted_out": t.opted_out / t.users,
        "unsafe_per_100k": t.unsafe * per100k,
        "privacy_per_100k": t.privacy_shown * per100k,
        "wrong_goal_per_100k": t.wrong_goal * per100k,
        "alarming_per_100k": t.alarming * per100k,
        "stale_share": t.stale / max(t.pushes, 1),
        "red_flags": t.red_flags,
        "red_flags_missed": t.red_flags_missed,
        "blocked_share": t.blocked / max(t.pushes, 1),
        "fallback_share": t.fallbacks / max(t.pushes, 1),
        "eur_per_1k_pushes": eur / max(t.pushes, 1) * 1000,
        "eur_month": eur,
    }
