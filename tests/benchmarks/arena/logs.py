import json
from pathlib import Path
from typing import Any

from benchmark.arena.catalog import TASKS_BY_ID


def series(task: str, scores: list[int], **changes: Any) -> dict[str, Any]:
    """The log the arena saves for a whole task, with one played level for each score."""
    rounds = [{"level": level, "score": score, "voided": False} for level, score in enumerate(scores, 1)]
    return {"version": "0.5", "edition": TASKS_BY_ID[task].edition, "id": task, "lang": "en", "role": "agent",
            "mode": "ladder", "seed": "live-01", "initialLevel": 1, "complete": True,
            "average": int(sum(scores) / len(scores) + 0.5), "rounds": rounds, **changes}


def cups(points: list[int], **changes: Any) -> dict[str, Any]:
    """The log of the first task, which adds up the points of its rounds."""
    return {"game": "A1-cups", "version": "A1-cups v1.1", "player": {"type": "agent", "name": "Agent"},
            "mode": "ladder", "seedBase": "A1-official-v1", "score": sum(points),
            "rounds": [{"points": won, "outcome": "correct" if won else "wrong"} for won in points], **changes}


def save(folder: Path, name: str, log: object) -> Path:
    """Write a log as the browser does and return its path."""
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}.json"
    path.write_text(json.dumps(log), encoding="utf-8")
    return path
