"""In-app insights: a user opens a screen and waits for an AI insight with a chart. How long until something useful
shows, how often the chart's JSON breaks the screen, and what it costs, for four ways to serve it."""

from __future__ import annotations

from typing import Any

import numpy as np

from shipyard.core.rng import rng
from shipyard.core.settings import settings

MODES = {
    "blocking_large": {"tier": "large", "stream": False, "cache": False, "constrained": False},
    "streaming_large": {"tier": "large", "stream": True, "cache": False, "constrained": True},
    "streaming_small_ft": {"tier": "small_ft", "stream": True, "cache": False, "constrained": True},
    "pregenerated_cache": {"tier": "large", "stream": True, "cache": True, "constrained": True},
}


def simulate(seed: int) -> dict[str, dict[str, Any]]:
    s, m = settings().serving, settings().models
    n = int(s["requests"])
    tok = m["tokens"]["insight"]
    g = rng(seed, "insight-load")
    out_tokens = np.clip(g.normal(tok["out"], 90, n), 120, 900)
    hit_u = g.random(n)
    jitter = g.normal(0, 1, n)
    out: dict[str, dict[str, Any]] = {}
    for name, md in MODES.items():
        p = m["tiers"][md["tier"]]
        med, sig = p["ttft_ms"]
        ttft = med * np.exp(sig * jitter)
        if md["stream"]:
            first = ttft + s["render_first_widget_tokens"] * p["ms_per_token"]
        else:
            first = ttft + out_tokens * p["ms_per_token"]
        gen_per_request = 1.0
        if md["cache"]:
            hit = hit_u < s["cache_hit_share"]
            first = np.where(hit, s["cache_lookup_ms"], first)
            gen_per_request = 1.0 / s["cache_hit_share"]  # insights written for screens the user never opens
        invalid = s["constrained_decoding_invalid"] if md["constrained"] else p["schema_invalid"]
        cost = gen_per_request * (tok["in"] / 1000 * p["eur_per_1k_in"] + tok["out"] / 1000 * p["eur_per_1k_out"])
        out[name] = {
            "p50_first_content_ms": float(np.percentile(first, 50)),
            "p95_first_content_ms": float(np.percentile(first, 95)),
            "within_slo": float(np.mean(first <= s["slo_first_content_ms"])),
            "broken_chart_per_10k": invalid * 10_000,
            "eur_per_1k": cost * 1000,
            "quality": p["quality"],
        }
    return out
