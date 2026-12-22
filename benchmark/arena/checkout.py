import hashlib
from pathlib import Path

from benchmark.arena.catalog import CUPS
from benchmark.arena.schema import Task

COMMIT = "0525a19899c45181e5cb61985b15acee56c826dd"
DIGEST = "815f5105759cb6b4a2f7992f2bd69ac91500631bf646e639df61336a8efebb55"
PLAYED_SUFFIXES = {".html", ".js", ".css"}


def require_known_version(folder: Path) -> None:
    """Check that a copy of the arena is the version these scores are defined for.

    Args:
        folder: The arena's own folder, the one with `index.html`.

    Raises:
        ValueError: If the folder is not the arena or is another version of it.
    """
    if not (folder / "index.html").is_file():
        raise ValueError(f"{folder} has no index.html: give the arena's own folder")

    if digest_of(folder) != DIGEST:
        raise ValueError(f"{folder} is not the version of commit {COMMIT}: its scores would not be comparable")


def digest_of(folder: Path) -> str:
    """One hash over the name and the content of every file the pages run."""
    paths = {path.relative_to(folder).as_posix(): path for path in folder.rglob("*")
             if path.suffix in PLAYED_SUFFIXES}
    digest = hashlib.sha256()

    for name in sorted(paths):
        digest.update(f"{name} {hashlib.sha256(paths[name].read_bytes()).hexdigest()}\n".encode())

    return digest.hexdigest()


def address_of(folder: Path, task: Task) -> str:
    """The address of a task in English, ready to paste in a browser."""
    if task.id == CUPS:
        return f"{(folder / 'cups.html').resolve().as_uri()}?lang=en&role=agent"

    return f"{(folder / 'index.html').resolve().as_uri()}?lang=en#{task.id}"
