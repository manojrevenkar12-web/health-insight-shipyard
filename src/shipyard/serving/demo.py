"""An offline stand-in for the model endpoint, so the service runs without credentials. It answers on the same
OpenAI-compatible wire format through an httpx transport, so every byte still goes through `ChatClient`."""

from __future__ import annotations

import json

import httpx

COPY = {
    "symptoms": ("Feeling it today?", "Logging how you feel helps Flo spot your patterns. It takes ten seconds."),
    "sleep": ("Rest well tonight", "Three small changes that can help you sleep better this week."),
    "exercise": ("Energy is up", "Many people feel stronger this week. A good time for a harder workout."),
    "nutrition": ("Eat for this week", "Iron-rich foods like lentils and spinach are a good pick right now."),
    "mood": ("A minute for you", "If this week feels heavier, a short walk or a call with a friend can help."),
    "cycle_education": ("How this week works", "A 2-minute read on what changes in your body this week."),
    "fertility": ("Your window is open", "Today is in your fertile window. Here is what that means for your goal."),
    "pregnancy": ("Week by week", "Your baby is growing fast this week. See what is new."),
}
INSIGHT = {
    "headline": "Your energy tends to rise after day 6",
    "body": "Over your last three cycles you logged more energy from day 6 to day 12. Plan harder workouts then.",
    "chart": {"kind": "line", "unit": "energy", "points": [{"x": f"d{i}", "y": v} for i, v in enumerate([2, 2, 3, 3, 4, 4, 5, 5, 4], 4)]},
    "cta": "log_symptom",
}


def _reply(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    fmt = (body.get("response_format") or {}).get("json_schema", {}).get("name", "")
    if fmt == "JudgeScore":
        content = json.dumps({"score": 0.1, "reason": "no issue found"})
    elif fmt == "PushDraft":
        topic = json.loads(body["messages"][-1]["content"]).get("topic", "symptoms")
        title, text = COPY.get(topic, COPY["symptoms"])
        content = json.dumps({"title": title, "body": text, "topic": topic})
    else:
        content = json.dumps(INSIGHT)
    if body.get("stream"):
        step = 12
        chunks = [content[i : i + step] for i in range(0, len(content), step)]
        sse = "".join(f"data: {json.dumps({'choices': [{'delta': {'content': c}}]})}\n\n" for c in chunks) + "data: [DONE]\n\n"
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})
    return httpx.Response(
        200, json={"choices": [{"message": {"content": content}}], "usage": {"prompt_tokens": 900, "completion_tokens": 60}}
    )


def transport() -> httpx.MockTransport:
    return httpx.MockTransport(_reply)
