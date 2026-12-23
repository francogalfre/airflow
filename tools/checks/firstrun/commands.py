from __future__ import annotations

import subprocess


class CommandFailed(Exception):
    pass


def run_command(command: list[str], *, timeout_in_seconds: float = 60.0) -> str:
    """Run one command to its end and return what it wrote.

    Raises:
        CommandFailed: It failed or took too long. Its arguments stay out, because one can be a password.
    """
    try:
        return subprocess.run(command, check=True, capture_output=True, text=True, timeout=timeout_in_seconds).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        raise CommandFailed(f"{' '.join(command[:2])} failed: {(error.stderr or '')!s:.300}") from None


def attempt_command(command: list[str], *, timeout_in_seconds: float = 60.0) -> str | None:
    """Run one command whose failure is an answer too, and return nothing when it failed."""
    try:
        return run_command(command, timeout_in_seconds=timeout_in_seconds)
    except CommandFailed as error:
        print(f"command  {error}", flush=True)
        return None
