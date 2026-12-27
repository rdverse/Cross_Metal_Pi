# `tilebench/verdict.py`

Turns timings into yes or no. It uses only the standard library and knows nothing about links or models. The rules, with an example, are in [Results](../results.md#from-timings-to-yes-or-no).

| Constant | Value | Meaning |
|---|---|---|
| `NEEDED` | `0.10` | Smallest median gain that counts. From SC-001 in the spec |

### `judge(rounds, candidates, baseline)`

`rounds` is a list, in the order measured, of `{setting: latency in ms}`. Picks the best candidate on the 1st, 3rd, 5th… round and judges it on the others.

Returns `best`, `baseline`, `gain`, `lowest_gain`, `highest_gain` and `matters`. On a tie, the first candidate in the list wins. Raises `ValueError` with fewer than two rounds.

### `judge.typical(setting)`

The setting's median latency over the picking rounds.

### `judge_all(rounds)`

Answers `tile size`, `layout` and `both` for one link and one amount of work. Settings must be `(pieces, layout)` pairs and include `(1, "rows")`. The best setting for `tile size` becomes the baseline for `layout`.
