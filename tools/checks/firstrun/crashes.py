from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from tools.checks.firstrun.constants import APP_NAME


def list_crash_reports(folder: Path) -> frozenset[str]:
    """List the crash reports of the app, which macOS names after the process, and leave out other programs."""
    return frozenset(file.name for file in folder.glob(f"{APP_NAME}-*.ips"))


def explain_crash(report: str) -> str:
    """Name the signal, the function that raised it and the function of the app that led there.

    Args:
        report: Text of an .ips file, a line of metadata followed by the report itself.
    """
    _, _, body = report.partition("\n")
    try:
        crash = json.loads(body)
    except json.JSONDecodeError:
        return "macOS wrote a crash report that could not be read"

    signal = crash.get("exception", {}).get("type", "unknown exception")
    frames = _faulting_frames(crash)
    raising = _first_symbol(frames)
    own = _first_symbol([frame for frame in frames if _is_own(frame, crash)])
    if not raising:
        return signal

    return f"{signal} in {raising}" + (f", called from {own}" if own and own != raising else "")


def _faulting_frames(crash: Mapping[str, object]) -> list[dict[str, object]]:
    threads = crash.get("threads")
    index = crash.get("faultingThread")
    if not isinstance(threads, list) or not isinstance(index, int) or index >= len(threads):
        return []

    return threads[index].get("frames", [])


def _is_own(frame: Mapping[str, object], crash: Mapping[str, object]) -> bool:
    images = crash.get("usedImages")
    index = frame.get("imageIndex")
    if not isinstance(images, list) or not isinstance(index, int) or index >= len(images):
        return False

    return images[index].get("name") == crash.get("procName")


def _first_symbol(frames: Sequence[Mapping[str, object]]) -> str:
    return next((str(frame["symbol"]) for frame in frames if "symbol" in frame), "")
