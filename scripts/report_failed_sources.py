"""Final step of the weekly run: list the source steps that failed and fail the run if there are any.

Source steps run with continue-on-error, so one failing source keeps its last good data in data/processed and the
build and commit steps still run. This step makes such a failure loud: it reads the step outcomes GitHub passes in
STEPS_JSON (toJSON(steps)), prints each failed source step, writes them to the job summary and exits 1. Only steps
whose id starts with "src_" are source steps; a failing build step already fails the run on its own.

Usage (GitHub Actions): env STEPS_JSON: ${{ toJSON(steps) }}; python scripts/report_failed_sources.py
"""

from __future__ import annotations

import json
import os
import sys

SOURCE_PREFIX = "src_"


def failed_sources(steps: dict) -> list[str]:
    return sorted(step_id for step_id, step in steps.items()
                  if step_id.startswith(SOURCE_PREFIX) and step.get("outcome") == "failure")


def main() -> int:
    raw = os.environ.get("STEPS_JSON")
    if not raw:
        print("STEPS_JSON is not set: cannot tell which sources failed", file=sys.stderr)
        return 1
    steps = json.loads(raw)
    sources = [step_id for step_id in steps if step_id.startswith(SOURCE_PREFIX)]
    failed = failed_sources(steps)
    lines = ([f"{len(failed)} of {len(sources)} sources failed; their last good data was kept:"]
             + [f"- {step_id[len(SOURCE_PREFIX):]}" for step_id in failed]) if failed else \
        [f"All {len(sources)} sources refreshed."]
    print("\n".join(lines))
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("## Sources\n\n" + "\n".join(lines) + "\n")
    for step_id in failed:
        print(f"::error title=Source failed::{step_id[len(SOURCE_PREFIX):]}: see that step's log; last good data kept")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
