from __future__ import annotations

import json
import subprocess
from collections.abc import Iterable
from pathlib import Path

GREETING = {"v": 1, "type": "hello", "client": "airflow-first-run", "client_version": "1"}
ANSWER_WAIT_IN_SECONDS = 120.0


def ask(support: Path) -> str:
    """Greet the installed core through its standard input and return the kind of its answer.

    Args:
        support: The folder where the app installed the engine.
    """
    command = [str(support / "runtime" / "bin" / "python3"), "-m", "runtime.server"]
    try:
        ended = subprocess.run(command, cwd=support / "core", input=json.dumps(GREETING) + "\n",
                               capture_output=True, text=True, timeout=ANSWER_WAIT_IN_SECONDS)
    except subprocess.TimeoutExpired:
        return "nothing in time"

    return name_answer(ended.stdout.splitlines(), ended.stderr)


def name_answer(records: Iterable[str], diagnostics: str) -> str:
    """Name what the core said: ready when it said so, or else its last words."""
    kinds = [json.loads(record).get("type", "a record with no type") for record in records if record.strip()]
    if "ready" in kinds:
        return "ready"

    last_words = diagnostics.strip().splitlines()[-1:] or ["nothing"]
    return kinds[0] if kinds else last_words[0]
