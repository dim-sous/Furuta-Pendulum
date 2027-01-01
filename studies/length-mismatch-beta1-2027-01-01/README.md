# The two results of 2026-12-31 on the length factor, again with the weight of the terminal cost 1 (2027-01-01)

The scripts and their output for the entry of this date in `FINDINGS.md`, "the two results of 2026-12-31 on the length factor,
again with the weight of the terminal cost beta = 1". The pendulum's code is its branch `ekf-against-the-maths-page` at
`eb84e2a`, unchanged and not dirty; no file of the pendulum was changed for this study.

Every script is run in the pendulum's repository with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python <script> …`. Every
setting changed here is on the "New run" form, so the 42 records are made by the pendulum's own command, go to the pendulum's
`results/simulation/` and can be opened in the Lab. The 14 records with the integration step halved go to a folder outside
the repository, `<OUT>`, which was a temporary one and is not kept: their settings do not say that the step was halved. Their
numbers are kept here, in `halve.log`, `halved.log` and `halved.json`.

| File | What it is |
|---|---|
| `make.py` | Makes the 42 closed-loop simulations, one after the other: seven simulated plants, "Estimate length factor" on and off, three repeats each (`… make.py`, or `… make.py on` and `… make.py off`). After each command it prints the largest resident memory of a process so far: 176 MB at most. |
| `make.log` | Its output. |
| `compare.py` | Reads the 42 records and the 42 of the study `length-mismatch-2026-12-31` (the weight 0), with the two readers of the studies before this one, and prints for each plant the numbers of the four sets side by side, the difference "off minus on" under each weight beside its floor, and every failed check. Last, the control: the six records made here whose settings are those of a record of the study `terminal-cost-and-horizon-2027-01-01`, held against it. `… compare.py compare.json` writes the json as well. |
| `compare.log`, `compare.json` | Its output. |
| `describe.py`, `describe.log` | What the records show beside those numbers, from the first repeat of each of the 14 conditions: each approach of the pendulum that falls back, each time it leaves the 2 deg again, the estimate of the length factor at the times read and the instant from which it is held, where the arm is after 2 s, the share of each second with the motor torque at a limit, and IPOPT's iterations. |
| `halve.py`, `halve.log` | The check on the numerics: the first repeat of each of the 14 conditions again, with the integration step of the simulated plant and of the EKF halved (`… halve.py <OUT>`), each held beside the record that `make.py` made. The number of integration steps is not on the form, so it is set in the running program. |
| `halved.py`, `halved.log`, `halved.json` | Where the two records of a condition part (`… halved.py <OUT> halved.json`): the largest difference in the angle of the pendulum, and the first OCP at which the two closed loops, still in the same state, get solutions of different cost or different inputs; then, for the two conditions in which the time at which the pendulum is first within 2 deg moves, what each record does in the first second. The json keeps the numbers of both records for the figure. |
| `figure.py`, `on-and-off-beta1.png` | The figure, drawn from the two jsons: `… figure.py compare.json halved.json on-and-off-beta1.png`. A filled mark is one of the 42; a ring is a first repeat made again with the integration step halved. |

## What was said before it was made

The question, five predictions with their sources and what would show each wrong, three points with no prediction, the
conditions, the three repeats and the cost were said in the chat before the first closed-loop simulation.

## One fault on the way

The first run of `halve.py` stopped before its first closed-loop simulation: it imported `make.py` of another study, because
`compare.py` puts the folders of two other studies first on the import path. `halve.py` now imports its own `make.py` first
and checks where it came from. No record was made by the failed run.

## Memory

The closed-loop simulations were made one at a time, since the memory cap of the pendulum's `CLAUDE.md`
(`systemd-run … MemoryMax`) could not be set in this session. No process took more than 176 MB.
