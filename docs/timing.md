# Timing

## What the clock covers

One clock, `time.perf_counter()` in the GPU process. No other process's clock is compared with it, so it works the same when the camera is on another machine.

```text
 start                                arrived              end
   |-- request --|-- pieces arrive -----|-- rest of work ----|  trailer is read
   |             |  per-piece work runs |                    |
   |<------------ arrival_ms ---------->|                    |
   |<--------------------- latency_ms ---------------------->|
```

| Timing | From | To | Used for |
|---|---|---|---|
| `latency_ms` | Just before the request is sent | The answer is computed | Every verdict |
| `arrival_ms` | The same start | The last byte of the last piece is in the buffer | Checking the link's speed |
| `packing_ms` | Added up in the camera process, on its own clock | | Information only |

- `latency_ms` includes the request, packing, the link and all GPU work. It leaves out reading the trailer and copying the answer to numpy.
- `arrival_ms` includes the Python work of handing over earlier pieces, because one thread does both. That is why the link is judged only on whole frames.
- `packing_ms` is not extra time. Packing one piece can overlap sending the one before.

## How the slowed link keeps its speed

The link gives each chunk of up to 16 KiB the time it would spend on a real cable, then passes it on. A full chunk takes 140 µs at 117 MB/s and 655 µs at 25 MB/s:

```python
>>> from tilebench.link import CHUNK
>>> [round(CHUNK / speed * 1e6) for speed in (117e6, 25e6)]
[140, 655]
```

`free_at` is the moment the cable has finished with everything so far. For each chunk:

1. Look, without waiting, whether bytes are already there.
2. Read up to 16 KiB. This waits if there is nothing yet.
3. If nothing was there in step 1, the cable was idle: move `free_at` up to now, unless it is already later.
4. Add the chunk's own time, `count / bytes_per_second`.
5. Wait until `free_at`, then send the chunk.

Step 3 is what makes it accurate. When data is waiting, the next chunk's time starts where the last one *should* have ended, not when Python got round to it. A late chunk is made up for by the next one. An earlier version that always started from now lost about 4 ms a frame.

Example at 117 MB/s, with a frame already queued and Python taking 20 µs to handle each chunk:

| Chunk | Should leave at | Counting from now would leave at |
|---|---|---|
| 1 | 140 µs | 140 µs |
| 2 | 280 µs | 300 µs |
| 128, the last | about 17.9 ms | about 20.4 ms |

### Waiting to the exact moment

Sleep can overshoot by a millisecond or more, which is several chunks. So [`wait_until`](reference/link.md#wait_untilmoment) sleeps only until 2 ms before the moment, then checks the clock in a loop. Both chunk times above are under 2 ms, so while data flows the link never sleeps and keeps one processor core fully busy. That is why it is a separate process.

Requests go back at full speed, on a second thread.

## Order and warm-up

For the full test, one round is 48 combinations: 2 links, 2 amounts of work and 12 settings. Each combination runs 6 frames in a row. With `--camera` there is one link, so 24 combinations and half the timed runs below. The first is thrown away as a warm-up, and the round keeps the median of the other 5 for each timing.

| | Full | `--quick` |
|---|---|---|
| Rounds | 8 | 2 |
| Frames kept, plus one warm-up | 5 | 1 |
| Model width | 192 | 24 |
| Timed runs, with warm-ups | 2304 | 192 |

The order is shuffled again for each round, so slow drift, such as heat, does not always hit the same setting. The shuffle starts from seed 0, so every run uses the same orders.

Before that, `check_answers` runs every combination once and compares each answer with the reference. Every number has to be within 0.01.

## The waiting check

`python -m tilebench.idle` asks another question: does the same work take longer after the Mac has been waiting? It uses no link and no other process. For each of 6 waits (0 to 80 ms) and 3 ways to spend them, it:

1. Runs the heavy model on a whole frame three times, so that each wait starts from full speed.
2. Waits: asleep, with one processor core busy, or with the GPU busy on small multiplications.
3. Times the same work once.

It does this 30 times in shuffled order, or twice with `--quick`. How it reads the outcome is in [Results](results.md#the-waiting-check).
