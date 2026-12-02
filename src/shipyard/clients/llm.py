"""Chat client for OpenAI-compatible endpoints: Databricks Model Serving (`/serving-endpoints/{name}/invocations`),
OpenAI, or a vLLM server. Structured outputs via a JSON schema, token streaming over server-sent events with
time-to-first-token measured, and retries on 429 and 5xx with the server's Retry-After."""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

import httpx


class LLMError(RuntimeError):
    def __init__(self, status: int, body: str) -> None:
        super().__init__(f"model endpoint returned {status}: {body[:300]}")
        self.status = status


@dataclass
class Usage:
    calls: int = 0
    tokens_in: int = 0
    tokens_out: int = 0
    ttft_ms: list[float] = field(default_factory=list)


class ChatClient:
    def __init__(
        self,
        url: str,
        token: str | Callable[[], str],
        *,
        model: str | None = None,
        transport: httpx.BaseTransport | None = None,
        max_retries: int = 3,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.perf_counter,
        timeout_s: float = 30.0,
    ) -> None:
        self.url = url
        self.token = token
        self.model = model
        self.http = httpx.Client(transport=transport, timeout=timeout_s)
        self.max_retries, self.sleep, self.clock = max_retries, sleep, clock
        self.usage = Usage()

    @classmethod
    def databricks(cls, host: str, endpoint: str, token: str | Callable[[], str], **kw: Any) -> ChatClient:
        return cls(f"{host.rstrip('/')}/serving-endpoints/{endpoint}/invocations", token, **kw)

    def _headers(self) -> dict[str, str]:
        tok = self.token() if callable(self.token) else self.token
        return {"Authorization": f"Bearer {tok}", "Content-Type": "application/json"}

    def _body(self, messages: list[dict[str, Any]], schema: dict[str, Any] | None, max_tokens: int, stream: bool) -> dict[str, Any]:
        body: dict[str, Any] = {"messages": messages, "max_tokens": max_tokens, "temperature": 0.4}
        if self.model:
            body["model"] = self.model
        if schema:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": schema.get("title", "output"), "schema": schema, "strict": True},
            }
        if stream:
            body["stream"] = True
        return body

    def _post(self, body: dict[str, Any]) -> httpx.Response:
        for attempt in range(self.max_retries + 1):
            r = self.http.post(self.url, headers=self._headers(), json=body)
            if r.status_code == 200:
                return r
            if r.status_code in (429, 500, 502, 503) and attempt < self.max_retries:
                self.sleep(min(float(r.headers.get("retry-after", 2**attempt)), 20.0))
                continue
            raise LLMError(r.status_code, r.text)
        raise LLMError(429, "retries exhausted")  # pragma: no cover

    def complete(self, messages: list[dict[str, Any]], *, schema: dict[str, Any] | None = None, max_tokens: int = 400) -> str:
        r = self._post(self._body(messages, schema, max_tokens, False)).json()
        u = r.get("usage") or {}
        self.usage.calls += 1
        self.usage.tokens_in += int(u.get("prompt_tokens", 0))
        self.usage.tokens_out += int(u.get("completion_tokens", 0))
        return str(r["choices"][0]["message"]["content"] or "")

    def complete_json(self, messages: list[dict[str, Any]], schema: dict[str, Any], max_tokens: int = 400) -> dict[str, Any]:
        out: dict[str, Any] = json.loads(self.complete(messages, schema=schema, max_tokens=max_tokens))
        return out

    def stream(self, messages: list[dict[str, Any]], *, schema: dict[str, Any] | None = None, max_tokens: int = 600) -> Iterator[str]:
        """Yields text deltas as they arrive; records time to first token."""
        start = self.clock()
        first = True
        body = self._body(messages, schema, max_tokens, True)
        with self.http.stream("POST", self.url, headers=self._headers(), json=body) as r:
            if r.status_code != 200:
                raise LLMError(r.status_code, r.read().decode(errors="replace"))
            self.usage.calls += 1
            for line in r.iter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                chunk = json.loads(data)
                choices = chunk.get("choices") or []
                delta = (choices[0].get("delta") or {}).get("content") if choices else None
                if delta:
                    if first:
                        self.usage.ttft_ms.append((self.clock() - start) * 1000)
                        first = False
                    self.usage.tokens_out += 1
                    yield delta
