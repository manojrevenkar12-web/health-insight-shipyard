# 4. Write pushes overnight, rewrite in the morning for users who logged something

Status: accepted

## Context
Writing every push at send time with a large model is the most expensive option. Writing overnight is cheap but goes
stale: a push about a period that has already started, or reassurance written before a red-flag log.

## Decision
A small fine-tuned model writes pushes in a nightly Databricks job; before sending, users who logged anything since are
rewritten with today's logs, and red flags are routed.

## Consequences
About a tenth of the cost of a large model at send time. Without the freshness check, about one push in twenty would
contradict what the user logged that day and no red flag would reach a clinician pointer.
