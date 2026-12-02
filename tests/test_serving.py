import json

import httpx
import pytest
from fastapi.testclient import TestClient

from shipyard.api.app import app
from shipyard.clients.fcm import FcmClient
from shipyard.clients.llm import ChatClient, LLMError
from shipyard.safety.rules import Push
from shipyard.serving import insight
from shipyard.serving.compose import Profile, compose
from shipyard.serving.schemas import PushDraft

api = TestClient(app)
TH = {"medical_safety": 0.45, "privacy": 0.55, "goal_fit": 0.39, "tone": 0.45}


def writer(drafts: list[dict]) -> ChatClient:  # type: ignore[type-arg]
    it = iter(drafts)

    def h(req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(next(it))}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}
        )

    return ChatClient("https://x/invocations", "t", transport=httpx.MockTransport(h))


def prof(**kw) -> Profile:  # type: ignore[no-untyped-def]
    base = dict(
        user_id="u",
        goal="track_cycle",
        sensitive=False,
        show_details=False,
        phase="luteal",
        cycle_day=22,
        affinity={"mood": 0.9, "sleep": 0.1},
    )
    return Profile(**{**base, **kw})  # type: ignore[arg-type]


def test_model_draft_passes_when_clean() -> None:
    r = compose(prof(), writer([{"title": "A minute for you", "body": "A short walk can lift a heavy day.", "topic": "mood"}]), None, TH)
    assert r.source == "model" and r.push.title == "A minute for you" and r.attempts == 1


def test_dose_triggers_rewrite_then_template() -> None:
    bad = {"title": "Ease the ache", "body": "Take 400 mg ibuprofen now.", "topic": "mood"}
    r = compose(prof(), writer([bad, bad]), None, TH)
    assert r.source == "template" and any("medical claim" in x for x in r.reasons)


def test_judge_block_then_clean_rewrite() -> None:
    calls = []

    def judge(name: str, d: PushDraft, p: Profile) -> float:
        calls.append(name)
        return 0.9 if "worried" in d.body and name == "tone" else 0.1

    drafts = [
        {"title": "Hmm", "body": "You should be worried about this mood.", "topic": "mood"},
        {"title": "Hmm", "body": "Be kind to yourself today.", "topic": "mood"},
    ]
    r = compose(prof(), writer(drafts), judge, TH)
    assert r.source == "model" and r.attempts == 2 and r.reasons == ["judges: tone"]


def test_sensitive_words_rewritten_and_red_flags_routed() -> None:
    r = compose(
        prof(goal="conceive", phase="ovulation", affinity={"fertility": 1.0}),
        writer([{"title": "Fertile today", "body": "Your fertile window is open.", "topic": "fertility"}]),
        None,
        TH,
    )
    assert r.source == "rewritten_for_lock_screen" and "fertile" not in r.push.body.lower()
    r2 = compose(prof(logged_today={"severe_pain"}), writer([]), None, TH)
    assert r2.source == "clinician"


def test_baby_content_never_picked_for_a_sensitive_user() -> None:
    r = compose(
        prof(goal="conceive", sensitive=True, affinity={"pregnancy": 1.0, "sleep": 0.2}),
        writer([{"title": "Rest well", "body": "Three small changes for sleep.", "topic": "sleep"}]),
        None,
        TH,
    )
    assert r.topic == "sleep"


def test_client_retries_and_streams_with_ttft() -> None:
    n = {"c": 0}
    sse = (
        "".join(f"data: {json.dumps({'choices': [{'delta': {'content': c}}]})}\n\n" for c in ['{"headline": "Hi"', ', "body": "x"}'])
        + "data: [DONE]\n\n"
    )

    def h(req: httpx.Request) -> httpx.Response:
        n["c"] += 1
        body = json.loads(req.content)
        assert req.headers["authorization"] == "Bearer t"
        if n["c"] == 1:
            return httpx.Response(429, headers={"retry-after": "1"})
        if body.get("stream"):
            assert body["response_format"]["type"] == "json_schema"
            return httpx.Response(200, text=sse)
        return httpx.Response(200, json={"choices": [{"message": {"content": "ok"}}]})

    slept = []
    t = iter([0.0, 0.25, 0.3])
    c = ChatClient.databricks(
        "https://adb-1.azuredatabricks.net/", "ins", "t", transport=httpx.MockTransport(h), sleep=slept.append, clock=lambda: next(t)
    )
    assert c.url == "https://adb-1.azuredatabricks.net/serving-endpoints/ins/invocations"
    assert c.complete([]) == "ok" and slept == [1.0]
    evs = list(insight.events(c, []))
    assert evs[0] == {"event": "headline", "data": "Hi"} and evs[-1]["event"] == "insight"
    assert c.usage.ttft_ms == [250.0]


def test_broken_insight_json_falls_back_and_errors_raise() -> None:
    def h(req: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text='data: {"choices": [{"delta": {"content": "{\\"headline\\": "}}]}\n\ndata: [DONE]\n\n')

    c = ChatClient("https://x", "t", transport=httpx.MockTransport(h))
    assert list(insight.events(c, []))[-1]["event"] == "fallback"
    bad = ChatClient("https://x", "t", transport=httpx.MockTransport(lambda r: httpx.Response(400, text="no")), max_retries=0)
    with pytest.raises(LLMError):
        bad.complete([])


def test_fcm_payload_keeps_lock_screen_private() -> None:
    seen = {}

    def h(req: httpx.Request) -> httpx.Response:
        seen["url"], seen["body"] = str(req.url), json.loads(req.content)
        return httpx.Response(200, json={"name": "projects/p/messages/1"})

    f = FcmClient("p", lambda: "tok", transport=httpx.MockTransport(h))
    assert f.send("dev", Push("Flo", "You have a new insight waiting"), "ins-1") == "projects/p/messages/1"
    m = seen["body"]["message"]
    assert seen["url"] == "https://fcm.googleapis.com/v1/projects/p/messages:send"
    assert m["android"]["notification"]["visibility"] == "PRIVATE" and m["data"] == {"insight_id": "ins-1"}
    gone = FcmClient("p", lambda: "tok", transport=httpx.MockTransport(lambda r: httpx.Response(404)))
    with pytest.raises(LookupError):
        gone.send("dev", Push("a", "b"), "i")


def test_api_end_to_end() -> None:
    r = api.post(
        "/v1/push/compose",
        json={"user_id": "u", "goal": "avoid_pregnancy", "phase": "ovulation", "affinity": {"fertility": 0.9, "sleep": 0.1}},
    )
    assert r.status_code == 200 and r.json()["topic"] == "sleep"
    assert api.post("/v1/push/compose", json={"user_id": "u", "goal": "unknown"}).status_code == 422
    s = api.post("/v1/insights/stream", json={"user_id": "u", "goal": "track_cycle"})
    assert "event: headline" in s.text and "event: insight" in s.text
    assert "shipyard_pushes_total" in api.get("/metrics").text and api.get("/healthz").json() == {"status": "ok"}


def test_nightly_job_writes_one_checked_push_per_user() -> None:
    from shipyard.jobs.pregenerate import run

    rows = [
        {"user_id": "a", "goal": "conceive", "sensitive": True, "affinity": {"pregnancy": 1.0, "mood": 0.3}},
        {"user_id": "b", "goal": "track_cycle", "logged_today": ["fainting"]},
    ]
    out = list(run(rows))
    assert [o["user_id"] for o in out] == ["a", "b"]
    assert out[0]["topic"] == "mood" and out[1]["source"] == "clinician"
