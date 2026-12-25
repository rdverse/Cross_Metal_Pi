# Tasks: Does tile size or layout matter?

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md)

## Phase 1: Setup

- [x] T001 Set up Spec Kit, the principles and `requirements.txt`

## Phase 2: Shared parts

- [x] T002 Frame, cuts, packing and messages in `tilebench/frames.py`, with `tests/test_frames.py`
- [x] T003 Camera process in `tilebench/sender.py`, needing only numpy
- [x] T004 Slowed link in `tilebench/link.py`, with `tests/test_link.py`

## Phase 3: User Story 1 - A yes or no

- [x] T005 [US1] GPU process and model in `tilebench/receiver.py`, with `tests/test_receiver.py`
- [x] T006 [US1] Rules for the verdict in `tilebench/verdict.py`, with `tests/test_verdict.py`
- [x] T007 [US1] The command that runs, prints and saves in `tilebench/run.py`, with `tests/test_run.py`

## Phase 4: User Story 2 - Trust the result

- [x] T008 [US2] Warnings for a wrong machine, a quick run and an inaccurate link in `tilebench/run.py`
- [x] T009 [US2] Check the plan's assumptions and write them up in `research.md`

- [x] T010 [US2] Trial runs on the Mac. They led to T011 and T012
- [x] T011 [US2] Warnings for battery power, Low Power Mode, a busy Mac and uneven rounds in `tilebench/run.py`

## Phase 5: User Story 3 - Know what waiting costs

- [x] T012 [US3] The waiting check in `tilebench/idle.py`, with `tests/test_idle.py`

## Phase 6: The answer

- [ ] T013 Run the waiting check once and the full test twice on the Mac, without warnings, and compare the verdicts
- [ ] T014 Compare the results with the predictions in `research.md`
- [ ] T015 The owner decides: continue, drop layout, or rethink (SC-002 to SC-004)
