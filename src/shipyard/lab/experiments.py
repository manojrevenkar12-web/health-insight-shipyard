"""Dev and held-out runs of the three experiments, written to results/."""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from shipyard.core.settings import ROOT, config_hash, settings
from shipyard.lab import insights
from shipyard.lab.designs import DESIGNS
from shipyard.lab.pushes import simulate, summary
from shipyard.release import gates
from shipyard.safety.judges import table
from shipyard.world.cohort import build

SUMS = {"pushes", "red_flags", "red_flags_missed", "eur_month"}


def _merge(rows: list[dict[str, float]]) -> dict[str, float]:
    out: dict[str, float] = {}
    w = np.array([r["pushes"] for r in rows], dtype=float)
    for k in rows[0]:
        vals = np.array([r[k] for r in rows], dtype=float)
        if k in SUMS:
            out[k] = float(vals.sum())
        elif k in ("opens_per_user", "opted_out"):
            out[k] = float(vals.mean())
        else:
            out[k] = float(np.average(vals, weights=w))
        out[k + "_min"], out[k + "_max"] = float(vals.min()), float(vals.max())
    return out


def annual_opens(opens_per_user_month: float, optout_month: float) -> float:
    """Twelve months of opens per user if the first month's open and opt-out rates hold."""
    return float(sum(opens_per_user_month * (1 - optout_month) ** k for k in range(12)))


def run_split(split: str) -> dict[str, Any]:
    seeds = list(settings().engine["seeds"][split])
    per: dict[str, list[dict[str, float]]] = {d: [] for d in DESIGNS}
    ins: list[dict[str, dict[str, Any]]] = []
    rel: list[dict[str, Any]] = []
    for s in seeds:
        c = build(s)
        for d, o in DESIGNS.items():
            per[d].append(summary(simulate(c, s, o), o))
        ins.append(insights.simulate(s))
        rel.append(gates.run(s))
    designs = {d: _merge(rows) for d, rows in per.items()}
    for v in designs.values():
        v["annual_opens_per_user"] = annual_opens(v["opens_per_user"], v["opted_out"])
    out: dict[str, Any] = {
        "split": split,
        "seeds": seeds,
        "config_hash": config_hash(),
        "users": int(settings().users["users_per_seed"]) * len(seeds),
        "days": int(settings().users["days"]),
        "designs": designs,
        "insights": {m: {k: float(np.mean([x[m][k] for x in ins])) for k in ins[0][m]} for m in ins[0]},
        "release": {p: {k: float(np.sum([x[p][k] for x in rel])) for k in rel[0][p]} for p in rel[0]},
        "judges": table(seeds[0]),
    }
    path = ROOT / "results" / f"{split}.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=1) + "\n")
    return out
