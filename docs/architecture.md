# Architecture

## What exists

Only step 1 of the project: a test of tile size and layout. By default it runs on one Mac, where the camera process stands in for the Pi. It can also use a camera process on another machine. There is no compiler, no code that picks a split, and nothing has run on a Raspberry Pi yet.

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

### With a camera on another machine

`python -m tilebench.run --camera HOST:PORT` starts no other process. One `Receiver`, named `network`, connects straight to a `tilebench.sender --port PORT` that someone started there. The slowed links are left out, because the real network sets the speed.

```mermaid
flowchart LR
    subgraph pi["The other machine"]
        S["tilebench.sender --port 7200"]
    end
    subgraph mac["tilebench.run --camera"]
        R["Receiver: network"] --- M["Models: light, heavy"]
    end
    S <-- "real network" --> R
```

## Start

1. `run` reads the machine's state, then builds both models. This happens first, so a machine reading is not affected by the test's own load.
2. `run` starts the sender. The sender makes 8 frames, opens a server on a free port of `127.0.0.1`, and prints the port number.
3. `run` reads that line, then starts each link with the sender's port and a speed. Each link opens its own port and prints it.
4. `run` connects one `Receiver` to each link. Only then does the link connect to the sender.

The printed port is the only sign that a process is ready. If it exits without printing, or prints nothing for 30 seconds, `run` stops.

With `--camera`, step 1 is the same, and then `run` connects to the camera. That one has to be ready already.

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

Leaving the `with` block in `run.main` terminates the slow link, the gigabit link and then the sender, also after an error. A process that has not ended 2 seconds after being asked is killed. This matters for a paused process on Linux, which would otherwise never end. On macOS it ends when asked. A sender on another machine keeps running, ready for the next test.

| What goes wrong | What happens |
|---|---|
| A setting gives a wrong answer | `run` names it and exits before timing anything |
| The sender or link dies in the middle of a frame | The socket closes, `Receiver.run` raises `ConnectionError`, and nothing is saved |
| A process stays alive but stops sending, or the network drops without a sign | After 10 seconds without a single byte, `Receiver.run` raises `TimeoutError`, and nothing is saved |
| A sender or link never gets ready | `helper` raises `TimeoutError` after 30 seconds |
| The camera on the other machine cannot be reached | `Receiver` raises `ConnectionError` with the address |
| A request the sender cannot serve, such as 3 pieces | The sender closes the connection, so it ends like a dead sender |

`run.main` turns the last five into one line that says which link it was and how far the frame had come, and exits with code 1.

## Limits to know before you build on it

- **No version, checksum or error reply** in the protocol. Both ends must run the same code and the same numpy version. If their frames differ, `check_answers` reports a wrong answer.
- **No password or encryption.** With `--port`, anyone who can reach the sender can ask it for test frames.
- **The other machine is not recorded.** The protocol cannot ask what it is, so the saved file only says that there were two machines.
- **The limit is on silence, not on speed.** A network that delivers one byte every few seconds never reaches it.
- **The GPU has no time limit.** Only connections and the start and end of processes do.
- **The slowed link models speed only**, not delay, loss or a changing speed.
