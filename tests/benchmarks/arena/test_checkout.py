from pathlib import Path

import pytest

from benchmark.arena.catalog import TASKS, TASKS_BY_ID
from benchmark.arena.checkout import address_of, digest_of, require_known_version


def _copy(folder: Path) -> Path:
    (folder / "games").mkdir(parents=True)
    (folder / "index.html").write_text("page", encoding="utf-8")
    (folder / "games" / "stop.js").write_text("rules", encoding="utf-8")
    return folder


def test_another_version_of_the_arena_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="not the version"):
        require_known_version(_copy(tmp_path / "arena"))


def test_a_folder_that_is_not_the_arena_is_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"no index\.html"):
        require_known_version(tmp_path)


def test_the_digest_follows_what_the_pages_run_and_nothing_else(tmp_path: Path) -> None:
    folder = _copy(tmp_path / "arena")
    original = digest_of(folder)

    (folder / ".DS_Store").write_text("left by the Finder", encoding="utf-8")
    assert digest_of(folder) == original

    (folder / "games" / "stop.js").write_text("easier rules", encoding="utf-8")
    assert digest_of(folder) != original


def test_an_address_opens_its_task_in_english(tmp_path: Path) -> None:
    folder = tmp_path / "my arena"

    assert address_of(folder, TASKS_BY_ID["stop"]) == f"{folder.as_uri()}/index.html?lang=en#stop"
    assert address_of(folder, TASKS_BY_ID["cups"]) == f"{folder.as_uri()}/cups.html?lang=en&role=agent"


def test_the_catalog_has_the_thirteen_tasks_once() -> None:
    assert len(TASKS) == len(TASKS_BY_ID) == 13
    assert [task.code for task in TASKS] == ["A1", "A2", "B1", "B2", "B3", "C1", "C2", "D1", "D2",
                                             "E1", "E2", "E3", "E4"]
