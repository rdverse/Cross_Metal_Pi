# Research: what we checked before running on the Mac

Checked on 2026-12-25. Nothing here was timed on a Mac or a Raspberry Pi.

## Summary

| The plan assumes | Result | How we know |
|---|---|---|
| Sending in tiles saves time | **Only with enough work per tile** | Calculated |
| Pixel layout matters to the Mac | **Unlikely** | Calculated |
| Raw frames fit the link | **Gigabit yes, slow link no** | Calculated |
| Tiles can beat compressed video | **Unlikely on a slow link, open on gigabit** | Calculated from a published test |
| One compiler can target both machines | **It builds for both, not run on either** | Tested here |
| This test measures correctly | **Answers and link speed yes, GPU timing not yet** | Tested here |

One frame is 2.09 MB. It takes 17.9 ms at 117 MB/s and 83.6 ms at 25 MB/s.

## 1. Tiles only save the work that overlaps the transfer

With n pieces, sending time S, early work W and remaining work R, the best possible saving is:

```text
saving = min(W, S) x (1 - 1/n) / (S + W + R)
```

If R is 10 ms and n is 17, saving 10% needs at least 3.3 ms of early work on gigabit, and 11.1 ms on the slow link.

The model in this test does about 0.8 billion operations early in the light case and 10.4 billion in the heavy case, then 10.0 billion on the whole frame. Apple gives the 8-core M1 GPU [2.6 trillion operations a second](https://www.apple.com/uk/newsroom/2020/11/apple-unleashes-m1/). Real code reaches only part of that, so this prediction covers full, half and quarter speed:

| Case | Best possible saving | Prediction |
|---|---|---|
| Gigabit, heavy | 15% to 31% | Matters, unless starting many small GPU jobs costs too much |
| Gigabit, light | 1% to 3% | Does not matter |
| Slow link, heavy | 4% to 13% | Probably does not matter |
| Slow link, light | 0% to 1% | Does not matter |

So the run on the Mac mainly tests one thing: whether the GPU can start small jobs cheaply enough to keep the saving in the first row.

## 2. Layout has little to win on a Mac

For layout to save 10% on gigabit, putting the pixels in order must cost the Mac at least 2.8 ms a frame. That means moving them slower than 0.75 GB/s. The M1's memory runs at [68 GB/s](https://en.wikipedia.org/wiki/M1_chip), where the same job takes about 0.06 ms. On the slow link the bar is higher still.

Layout could still matter in ways this test does not cover: on the Pi's own processor, or if it makes the data smaller to send.

## 3. Raw frames do not fit a slow link

Thirty raw grayscale frames a second need 62.7 MB/s. That is about half of gigabit Ethernet, and two and a half times what a 25 MB/s link carries. On slower links the Pi has to send less data, not just send it in a better order.

## 4. Compressed video is the one to beat

Raspberry Pi's own test puts a Pi 5 at [62% to 89.5% of one core](https://pip-assets.raspberrypi.com/categories/685-app-notes-guides-whitepapers/documents/RP-010033-WP-1-H.264%20encoding%20performance%20on%20Raspberry%20Pi%205_series%20computers.pdf) for 1080p30 H.264 in low-latency mode. That is 21 to 30 ms of one core's time a frame. At 20 Mb/s, a frame is then about 83 KB, 25 times smaller than raw.

| | Raw, sending only | H.264, encoding plus sending |
|---|---|---|
| Gigabit | 17.9 ms | about 21 to 31 ms |
| 25 MB/s | 83.6 ms | about 24 to 33 ms |

This assumes encoding takes as long as its core time, and leaves out decoding. The published test gives no delay per frame, so step 2 has to measure it.

## 5. One Halide program builds for both machines

[`checks/halide_two_targets.py`](checks/halide_two_targets.py) writes grayscale, blur and patch packing once, in Halide 22.1.0. Its answer matches numpy on a Linux PC. It then builds for 64-bit ARM Linux and for macOS with Metal. Neither build has been run, and the Metal code has not been through Apple's compiler.

## 6. The test itself

- All 12 settings give the reference answer with both full-size models on a Linux CPU.
- Swapping two pieces, reading rows as patches, or using another frame is caught.
- The first version of the slowed link lost about 4 ms a frame, which was 21% on gigabit. The cause was counting the time spent passing data on as time on the cable. It now runs 1% to 3% slow on Linux, and a test covers it.
- Still unknown: whether the link is as accurate on macOS. Each run checks this and warns above 5%.

## What this could mean for the plan

If the Mac run agrees, the stronger question is **where to split, how big the tiles are, and how much to shrink the data**, with layout dropped. That is a decision for after the run, following SC-002 to SC-004 in the [spec](spec.md).
