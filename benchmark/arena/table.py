from collections.abc import Sequence
from statistics import fmean

from benchmark.arena.catalog import TASKS
from benchmark.arena.enums import Category
from benchmark.arena.schema import Column, Task

MISSING = "-"


def render_table(columns: Sequence[Column]) -> str:
    """Compare the columns task by task, as a markdown table of scores out of 1000.

    A cell reads "average (runs)", or only the score for a reference. The averages by category and
    overall only use the tasks that every column has, so they stay comparable.

    Args:
        columns: The agents and the references, in the order to show them.

    Returns:
        The table, and under it the runs that did not count.
    """
    lines = ["| task | " + " | ".join(column.name for column in columns) + " |", "|---|" + "---|" * len(columns)]
    lines.extend(_row(f"{task.code} {task.name}", [_cell(column, task) for column in columns]) for task in TASKS)

    shared = [task for task in TASKS if all(task.id in column.scores for column in columns)]
    for category in Category:
        of_category = [task for task in shared if task.category is category]
        lines.append(_average_row(f"{category} ({len(of_category)})", columns, of_category))

    lines.append(_average_row(f"overall ({len(shared)} of {len(TASKS)})", columns, shared))
    return "\n".join([*lines, *_incomplete_lines(columns)])


def _row(title: str, cells: Sequence[str]) -> str:
    return f"| {title} | " + " | ".join(cells) + " |"


def _cell(column: Column, task: Task) -> str:
    if task.id not in column.scores:
        return MISSING

    score = f"{column.scores[task.id]:.0f}"
    return f"{score} ({column.counts[task.id]})" if task.id in column.counts else score


def _average_row(title: str, columns: Sequence[Column], tasks: Sequence[Task]) -> str:
    cells = [f"{fmean(column.scores[task.id] for task in tasks):.1f}" if tasks else MISSING for column in columns]
    return _row(f"**{title}**", cells)


def _incomplete_lines(columns: Sequence[Column]) -> list[str]:
    return [f"\n{column.name}: {column.incomplete[task.id]} incomplete or invalid run(s) of {task.name}, not counted"
            for column in columns for task in TASKS if task.id in column.incomplete]
