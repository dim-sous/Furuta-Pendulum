# What the estimated length factor gains when the pendulum's length is wrong, with the weight of the terminal cost 1 (2027-01-01)

The scripts and their output for the entry of this date in `FINDINGS.md`, "what the estimated length factor gains for the NMPC
when the pendulum's length is wrong, with the weight of the terminal cost beta = 1". The pendulum's code is its branch
`ekf-against-the-maths-page` at `eb84e2a`, unchanged and not dirty; no file of the pendulum was changed for this study.

Every script is run in the pendulum's repository with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python <script> …`. Every
setting changed here is on the "New run" form, so the 12 records are made by the pendulum's own command, go to the pendulum's
`results/simulation/` and can be opened in the Lab. The pendulum with the right length is six records of the study
`length-mismatch-beta1-2027-01-01`, which are not made again. The 4 records with the integration step halved go to a folder
outside the repository, `<OUT>`, which was a temporary one and is not kept: their settings do not say that the step was halved.
Their numbers are kept here, in `halve.log`, `halved.log` and `halved.json`.

| File | What it is |
|---|---|
| `make.py` | Makes the 12 closed-loop simulations, one after the other: the pendulum's length of the simulated plant times 0.7 and times 1.3, "Estimate length factor" on and off, three repeats each (`… make.py`, or `… make.py on` and `… make.py off`). After each command it prints the largest resident memory of a process so far: 175 MB at most. |
| `make.log` | Its output. |
| `gain.py` | Reads the 12 records and the six with the right length, with the reader of the study `length-mismatch-beta1-2027-01-01`, after holding each record to the settings of its condition. For each length it prints the numbers with the estimate on and off, the difference "off minus on" beside its floor, and every failed check. Two numbers are added to that reader's: the estimate of the length factor at 8 s minus the true factor, and the RMS estimation error of the pendulum's angular velocity over the time that all six records of a length cover, since three records end at 0.645 s. `… gain.py gain.json` writes the json as well. |
| `gain.log`, `gain.json` | Its output. |
| `describe.py`, `describe.log` | What the records show beside those numbers, from the first repeat of each of the four conditions: each approach of the pendulum that falls back, each time it leaves the 2 deg again, the estimate of the length factor at the times read, the time from which it is within 5 % and within 1 % of the true factor, and the instant from which it is held, where the arm is after 2 s, the share of each second with the motor torque at a limit, and IPOPT's iterations. For the condition whose records end early: the nearest approach and the state at the last sampling instant, for each of the three repeats. |
| `halve.py`, `halve.log` | The check on the numerics: the first repeat of each of the four conditions again, with the integration step of the simulated plant and of the EKF halved (`… halve.py <OUT>`), each held beside the record that `make.py` made. The number of integration steps is not on the form, so it is set in the running program. |
| `halved.py`, `halved.log`, `halved.json` | Where the two records of a condition part (`… halved.py <OUT> halved.json`): the largest difference in the angle of the pendulum, and the first OCP at which the two closed loops, still in the same state, get solutions of different cost or different inputs; then the failed checks of both records in their own words, and IPOPT's iterations at their last four OCPs. The json keeps the numbers of both records for the figure. |
| `figure.py`, `on-and-off-length-wrong.png` | The figure, drawn from the two jsons: `… figure.py gain.json halved.json on-and-off-length-wrong.png`. A filled mark is one closed-loop simulation, the three repeats of a condition one above the other; a ring is a first repeat made again with the integration step halved. Where a condition has no number, a line of text says when its three simulations end. |

## What was said before it was made

The question, six predictions with their sources and what would show each wrong, two points with no prediction, the
conditions, the three repeats and the cost were said in the chat before the first closed-loop simulation.

## What was changed after the first reading

No record was made twice, and none was thrown away. Three scripts were extended after their first run, and each log here is
that of the last run:

- `gain.py` gained the estimation error over the time that all six records of a length cover, when the three records that end
  at 0.645 s turned out to have a shorter "first second"; `halved.py` keeps the same number in its json. The other rows of
  `gain.log` hold the numbers of its first run, and the table of `halved.log` did not change.
- `describe.py` gained the lines on the records that end early, and `halved.py` the failed checks and the last four counts of
  iterations, printed under its table. Its table and its json did not change with that.
- `figure.py` was drawn twice. In the first picture a label ran off the right edge and the third panel had no rings; it was
  not sent.

`halve.py` was run once, before `gain.py` was extended; what it prints does not pass through the lines that were added.

## Memory

The closed-loop simulations were made one at a time, since the memory cap of the pendulum's `CLAUDE.md`
(`systemd-run … MemoryMax`) could not be set in this session. No process took more than 175 MB.
