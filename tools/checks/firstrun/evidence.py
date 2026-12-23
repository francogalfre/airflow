from __future__ import annotations

import os
import shutil
from collections.abc import Sequence
from pathlib import Path

from tools.checks.firstrun import constants
from tools.checks.firstrun.commands import attempt_command
from tools.checks.firstrun.schema import Finding, Folders


def summarize(findings: Sequence[Finding], notes: Sequence[str]) -> str:
    """Write the verdict first, then every problem and note, one a line."""
    lines = [verdict(findings, notes), ""]
    lines += [f"- {finding.step}: {finding.sentence}" for finding in findings]
    lines += [f"- note, {note}" for note in notes]

    return "\n".join(lines) + "\n"


def verdict(findings: Sequence[Finding], notes: Sequence[str] = ()) -> str:
    """Say in one sentence how the first run went."""
    if not findings and notes:
        return "The first run works on a clean Mac, but not every step went as it does for a person: read the notes."
    if not findings:
        return "The first run works on a clean Mac."

    first = findings[0]
    return f"The first run failed at the step {first.step}: {first.sentence}."


def keep(folders: Folders, summary: str) -> None:
    """Leave the summary, the crash reports and the logs of the app with the pictures."""
    (folders.evidence / "summary.md").write_text(summary, encoding="utf-8")
    for report in folders.crash_reports.glob("*.ips"):
        shutil.copy(report, folders.evidence)

    log = attempt_command(["log", "show", "--last", "30m", "--style", "compact", "--predicate",
                           f'process == "{constants.APP_NAME}" OR subsystem == "com.apple.TCC" OR process == "authd"'],
                          timeout_in_seconds=180.0)
    (folders.evidence / "system.log").write_text(log or "", encoding="utf-8")

    if page := os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(page).write_text(summary, encoding="utf-8")
