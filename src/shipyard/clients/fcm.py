"""Firebase Cloud Messaging HTTP v1: sends the push that passed the checks. The lock-screen text is whatever
`lock_screen_safe` returned; the insight id travels in the data payload so the app opens the right screen."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from shipyard.safety.rules import Push


class FcmClient:
    def __init__(self, project: str, token: Callable[[], str], *, transport: httpx.BaseTransport | None = None) -> None:
        self.url = f"https://fcm.googleapis.com/v1/projects/{project}/messages:send"
        self.token = token
        self.http = httpx.Client(transport=transport, timeout=10.0)

    def payload(self, device_token: str, push: Push, insight_id: str, collapse_key: str = "daily-insight") -> dict[str, Any]:
        return {
            "message": {
                "token": device_token,
                "notification": {"title": push.title, "body": push.body},
                "data": {"insight_id": insight_id},
                "android": {"collapse_key": collapse_key, "priority": "NORMAL", "notification": {"visibility": "PRIVATE"}},
                "apns": {
                    "headers": {"apns-collapse-id": collapse_key, "apns-priority": "5"},
                    "payload": {"aps": {"thread-id": collapse_key, "interruption-level": "passive"}},
                },
            }
        }

    def send(self, device_token: str, push: Push, insight_id: str) -> str:
        r = self.http.post(self.url, headers={"Authorization": f"Bearer {self.token()}"}, json=self.payload(device_token, push, insight_id))
        if r.status_code == 404:
            raise LookupError("device token is no longer registered")
        r.raise_for_status()
        return str(r.json()["name"])
