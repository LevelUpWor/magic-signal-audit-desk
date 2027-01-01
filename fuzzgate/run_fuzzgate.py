#!/usr/bin/env python3
"""Run each FuzzGate module under a 60-second budget and record crashes."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CRASH_DIR = Path(os.environ.get("FUZZGATE_CRASH_DIR", str(ROOT / "fuzzgate-crashes")))
MODULES = (
    "fuzzgate/test_hashing_properties.py",
    "fuzzgate/test_time_properties.py",
    "fuzzgate/test_indicator_properties.py",
)
BUDGET_SECONDS = 60


def _write_crash(module: str, reason: str, output: str) -> None:
    CRASH_DIR.mkdir(parents=True, exist_ok=True)
    safe = module.replace("/", "_").replace(".py", "")
    payload = {
        "property": module,
        "minimal_reproducing_input": reason,
        "stack_trace": output,
    }
    (CRASH_DIR / f"{safe}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    CRASH_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["HYPOTHESIS_PROFILE"] = env.get("HYPOTHESIS_PROFILE", "fuzzgate")
    env["FUZZGATE_CRASH_DIR"] = str(CRASH_DIR)
    failed = False
    summary: list[dict[str, str]] = []

    for module in MODULES:
        cmd = [
            "timeout",
            "--signal=TERM",
            str(BUDGET_SECONDS),
            sys.executable,
            "-m",
            "pytest",
            module,
            "-q",
            "--tb=short",
        ]
        proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
        output = (proc.stdout or "") + (proc.stderr or "")
        sys.stdout.write(output)
        if proc.returncode == 0:
            summary.append({"module": module, "status": "pass"})
            continue
        failed = True
        if proc.returncode == 124:
            reason = f"module exceeded {BUDGET_SECONDS}s budget"
            _write_crash(module, reason, output)
            summary.append({"module": module, "status": "timeout"})
        else:
            existing = list(CRASH_DIR.glob("*.json"))
            if not existing:
                _write_crash(module, "property test failed", output)
            summary.append({"module": module, "status": "fail"})

    (CRASH_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
