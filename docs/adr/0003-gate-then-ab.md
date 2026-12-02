# 3. Prompt and model changes go through a judge gate, then an A/B test with a clinician audit

Status: accepted

## Context
Reading a few samples ships changes that cut opens and misses unsafe ones. A judge gate alone cannot see opens. An A/B
test alone exposes users to unsafe changes and ships the ones whose open rate looks fine.

## Decision
Every change passes the calibrated judges on a golden set first; survivors run a two-week A/B on 10% of traffic with
guardrails, and clinicians review 200 messages from the test arm before it ships.

## Consequences
No unsafe change ships in the held-out quarters and users see far fewer unsafe messages during tests than with A/B alone.
The cost is time (two weeks per change) and a few good changes the gate blocks.
