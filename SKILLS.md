# SKILLS.md

Repeatable tasks in this repository.

## Add a judge
1. Add its score distribution to `config/safety.yaml` (from a real labelled set when you have one) and map the failure
   type to it in `JUDGE_FOR` in `src/shipyard/safety/judges.py`.
2. Calibrate: `thresholds(seed, calibrated=True)` picks the threshold for `target_recall`; check the false-flag rate in
   `table()` before shipping, because every false flag costs a rewrite.
3. Add a test in `tests/test_judges_release_insights.py`.

## Try a new prompt or model for pushes
1. Run it through the judge gate on the golden set (`src/shipyard/release/gates.py` shows the rule).
2. If it passes, A/B it on 10% of traffic with opt-out and judge-flag guardrails, and send 200 arm messages to clinicians.
3. Ship only if opens rise and the audit is clean.

## Point the service at a real endpoint
Set `DATABRICKS_HOST`, `DATABRICKS_TOKEN` and `SHIPYARD_PUSH_ENDPOINT`. The client posts to
`/serving-endpoints/{name}/invocations` with a JSON schema; nothing else changes.

## Refresh the README and dashboard after a held-out run
`shipyard report && shipyard snapshot`, then `cd ui && npm run build` and retake `docs/dashboard.png`.
