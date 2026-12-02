"""Nightly job: write and check tomorrow's pushes for a batch of users. On Databricks it runs as a wheel task
(infra/terraform/databricks.tf) over the users table; locally it reads and writes JSON lines."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable, Iterator
from typing import Any

from shipyard.api.app import judge_thresholds, writer
from shipyard.serving.compose import Profile, compose, llm_judge


def run(rows: Iterable[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    w = writer()
    judge = llm_judge(w)
    th = judge_thresholds()
    for r in rows:
        p = Profile(
            r["user_id"],
            r["goal"],
            bool(r.get("sensitive")),
            bool(r.get("show_details")),
            r.get("phase", "none"),
            r.get("cycle_day"),
            r.get("affinity") or {"symptoms": 1.0},
            set(r.get("logged_today", [])),
        )
        res = compose(p, w, judge, th)
        yield {"user_id": p.user_id, "title": res.push.title, "body": res.push.body, "source": res.source, "topic": res.topic}


def main(argv: list[str] | None = None) -> None:
    a = argparse.ArgumentParser(prog="pregenerate")
    a.add_argument("--input", default="-")
    a.parse_args(argv)
    for out in run(json.loads(line) for line in sys.stdin if line.strip()):
        print(json.dumps(out))


if __name__ == "__main__":
    main()
