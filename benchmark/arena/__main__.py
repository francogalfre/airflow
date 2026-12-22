import argparse
from collections.abc import Sequence
from pathlib import Path

from benchmark.arena.catalog import TASKS
from benchmark.arena.checkout import address_of, require_known_version
from benchmark.arena.columns import read_agent, read_references
from benchmark.arena.table import render_table


def main(arguments: Sequence[str] | None = None) -> int:
    """List the tasks of a local copy of the arena, or compare the logs that it saved."""
    options = _parser().parse_args(arguments)

    try:
        return options.run(options)
    except (OSError, ValueError) as error:
        raise SystemExit(f"benchmark.arena: {error}") from error


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m benchmark.arena")
    commands = parser.add_subparsers(required=True)

    listing = commands.add_parser("list", help="check a copy of the arena and show the address of each task")
    listing.add_argument("folder", type=Path, help="the arena's own folder, the one with index.html")
    listing.set_defaults(run=_list)

    score = commands.add_parser("score", help="compare agents by the logs that the arena saved")
    score.add_argument("folders", type=Path, nargs="+", help="one folder of logs for each agent, named after it")
    score.add_argument("--reference", type=Path, help="a YAML file with published scores to compare with")
    score.set_defaults(run=_score)

    return parser


def _list(options: argparse.Namespace) -> int:
    require_known_version(options.folder)

    for task in TASKS:
        sound = "needs sound" if task.needs_sound else "no sound needed"
        print(f"{task.code} {task.name}  [{task.category}, {sound}]\n  {address_of(options.folder, task)}")

    return 0


def _score(options: argparse.Namespace) -> int:
    references = read_references(options.reference) if options.reference else []
    print(render_table([*map(read_agent, options.folders), *references]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
