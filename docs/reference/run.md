# `tilebench/run.py`

The main command: starts the processes, checks the answers, measures, judges, prints and saves. Run as `python -m tilebench.run [--quick]`.

| Constant | Value | Meaning |
|---|---|---|
| `LINKS` | `{'gigabit': 117000000.0, 'slow': 25000000.0}` | Bytes per second |
| `SETTINGS` | `[(pieces, layout) for pieces in PIECES for layout in LAYOUTS]` | All 12 |
| `LINK_TOLERANCE` | `0.05` | Largest link error without a warning |
| `BUSY_LOAD` | `3` | Highest load at the start without a warning |
| `SLOW_ROUND` | `1.25` | A round this many times a setting's median is very slow |
| `NOISY` | `0.10` | Largest share of settings with such a round without a warning |

### `helper(module, *arguments)`

A context manager that runs `python -m tilebench.<module>` and gives the port it prints. It uses the same Python as the caller. It waits for that first line without a time limit, and raises `RuntimeError` if the process ends first. On leaving, it terminates the process and waits for it to go.

### `close_enough(answer, reference)`

True if the shapes match and every number is within 0.01. Exact equality would be too strict: splitting the same sum differently changes the last digits. Values that are not a number never match.

### `check_answers(receivers, models)`

Runs frame 1 through every link, model and setting, and compares each answer with `Model.answer`. On the first mismatch it exits and names the setting.

### `measure(receivers, models, rounds, frames)`

Times every combination once per round, in a new order each round. Each runs `frames + 1` frames in a row and drops the first. Returns a list of dicts, one per combination and round, with the median of each timing. The order and counts are in [Timing](../timing.md#order-and-warm-up).

### `link_errors(results)`

Returns `{link: error}`, where 0.02 means frames took 2% longer than the set speed allows. It uses only whole frames in `rows`: smaller pieces and packing would add time that is not the link's.

### `verdicts(results)`

Regroups the results into rounds for each link and amount of work, and passes them to [`judge_all`](verdict.md#judge_allrounds). Returns four dicts with `link`, `work` and `answers`.

### `noisy_share(results)`

The share of combinations whose slowest round took at least 1.25 times their median. Each of the 48 counts once, however many slow rounds it has.

### `read_power(source, settings)`

Reads the text of `pmset -g batt` and `pmset -g`. Returns `on_battery`, and `low_power_mode` only if macOS printed it. It takes text instead of running the commands, so it can be tested on any system.

### `machine()`

Returns the `machine` part of the [saved file](../results.md#the-saved-files). It leaves out the computer's name. On macOS it runs `sysctl` and `pmset`, and an error in either stops the run.

### `machine.ask(*command)`

Runs a command and returns what it prints, without spaces at the ends. Raises `CalledProcessError` if the command fails.

### `reasons_for_doubt(about, quick, errors, noisy)`

Returns every warning as a list of sentences. An empty list means the run counts. The rules are in [Results](../results.md#warnings). `idle` uses it too, with no link errors and no noise.

### `save(name, about, record)`

Writes `results/<name>-<UTC time>.json` in the current folder, and makes the folder if needed. Puts `time` and `machine` before the record. Returns the path.

### `show(results, found, errors)`

Prints a table per link and amount of work, its three verdicts, and each link's error. It changes nothing.

### `main()`

1. Read the machine and build both models.
2. Start the sender and two links, and connect.
3. Check the answers, then measure.
4. Stop the other processes, then judge, print and save.

An error in steps 1 to 3 means that nothing is saved.
