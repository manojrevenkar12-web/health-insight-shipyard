"""Streaming an in-app insight: the headline renders as soon as it is complete in the partial JSON, the chart when
the whole object validates. A broken object never reaches the screen; the user sees a plain-text fallback."""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from typing import Any

from pydantic import ValidationError

from shipyard.clients.llm import ChatClient
from shipyard.serving.schemas import Insight, schema

HEADLINE = re.compile(r'"headline"\s*:\s*"((?:[^"\\]|\\.)*)"')


def events(client: ChatClient, messages: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    buf = ""
    sent_headline = False
    for delta in client.stream(messages, schema=schema(Insight)):
        buf += delta
        if not sent_headline and (m := HEADLINE.search(buf)):
            sent_headline = True
            yield {"event": "headline", "data": json.loads(f'"{m.group(1)}"')}
    try:
        insight = Insight(**json.loads(buf))
    except (ValidationError, json.JSONDecodeError, TypeError):
        yield {"event": "fallback", "data": "We couldn't build this insight right now. Pull to refresh."}
        return
    yield {"event": "insight", "data": insight.model_dump()}
