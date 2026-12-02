# 2. Judge thresholds are calibrated on clinician labels

Status: accepted

## Context
Judge scores are not probabilities and differ by judge. At the default 0.5 the goal-fit judge misses about a quarter of
off-goal drafts and the medical judge about one unsafe claim in nine.

## Decision
Each judge's threshold is the highest that still flags the target recall (97%) on a clinician-labelled set of 600
messages. The false-flag rate at that threshold is reported next to it.

## Consequences
Off-goal content drops about sixfold against the default threshold. The tone judge, pushed to high recall, flags more
good drafts; those cost a rewrite. With about 90 bad examples per set, calibrated recall varies by a few points between
sets; bigger label sets narrow that.
