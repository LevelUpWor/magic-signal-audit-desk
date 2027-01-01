"""Hypothesis profile and crash-artifact writer for FuzzGate."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings

# Per-example deadline plus a bounded example count. CI also wraps each
# module in a 60-second wall-clock timeout.
settings.register_profile(
    "fuzzgate",
    deadline=500,
    max_examples=80,
    derandomize=False,
    suppress_health_check=(HealthCheck.too_slow,),
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "fuzzgate"))

CRASH_DIR = Path(os.environ.get("FUZZGATE_CRASH_DIR", "fuzzgate-crashes"))
_FALSIFYING = re.compile(
    r"Falsifying example:.*?(?=\n(?:Failed to reproduce|---|\Z))",
    re.DOTALL,
)


def _crash_path(nodeid: str) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", nodeid).strip("_")
    return CRASH_DIR / f"{safe}.json"


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    CRASH_DIR.mkdir(parents=True, exist_ok=True)
    longrepr = str(report.longrepr) if report.longrepr is not None else ""
    match = _FALSIFYING.search(longrepr)
    payload = {
        "property": item.nodeid,
        "minimal_reproducing_input": match.group(0).strip() if match else None,
        "stack_trace": longrepr,
    }
    _crash_path(item.nodeid).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
