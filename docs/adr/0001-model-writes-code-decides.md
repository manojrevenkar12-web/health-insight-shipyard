# 1. The model writes, code decides what may be said and shown

Status: accepted

## Context
A large model writing pushes on its own is opened more than templates, but in the simulation about one push in a hundred
carries an unsafe medical claim, three in a hundred print sensitive words on a lock screen, and nearly half of red-flag
logs get reassurance instead of a pointer to a clinician.

## Decision
Code chooses allowed topics, routes red flags to a clinician-reviewed message, rejects doses and diagnoses, and rewrites
lock-screen text for users who did not opt in to details. The model only writes inside those limits, as a structured draft.

## Consequences
The failures a rule can see disappear. Judges remain for what a rule cannot see (tone, paraphrased leaks, subtle goal
mismatch). Adding a rule is a code change with a test, not a prompt change.
