# Results and verdicts

## From timings to yes or no

This happens separately for each of the four cases: gigabit or slow link, light or heavy work. With `--camera` there are two: light and heavy work over the real network. The code is in [verdict](reference/verdict.md).

1. **Split the rounds.** Rounds 1, 3, 5 and 7 are for picking, rounds 2, 4, 6 and 8 for judging. One lucky round cannot do both.
2. **Pick.** The candidate with the lowest median latency in the picking rounds.
3. **Judge.** In each judging round, `gain = (baseline - best) / baseline`. A gain of 0.10 is 10% faster.
4. **Decide.** It matters if the median gain is at least 10% **and** the gain is above zero in every judging round.

| Question | Candidates | Baseline |
|---|---|---|
| `tile size` | 6 settings in `rows` | A whole frame in `rows` |
| `layout` | 6 settings in `patches` | The winner of `tile size` |
| `both` | All 12 | A whole frame in `rows` |

Layout is compared with the best tile size, so it gets no credit for what tiles already gain. The baseline is among the candidates for `tile size` and `both`, so when nothing beats it, the gain is exactly zero.

### Worked example

Tiles win the picking rounds. They gain 20% and 12% in the judging rounds, so the middle gain is 16% and they matter:

```python
>>> from tilebench.verdict import judge
>>> whole, tiles = (1, "rows"), (17, "rows")
>>> rounds = [{whole: 100, tiles: 85}, {whole: 100, tiles: 80}, {whole: 100, tiles: 84}, {whole: 100, tiles: 88}]
>>> result = judge(rounds, [whole, tiles], whole)
>>> result["best"], round(result["gain"], 2), result["matters"]
((17, 'rows'), 0.16, True)
```

Make one judging round slightly worse than the baseline, and the answer is no, although the middle gain is still well over 10%:

```python
>>> rounds[1], rounds[3] = {whole: 100, tiles: 70}, {whole: 100, tiles: 101}
>>> result = judge(rounds, [whole, tiles], whole)
>>> round(result["gain"], 3), result["lowest_gain"], result["matters"]
(0.145, -0.01, False)
```

What a yes or no means for the project is in the [spec](../specs/001-tile-stream-test/spec.md#success-criteria).

## Warnings

A run with any warning does not count.

| Warning | When | Where the number comes from |
|---|---|---|
| Did not run on a Mac GPU | MLX's default device is not a GPU | MLX |
| Quick run | `--quick` was used | The command |
| On battery | `pmset -g batt` says `Battery Power` | macOS only |
| Low Power Mode | `pmset -g` shows `lowpowermode 1` | macOS only. If the line is missing, there is no warning |
| Busy at the start | Load over the last minute is above 3 | `os.getloadavg()`, before anything starts |
| Very slow rounds | More than 10% of settings have a round at least 25% above their own median | The results |
| Link off its speed | Slowed links only: more than 5% off, either way | Median `arrival_ms` of whole frames in `rows`, against `FRAME_BYTES / speed` |

The last two apply to `tilebench.run` only.

## The waiting check

`lost` is the median time after 80 ms minus the median time after 0 ms, for each way of waiting. The first row that fits is the answer:

| Condition | Answer |
|---|---|
| Asleep loses less than 10% of its time at 0 ms | The Mac does not get slower |
| Staying busy on the processor loses at most half of what sleeping does | The processor is the main cause |
| Staying busy on the GPU loses at most half of what sleeping does | The GPU is the main cause |
| None of these | Unclear |

The waits in between are printed and saved, but do not affect the answer.

## The saved files

Each run writes one JSON file to `results/` in the folder it was started from, named after the time in UTC, such as `tiles-20261225-061500.json`. Two runs of the same kind that finish in the same second would overwrite each other.

Both kinds start with:

| Field | Type | Meaning |
|---|---|---|
| `time` | text | When it was saved, in UTC |
| `machine.chip`, `.system` | text | Chip name, and system with kernel version. Never the computer's name |
| `machine.python`, `.mlx`, `.numpy` | text | Versions |
| `machine.gpu` | true or false | Whether MLX used a GPU |
| `machine.load_at_start` | number | Load over the last minute |
| `machine.on_battery` | true or false | macOS only |
| `machine.low_power_mode` | true or false | macOS only, and left out if macOS does not report it |
| `warnings` | list of text | As printed. Empty for a run that counts |

### `tiles-*.json`, from `tilebench.run`

| Field | Type | Meaning |
|---|---|---|
| `needed_gain` | number | The 10% rule, as 0.1 |
| `two_machines` | true or false | Whether `--camera` was used. The address is never saved |
| `link_speeds.<link>` | number | Bytes per second, from whole frames in `rows`. Includes the time to ask for the frame |
| `link_errors.gigabit`, `.slow` | number | 0.02 means 2% slower than set. Empty for a real network |
| `noisy_share` | 0 to 1 | Share of settings with a very slow round |
| `verdicts[]` | 4 items, or 2 with `--camera` | One per case, with `link`, `work` and `answers` |
| `verdicts[].answers` | object | `tile size`, `layout` and `both` |
| `….best`, `….baseline` | `[pieces, layout]` | The settings compared |
| `….gain`, `….lowest_gain`, `….highest_gain` | number | Median and range over the judging rounds |
| `….matters` | true or false | The verdict |
| `results[]` | 48 per round, or 24 with `--camera` | One per combination, in the order measured |
| `results[].round` | number | Counts from 0, so even numbers are the picking rounds |
| `results[].link`, `.work`, `.pieces`, `.layout` | | The combination |
| `results[].latency_ms`, `.arrival_ms`, `.packing_ms` | number | Medians over the frames kept. See [Timing](timing.md#what-the-clock-covers) |

### `idle-*.json`, from `tilebench.idle`

| Field | Type | Meaning |
|---|---|---|
| `results[]` | 18 items | One per way of waiting and length |
| `results[].way` | text | `asleep`, `processor busy` or `GPU busy` |
| `results[].wait_ms` | number | Length of the wait |
| `results[].times_ms` | list | Every repeat, in the order measured |
