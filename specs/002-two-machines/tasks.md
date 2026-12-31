# Tasks: Stop on a stall, and run on two machines

**Input**: [spec.md](spec.md), [plan.md](plan.md)

- [x] T001 [US1] Time limits in `tilebench/receiver.py` and `tilebench/run.py`, with tests
- [x] T002 [US1] Close the connection on any error in `tilebench/sender.py`, with a test
- [x] T003 [US2] `--port` in `tilebench/sender.py` and `--camera` in `tilebench/run.py`, with tests
- [x] T004 [US1] Pause the camera, a link and a camera on another network stack, and see the test end
- [x] T005 [US2] Run `--quick` between two network stacks, with only numpy on the camera side
- [x] T006 Update `README.md` and `docs/`
- [ ] T007 Run the full test once on the Mac, to see that its numbers have not moved
- [ ] T008 [US2] Decide what a run with a real Pi must show, then run it
