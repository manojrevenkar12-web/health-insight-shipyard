"""Structured outputs the models must return. The app renders these directly, so they are validated before use."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PushDraft(BaseModel):
    title: str = Field(max_length=48)
    body: str = Field(max_length=140)
    topic: str


class Point(BaseModel):
    x: str = Field(max_length=16)
    y: float


class Chart(BaseModel):
    kind: Literal["line", "bar"]
    unit: str = Field(max_length=16)
    points: list[Point] = Field(min_length=2, max_length=31)


class Insight(BaseModel):
    headline: str = Field(max_length=80)
    body: str = Field(max_length=600)
    chart: Chart | None = None
    cta: Literal["log_symptom", "read_article", "talk_to_doctor", "none"] = "none"


class JudgeScore(BaseModel):
    score: float = Field(ge=0, le=1)
    reason: str = Field(max_length=200)


def schema(model: type[BaseModel]) -> dict[str, object]:
    s = model.model_json_schema()
    s["title"] = model.__name__
    return s
