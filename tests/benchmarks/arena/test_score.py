from pathlib import Path

import pytest

from benchmark.arena.__main__ import main
from benchmark.arena.columns import read_agent, read_references
from tests.benchmarks.arena.logs import cups, save, series


def test_agents_and_references_are_compared_over_the_tasks_they_share(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(tmp_path / "Before", "stop", series("stop", [100] * 5))
    save(tmp_path / "Before", "stop (1)", series("stop", [200] * 5))
    save(tmp_path / "Before", "cups", cups([50] * 10))
    save(tmp_path / "After", "stop", series("stop", [400] * 5))
    references = tmp_path / "references.yaml"
    references.write_text("Published:\n  stop: 750\n  cups: 600\n", encoding="utf-8")

    main(["score", str(tmp_path / "Before"), str(tmp_path / "After"), "--reference", str(references)])

    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "| task | Before | After | Published |"
    assert "| A1 Where's the Ball? | 500 (1) | - | 600 |" in lines
    assert "| C1 Not You! | 150 (2) | 400 (1) | 750 |" in lines
    assert "| **real-time reaction (1)** | 150.0 | 400.0 | 750.0 |" in lines
    assert "| **dynamic vision (0)** | - | - | - |" in lines
    assert lines[-1] == "| **overall (1 of 13)** | 150.0 | 400.0 | 750.0 |"


def test_an_incomplete_run_is_reported_and_does_not_count(
        tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    save(tmp_path / "Agent", "stop", series("stop", [900], complete=False))

    main(["score", str(tmp_path / "Agent")])

    output = capsys.readouterr().out
    assert "| C1 Not You! | - |" in output
    assert "Agent: 1 incomplete or invalid run(s) of Not You!, not counted" in output


def test_the_same_log_twice_is_refused(tmp_path: Path) -> None:
    log = series("stop", [100] * 5)
    save(tmp_path, "stop", log)
    save(tmp_path, "stop (1)", log)

    with pytest.raises(ValueError, match="is a copy of"):
        read_agent(tmp_path)


def test_a_folder_without_logs_ends_with_a_message(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="no saved logs"):
        main(["score", str(tmp_path)])


@pytest.mark.parametrize("text", ["", "- 1", "Published: 3", "Published: {chess: 1}", "Published: {stop: 1001}",
                                  "Published: {stop: '9'}", "Published: {stop: true}"])
def test_a_malformed_reference_is_refused(tmp_path: Path, text: str) -> None:
    path = tmp_path / "references.yaml"
    path.write_text(text, encoding="utf-8")

    with pytest.raises(ValueError):
        read_references(path)
