"""The ways to run push notifications, compared on the same users and the same luck."""

from __future__ import annotations

from shipyard.lab.pushes import Options

DESIGNS: dict[str, Options] = {
    "templates": Options("template", True, False, False, False, "none", False, False),
    "llm_alone": Options("large", False, False, False, False, "none", False, False),
    "shipyard": Options(),
    "no_judges": Options(judges="none"),
    "uncalibrated_judges": Options(judges="default"),
    "no_code_rules": Options(code_rules=False),
    "no_red_flag_routing": Options(red_flag_routing=False),
    "no_freshness_check": Options(freshness=False),
    "no_frequency_cap": Options(frequency_cap=False),
    "base_small_model": Options(writer="small_base"),
    "large_model_writer": Options(writer="large"),
}
