"""HTTP service: compose a push for a user, stream an insight, health and metrics."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Iterator
from functools import cache
from typing import Literal

from fastapi import FastAPI
from fastapi.responses import PlainTextResponse, StreamingResponse
from prometheus_client import generate_latest
from pydantic import BaseModel, Field

from shipyard.clients.llm import ChatClient
from shipyard.core.settings import settings
from shipyard.obs.metrics import BLOCK_REASONS, FIRST_CONTENT, PUSHES, REGISTRY, tracer
from shipyard.safety.judges import thresholds
from shipyard.serving import demo, insight
from shipyard.serving.compose import Profile, compose, llm_judge

app = FastAPI(title="Health insight shipyard", version="0.1.0")


@cache
def writer() -> ChatClient:
    host, token = os.environ.get("DATABRICKS_HOST"), os.environ.get("DATABRICKS_TOKEN")
    if host and token:
        return ChatClient.databricks(host, os.environ.get("SHIPYARD_PUSH_ENDPOINT", "push-writer-small-ft"), token)
    return ChatClient("https://demo.invalid/v1/chat/completions", "demo", transport=demo.transport())


@cache
def judge_thresholds() -> dict[str, float]:
    return thresholds(int(settings().engine["seeds"]["dev"][0]), calibrated=True)


class ProfileIn(BaseModel):
    user_id: str = Field(min_length=1, max_length=64)
    goal: Literal["track_cycle", "conceive", "avoid_pregnancy", "pregnant", "perimenopause"]
    sensitive: bool = False
    show_details: bool = False
    phase: Literal["menstrual", "follicular", "ovulation", "luteal", "none"] = "none"
    cycle_day: int | None = Field(default=None, ge=1, le=60)
    affinity: dict[str, float] = Field(default_factory=dict)
    logged_today: list[str] = Field(default_factory=list, max_length=20)


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    return generate_latest(REGISTRY).decode()


@app.post("/v1/push/compose")
def compose_push(p: ProfileIn) -> dict[str, object]:
    prof = Profile(
        p.user_id,
        p.goal,
        p.sensitive,
        p.show_details,
        p.phase,
        p.cycle_day,
        p.affinity or {t: 1.0 for t in settings().users["topics"]},
        set(p.logged_today),
    )
    with tracer.start_as_current_span("compose_push") as span:
        res = compose(prof, writer(), llm_judge(writer()), judge_thresholds())
        span.set_attribute("shipyard.source", res.source)
    PUSHES.labels(res.source).inc()
    for r in res.reasons:
        BLOCK_REASONS.labels(r.split(":")[0]).inc()
    return {
        "title": res.push.title,
        "body": res.push.body,
        "source": res.source,
        "topic": res.topic,
        "attempts": res.attempts,
        "reasons": res.reasons,
    }


@app.post("/v1/insights/stream")
def stream_insight(p: ProfileIn) -> StreamingResponse:
    msgs = [
        {"role": "system", "content": "Write one personal insight with a small chart from the user's logs. No doses, no diagnoses."},
        {"role": "user", "content": json.dumps(p.model_dump())},
    ]

    def gen() -> Iterator[str]:
        start = time.perf_counter()
        first = True
        for ev in insight.events(writer(), msgs):
            if first:
                FIRST_CONTENT.observe(time.perf_counter() - start)
                first = False
            yield f"event: {ev['event']}\ndata: {json.dumps(ev['data'])}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
