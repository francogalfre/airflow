# External arena
`benchmark/arena/` scores Freefall, or any other desktop agent, on a public set of 13 browser games that
nobody here wrote. The world never waits for the agent: things move, a voice changes its mind and the
clock runs. Each task goes from 0 to 1000 points, and the page keeps the score.

The arena is not part of this repository. Get a copy of it at commit
`0525a19899c45181e5cb61985b15acee56c826dd`; the tool refuses any other version, because the scores would
not be comparable. It runs offline, with no server.

## Prepare the Mac
- Give the terminal the Accessibility and Screen Recording permissions, and choose a cloud planner that
  accepts pictures.
- Set a spending limit in Settings before the first run. The limit is for each task, and the default is
  10 dollars. A task goes on by itself through all its levels, up to 30 minutes.
- Use one browser window of about 1280 by 800 points, always visible and next to the terminal. A page that
  is hidden, even for a moment, makes the round invalid.
- Leave the page's sound on. Muting it also makes the round invalid.

## Run a task

```sh
.venv/bin/python -m benchmark.arena list ~/arena
```

`list` checks the copy and prints the address of each task and whether it needs sound. For each one:

1. Paste the address in the browser. Do not change the level settings: the official ones are the defaults.
2. Press the button of the page that shows the prompt for an agent and copy it. Copying it also marks the
   run as played by an agent.
3. Start Freefall with that same text and click the browser window before the five seconds end:

   ```sh
   sleep 5; .venv/bin/python -m runtime --lang en --text "$(pbpaste)"
   ```

4. Do not touch anything until the final results. The levels go on by themselves even when the agent
   stops early, and those levels score 0, as they should.
5. Press "Save log" ("Download log" in the first task) and move the file to `benchmark/out/arena/<agent>/`.
   Keep every run, also the bad ones.

Run each task at least three times, with the same browser, window and model.

## Compare

```sh
.venv/bin/python -m benchmark.arena score benchmark/out/arena/before benchmark/out/arena/after \
  --reference benchmark/out/references.yaml
```

There is one column for each folder, named after it. A cell reads average and number of runs. The rows by
category and overall only use the tasks that every column has. A run that was stopped or had an invalid
round is listed under the table and does not count. A log with another language, level, seed or edition is
refused, and so is one whose score does not follow from its rounds.

`--reference` adds published scores: a name for each column and in it the score of each task by its id, the
last word of its address (`cups` for the first one). `benchmark/out/` is not committed.

## What it does not measure
- **Sound.** Eleven of the 13 tasks speak or play music, and one of those only in some levels. A typed
  request does not listen, so Freefall plays them by sight alone. Read those rows as what it can do
  without hearing, not as its ceiling.
- **Spanish.** The arena only has English and Chinese.
- **The same conditions as a published score.** The computer, the browser and the model of a reference are
  those of whoever published it.

```sh
.venv/bin/python -m pytest -q tests/benchmarks/arena
```
