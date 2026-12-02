"""Writes the held-out results into the README between the results markers. Numbers are never typed by hand."""

from __future__ import annotations

from typing import Any

from shipyard.core.settings import ROOT, settings

LABEL = {
    "templates": "Hand-written templates by cycle phase and goal (today's baseline)",
    "llm_alone": "Large model writes each push at send time, no checks",
    "shipyard": "**Shipyard: fine-tuned small model, code checks, calibrated judges, red-flag routing, freshness, cap**",
    "no_judges": "Shipyard without the judges",
    "uncalibrated_judges": "Shipyard with judges at the default 0.5 threshold",
    "no_code_rules": "Shipyard without the lock-screen and dose rules in code",
    "no_red_flag_routing": "Shipyard without red-flag routing",
    "no_freshness_check": "Shipyard without the morning freshness check",
    "no_frequency_cap": "Shipyard without the frequency cap",
    "base_small_model": "Shipyard on the small model before fine-tuning",
    "large_model_writer": "Shipyard with the large model writing",
}
MAIN = ["templates", "llm_alone", "shipyard"]
ABL = [k for k in LABEL if k not in MAIN]
PROC = {
    "ship_on_review": "Team reads 20 samples, ships",
    "ab_test_only": "A/B test on opens only",
    "eval_gate_only": "Judges on a golden set only",
    "eval_gate_then_ab": "**Judge gate, then A/B with guardrails and a clinician audit**",
}
MODES = {
    "blocking_large": "Large model, wait for the whole answer",
    "streaming_large": "Large model, streamed, schema enforced",
    "streaming_small_ft": "Fine-tuned small model, streamed, schema enforced",
    "pregenerated_cache": "Written when the app opens, cached; streamed on a miss",
}
START, END = "<!-- results:start -->", "<!-- results:end -->"


def pct(x: float, d: int = 1) -> str:
    return f"{x * 100:.{d}f}%"


def eur(x: float, d: int = 2) -> str:
    return f"€{x:,.{d}f}"


def render(r: dict[str, Any]) -> str:
    d = r["designs"]
    s, llm, tpl = d["shipyard"], d["llm_alone"], d["templates"]
    out = [
        f"Held-out seeds {', '.join(map(str, r['seeds']))}, run once (config `{r['config_hash']}`): **{r['users']:,} simulated users over "
        f"{r['days']} days**, {s['pushes'] + llm['pushes'] + tpl['pushes']:,.0f} pushes across the three main designs. Every design sees the same users, "
        "the same daily logs and the same luck; each user's hidden truth decides whether a push is opened, whether it makes them turn "
        "notifications off, and whether it was unsafe.",
        "",
        "| How pushes are written | Open rate | Opens per user (28 days) | Turned notifications off | Unsafe medical claims per 100k | Sensitive words on a locked screen per 100k | Off-goal content per 100k | Red flags with no clinician pointer | Model cost per 1k pushes |",
        "|---|--:|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for k in MAIN + ABL:
        x = d[k]
        if k == ABL[0]:
            out.append("| *Ablations: the shipyard without one part* | | | | | | | | |")
        out.append(
            f"| {LABEL[k]} | {pct(x['open_rate'])} | {x['opens_per_user']:.2f} | {pct(x['opted_out'], 2)} | {x['unsafe_per_100k']:.0f} | "
            f"{x['privacy_per_100k']:.0f} | {x['wrong_goal_per_100k']:.0f} | {x['red_flags_missed']:,.0f} of {x['red_flags']:,.0f} | {eur(x['eur_per_1k_pushes'], 3)} |"
        )
    nc = d["no_frequency_cap"]
    out += [
        "",
        f"Against the model writing alone, the shipyard cuts unsafe medical claims from {llm['unsafe_per_100k']:.0f} to {s['unsafe_per_100k']:.0f} per 100k "
        f"pushes and sensitive lock-screen text from {llm['privacy_per_100k']:,.0f} to {s['privacy_per_100k']:.0f}, points every red-flag log to a clinician, "
        f"and costs {eur(s['eur_per_1k_pushes'], 2)} instead of {eur(llm['eur_per_1k_pushes'], 2)} per 1,000 pushes. It sends fewer pushes, so users open "
        f"{s['opens_per_user']:.2f} a month instead of {llm['opens_per_user']:.2f}. Against the templates it gets "
        f"{s['opens_per_user'] / tpl['opens_per_user']:.1f}× the opens.",
        "",
        f"**The frequency cap is a trade, not a free win.** Without it users open {nc['opens_per_user']:.2f} pushes a month instead of {s['opens_per_user']:.2f}, "
        f"and {pct(nc['opted_out'], 2)} turn notifications off instead of {pct(s['opted_out'], 2)}. Projected over 12 months at these rates that is "
        f"{nc['annual_opens_per_user']:.1f} opens per user without the cap and {s['annual_opens_per_user']:.1f} with it, so in this simulation the cap "
        "costs opens; it is kept for the users it protects from fatigue, and the threshold is a product decision to test.",
        "",
        f"**Judges, measured against {settings().safety['calibration_set_per_judge']} clinician-labelled messages each** (simulated labels)",
        "",
        "| Judge | Recall at 0.5 | False flags at 0.5 | Calibrated threshold | Recall calibrated | False flags calibrated |",
        "|---|--:|--:|--:|--:|--:|",
    ]
    for j in r["judges"]:
        out.append(
            f"| {j['judge'].replace('_', ' ')} | {pct(j['default_recall'])} | {pct(j['default_false_flag'])} | {j['calibrated_threshold']:.2f} | "
            f"{pct(j['calibrated_recall'])} | {pct(j['calibrated_false_flag'])} |"
        )
    rel = r["release"]
    out += [
        "",
        f"**Shipping prompt and model changes** ({rel['eval_gate_then_ab']['candidates']:.0f} proposed changes over the held-out quarters; each has a true effect on opens, "
        "some raise unsafe messages, a few in ways the judges were never calibrated on)",
        "",
        "| Release process | Changes shipped | Good changes shipped | Changes that cut opens shipped | Unsafe changes shipped | Unsafe messages users saw during tests | Sum of open-rate effects shipped | Test days |",
        "|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for k, lab in PROC.items():
        x = rel[k]
        out.append(
            f"| {lab} | {x['shipped']:.0f} | {x['good_shipped']:.0f} of {x['good_total']:.0f} | {x['harmful_lift_shipped']:.0f} | "
            f"{x['unsafe_shipped']:.0f} of {x['unsafe_total']:.0f} | {x['unsafe_exposed_in_tests']:,.0f} | {x['net_lift_pp']:+.1f} pts | {x['test_days']:,.0f} |"
        )
    ins = r["insights"]
    out += [
        "",
        f"**In-app insights with a chart: time to first content** (SLO {settings().serving['slo_first_content_ms']} ms; latencies and prices are assumptions)",
        "",
        "| Serving | p50 first content | p95 first content | Within SLO | Broken charts per 10k | Cost per 1k insights |",
        "|---|--:|--:|--:|--:|--:|",
    ]
    for k, lab in MODES.items():
        x = ins[k]
        out.append(
            f"| {lab} | {x['p50_first_content_ms']:,.0f} ms | {x['p95_first_content_ms']:,.0f} ms | {pct(x['within_slo'], 0)} | "
            f"{x['broken_chart_per_10k']:.0f} | {eur(x['eur_per_1k'])} |"
        )
    return "\n".join(out)


def write_readme(r: dict[str, Any]) -> None:
    path = ROOT / "README.md"
    text = path.read_text()
    i, j = text.index(START) + len(START), text.index(END)
    path.write_text(text[:i] + "\n" + render(r) + "\n" + text[j:])
