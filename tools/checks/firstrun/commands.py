from __future__ import annotations

import subprocess


def run_command(command: list[str], *, timeout_in_seconds: float = 60.0) -> str:
    """Run one command to its end and return what it wrote, raising when it failed."""
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout_in_seconds).stdout


def attempt_command(command: list[str], *, timeout_in_seconds: float = 60.0) -> str | None:
    """Run one command whose failure is an answer too, and return nothing when it failed."""
    try:
        return run_command(command, timeout_in_seconds=timeout_in_seconds)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        print(f"command  {command[0]} failed: {(error.stderr or '')!s:.300}", flush=True)
        return None
