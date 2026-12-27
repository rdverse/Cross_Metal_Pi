# Architecture

## What exists

Only step 1 of the project: a test of tile size and layout on one Mac. There is no compiler, no code that picks a split, and nothing has run on a Raspberry Pi. The camera process stands in for the Pi.

## Processes

`python -m tilebench.run` is the GPU process. It starts three more.

```mermaid
flowchart LR
    subgraph main["tilebench.run"]
        R1["Receiver: gigabit"]
        R2["Receiver: slow"]
        M["Models: light, heavy"]
    end
    L1["tilebench.link<br/>117 MB/s"]
    L2["tilebench.link<br/>25 MB/s"]
    S["tilebench.sender<br/>8 frames in memory"]
    S <--> L1 <--> R1
    S <--> L2 <--> R2
    R1 --- M
    R2 --- M
```

| Process | Code | Needs | Threads |
|---|---|---|---|
| GPU | [run](reference/run.md), [receiver](reference/receiver.md), [verdict](reference/verdict.md) | numpy, MLX | One Python thread. MLX adds its own |
| Camera | [sender](reference/sender.md) | numpy | One to accept, one per connection |
| Link, twice | [link](reference/link.md) | Only the standard library | One each way |

All processes share [frames](reference/frames.md), except the link, which only sees bytes. Frames go through one receiver at a time, so the two links never carry data at once.

## Start

1. `run` reads the machine's state, then builds both models. This happens first, so a machine reading is not affected by the test's own load.
2. `run` starts the sender. The sender makes 8 frames, opens a server on a free port of `127.0.0.1`, and prints the port number.
3. `run` reads that line, then starts each link with the sender's port and a speed. Each link opens its own port and prints it.
4. `run` connects one `Receiver` to each link. Only then does the link connect to the sender.

The printed port is the only sign that a process is ready. If it exits without printing, `run` raises `RuntimeError`.

## One frame

```mermaid
sequenceDiagram
    participant G as GPU process
    participant L as Link
    participant C as Camera process
    Note over G: clock starts
    G->>L: request, 7 bytes
    L->>C: passed on at once
    loop each piece
        Note over C: pack, if the layout is patches
        C->>L: pixels
        L->>G: pixels, at the set speed
        Note over G: start per-piece work
    end
    C->>L: trailer, 8 bytes
    Note over G: whole-frame work
    Note over G: answer ready, clock stops
    L->>G: trailer is read after the clock stops
```

The bytes are in [Protocol](protocol.md), the work in [The model](model.md) and the clock in [Timing](timing.md).

## Stop

Leaving the `with` block in `run.main` terminates the slow link, the gigabit link and then the sender, also after an error. The sender and links never stop on their own while they are connected.

| What goes wrong | What happens |
|---|---|
| A setting gives a wrong answer | `run` names it and exits before timing anything |
| The sender or link dies in the middle of a frame | The socket closes, `Receiver.run` raises `ConnectionError`, and nothing is saved |
| A process stays alive but stops sending | `run` waits forever. No socket has a time limit |

## Limits to know before you build on it

- **One machine only.** The sender and link listen on `127.0.0.1`, and the receiver and link connect to it. A real Pi needs an address setting.
- **A bad number of pieces can hang.** `Receiver.run` does not check `pieces`. With 3, the sender's thread fails in `cut` without closing the socket, so the receiver waits forever. `run` only uses allowed values.
- **No version, checksum or error reply** in the protocol. Both ends must run the same code.
- **The link models speed only**, not delay, loss or a changing speed.
