# AGENTS.md

Instructions for anyone (person or coding agent) changing this repository.

## Invariants

1. **The model writes, code decides what may be said and what may be shown.** Topic eligibility, red-flag routing, dose
   and diagnosis rules, and lock-screen privacy live in `src/shipyard/safety/rules.py`. A model never decides them.
2. **A red-flag symptom logged today always gets the clinician-reviewed message.** Never generated text.
3. **Baby and pregnancy content never reaches a user who marked it as painful**, whatever the model or the judges say.
4. **Judge thresholds come from calibration against clinician labels**, never from a default. A new judge ships with its
   calibration set.
5. **Model output is structured and validated** (`src/shipyard/serving/schemas.py`) before anything renders or sends.
6. **Every tunable lives in `config/`.** No magic numbers in code.
7. **Same luck for every design.** Randomness comes from `shipyard.core.rng.rng(*keys)` keyed by seed, purpose and day.
8. **Held-out seeds run once.** `shipyard heldout` refuses to run when `results/heldout.lock.json` exists; changing
   `config/` after the lock fails CI. Tune on dev seeds only.
9. **Reports are generated.** Never edit the README between the results markers or `ui/public/snapshot.json` by hand.
10. **No health data in logs or metrics labels.** Metrics carry sources and reasons, never user text.

## Commands

```bash
pip install -e ".[dev]"
ruff check src tests scripts && ruff format --check src tests scripts
mypy
pytest -q
shipyard dev | shipyard heldout | shipyard report | shipyard snapshot | shipyard serve
python scripts/lock.py --check
cd ui && npm ci && npm test && npm run build
terraform -chdir=infra/terraform fmt -check && terraform -chdir=infra/terraform init -backend=false && terraform -chdir=infra/terraform validate
kubeconform -strict -summary deploy/k8s/*.yaml
```

## Conventions

- Python 3.12+, typed, `mypy` clean, `ruff` formatted (line length 140).
- New design or ablation: add it to `src/shipyard/lab/designs.py`, label it in `src/shipyard/lab/report.py`, and assert in
  `tests/test_pushes.py` the metric it should move.
- Clients take an `httpx` transport; tests use `httpx.MockTransport`; no test touches the network.
- UI: feature folders under `ui/src/features`, tokens in `ui/src/theme/theme.css`, loading, error and empty states on
  every view, Framer Motion for the one entrance and for changes the user causes; respect reduced motion.
