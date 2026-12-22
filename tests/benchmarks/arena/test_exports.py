from pathlib import Path
from typing import Any

import pytest

from benchmark.arena.exports import read_run
from benchmark.arena.schema import Run
from tests.benchmarks.arena.logs import cups, save, series


def test_a_whole_task_gives_the_average_of_its_levels(tmp_path: Path) -> None:
    path = save(tmp_path, "stop", series("stop", [900, 700, 300, 0, 0]))

    assert read_run(path) == Run("stop", 380, True)


def test_an_average_that_ends_in_half_rounds_up_as_the_page_does(tmp_path: Path) -> None:
    path = save(tmp_path, "robot", series("robot", [5, 0, 0, 0, 0, 0, 0, 0, 0, 0]))

    assert read_run(path) == Run("robot", 1, True)


def test_the_first_task_adds_up_its_rounds(tmp_path: Path) -> None:
    path = save(tmp_path, "cups", cups([40, 45, 0, 0, 90, 0, 0, 0, 0, 0]))

    assert read_run(path) == Run("cups", 175, True)


def test_a_run_that_was_stopped_is_incomplete(tmp_path: Path) -> None:
    path = save(tmp_path, "stop", series("stop", [900, 700], complete=False))

    assert read_run(path) == Run("stop", 800, False)


def test_an_invalid_level_does_not_count_and_leaves_the_run_incomplete(tmp_path: Path) -> None:
    log = series("stop", [900, 0], complete=False, average=900)
    log["rounds"][1]["voided"] = True

    assert read_run(save(tmp_path, "stop", log)) == Run("stop", 900, False)


def test_a_run_with_no_valid_level_is_incomplete(tmp_path: Path) -> None:
    log = series("stop", [0], complete=False, average=None)
    log["rounds"][0]["voided"] = True

    assert read_run(save(tmp_path, "stop", log)) == Run("stop", 0, False)


def test_a_void_round_of_the_first_task_leaves_the_run_incomplete(tmp_path: Path) -> None:
    log = cups([40] * 10)
    log["rounds"][3] = {"points": 0, "outcome": "void"}
    log["score"] = 360

    assert read_run(save(tmp_path, "cups", log)) == Run("cups", 360, False)


@pytest.mark.parametrize("log", [
    series("stop", [100] * 5, lang="zh"),
    series("stop", [100] * 5, role="human"),
    series("stop", [100] * 5, mode="survival"),
    series("stop", [100] * 5, seed="mine"),
    series("stop", [100] * 5, initialLevel=2),
    series("stop", [100] * 5, version="0.6"),
    series("duet", [100] * 5, edition="classic"),
    series("robot", [100] * 10, edition="shift-1-assist"),
    cups([10] * 10, mode="drill"),
    cups([10] * 10, seedBase="C:mine"),
    cups([10] * 10, player={"type": "human", "name": "Human"}),
])
def test_other_settings_than_the_official_ones_are_refused(tmp_path: Path, log: dict[str, Any]) -> None:
    with pytest.raises(ValueError, match="instead of"):
        read_run(save(tmp_path, "log", log))


@pytest.mark.parametrize("log", [
    series("stop", [100] * 5, average=900),
    series("stop", [100] * 6),
    series("stop", [1001] * 5),
    series("stop", [100] * 5, id="chess"),
    series("stop", [100] * 5, rounds=None),
    cups([10] * 10, score=900),
    {"id": "stop"},
    [],
    "stop",
])
def test_a_log_that_does_not_add_up_is_refused_with_its_name(tmp_path: Path, log: object) -> None:
    with pytest.raises(ValueError, match=r"log\.json"):
        read_run(save(tmp_path, "log", log))


def test_a_file_that_is_not_json_is_refused_with_its_name(tmp_path: Path) -> None:
    path = tmp_path / "log.json"
    path.write_text("<html>", encoding="utf-8")

    with pytest.raises(ValueError, match=r"log\.json"):
        read_run(path)
