from __future__ import annotations

import argparse
import os
from collections.abc import Mapping
from pathlib import Path

from tools.checks.firstrun import evidence
from tools.checks.firstrun.journey import Journey
from tools.checks.firstrun.machine import HostedMachine, install
from tools.checks.firstrun.schema import Folders
from tools.checks.firstrun.screen import HostedScreen


def is_throwaway(environment: Mapping[str, str]) -> bool:
    """Tell whether this is a hosted runner, the only Mac this check may drive."""
    return environment.get("GITHUB_ACTIONS") == "true" and environment.get("RUNNER_ENVIRONMENT") == "github-hosted"


def main() -> int:
    """Install a disk image, go through the first run and keep the evidence."""
    parser = argparse.ArgumentParser(prog="python3 -m tools.checks.firstrun",
                                     description="Go through a real first run on a throwaway Mac.")
    parser.add_argument("image", type=Path, help="the disk image to install")
    parser.add_argument("--evidence", type=Path, required=True, help="folder for the pictures and the logs")
    arguments = parser.parse_args()
    if not is_throwaway(os.environ):
        parser.error("This drives the whole Mac, so it runs only on a hosted GitHub runner")

    home = Path.home()
    folders = Folders(arguments.evidence, home / "Library" / "Logs" / "DiagnosticReports",
                      home / "Library" / "Application Support" / "Airflow")
    folders.evidence.mkdir(parents=True, exist_ok=True)
    install(arguments.image, Path(os.environ["RUNNER_TEMP"]) / "airflow-image")

    journey = Journey(HostedScreen(folders), HostedMachine(folders))
    findings = journey.run()
    summary = evidence.summarize(findings, journey.notes)
    evidence.keep(folders, summary)
    print(summary)
    for note in journey.notes:
        print(f"::warning::{note}")
    if findings:
        print(f"::error::{evidence.verdict(findings)}")

    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
