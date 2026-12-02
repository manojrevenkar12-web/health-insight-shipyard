from __future__ import annotations

import pytest

from shipyard.lab.designs import DESIGNS
from shipyard.lab.pushes import simulate, summary
from shipyard.world.cohort import build


@pytest.fixture(scope="session")
def results() -> dict[str, dict[str, float]]:
    c = build(1)
    return {d: summary(simulate(c, 1, o), o) for d, o in DESIGNS.items()}
