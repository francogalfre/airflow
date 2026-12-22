from benchmark.arena.enums import Category
from benchmark.arena.schema import Task

CUPS = "cups"
ADVANCED = "advanced"
TASKS = (
    Task(CUPS, "A1", "Where's the Ball?", Category.VISION, rounds=10, needs_sound=False),
    Task("penguin", "A2", "Draw a Way Home", Category.VISION, needs_sound=False),
    Task("that", "B1", "That One!", Category.COORDINATION, ADVANCED),
    Task("chorus", "B2", "Catch the Chorus", Category.COORDINATION, ADVANCED),
    Task("foley", "B3", "Foley Studio", Category.COORDINATION, ADVANCED),
    Task("stop", "C1", "Not You!", Category.REACTION),
    Task("studio", "C2", "Poster Partners", Category.REACTION),
    Task("courier", "D1", "Memory Express", Category.MEMORY, ADVANCED),
    Task("festival", "D2", "Festival Manager", Category.MEMORY, ADVANCED),
    Task("duet", "E1", "Play a Duet", Category.COMPREHENSIVE, ADVANCED),
    Task("desk", "E2", "Deadline Desk", Category.COMPREHENSIVE, ADVANCED),
    Task("mask", "E3", "Live Privacy Guard", Category.COMPREHENSIVE),
    Task("robot", "E4", "Conveyor Robot", Category.COMPREHENSIVE, "shift-1-semi", rounds=10),
)
TASKS_BY_ID = {task.id: task for task in TASKS}
