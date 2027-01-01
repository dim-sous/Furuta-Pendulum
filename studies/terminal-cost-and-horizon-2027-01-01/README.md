# The terminal cost and a longer prediction horizon, with the friction of the simulated plant above the model's (2027-01-01)

The scripts and their output for the entry of this date in `FINDINGS.md`, "the terminal cost and a longer prediction horizon,
with the friction of the simulated plant above the friction in the system model". The pendulum's code is its branch
`ekf-against-the-maths-page` at `eb84e2a`, unchanged and not dirty; no file of the pendulum was changed for this study.

Every script is run in the pendulum's repository with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python <script> …`. Every
setting changed here is on the "New run" form, so the 24 records are made by the pendulum's own command, go to the pendulum's
`results/simulation/` and can be opened in the Lab. Two kinds of record go to a folder outside the repository, `<OUT>`,
which was a temporary one and is not kept: the one of 0.05 s that built the solver for the horizon of 1 s, and the eight
with the integration step halved, whose settings do not say that it was halved.

| File | What it is |
|---|---|
| `make.py` | Makes the closed-loop simulations, one after the other: `… make.py <OUT> terminal1`, `… probe`, `… horizon1s`. After each command it prints the largest resident memory of a process so far. |
| `make-terminal1.log` | Its output for the 12 with the weight of the terminal cost 1 and the prediction horizon of 0.5 s: the friction of both joints of the simulated plant times 1.0, 1.1, 1.2 and 1.3, three repeats each. |
| `make-probe.log` | Its output for the one of 0.05 s with the horizon of 1 s, made before the 12 to read the memory that its solver takes: 158 MB. |
| `make-horizon1s.log` | Its output for the 12 with the weight of the terminal cost 0 and the prediction horizon of 1 s. The six with the friction times 1.2 and 1.3 end at 0.240 s and at 0.225 s: IPOPT does not converge at one OCP. |
| `table.py` | Reads the 24 records and the 12 of the studies of 2026-12-31 with the weight 0 and the horizon of 0.5 s, and prints the numbers: one line for each closed-loop simulation, one for each condition, and every failed check in the record's own words. `… table.py table.json` writes the json as well. |
| `table.log`, `table.json` | Its output. |
| `describe.py`, `describe.log` | What the records show beside those numbers, from the first repeat of each condition: each approach of the pendulum that falls back, each time it leaves the 2 deg again, the share of each second with the motor torque at a limit, IPOPT's iterations with the last five OCPs of a record that ends early, the state at 0.200 s with the horizon of 1 s, and IPOPT's iterations at each OCP from 0.200 s to 0.260 s. |
| `halve.py`, `halve.log` | The check on the numerics: the first repeat of each of the eight conditions made here, again with the integration step of the simulated plant and of the EKF halved (`… halve.py <OUT>`). The number of integration steps is not on the form, so it is set in the running program. |
| `figure.py`, `terminal-cost-and-horizon.png` | The figure, drawn from `table.json`: `… figure.py table.json terminal-cost-and-horizon.png`. |

## What was said before it was made

The three predictions, the conditions, the three repeats and the cost were said in the chat before the first closed-loop
simulation. One source named there was wrong: the record of 2026-12-26 with 0.49 s holds another number (the time from which
the angle of the pendulum stays within 10 deg of the unstable equilibrium). The entry in `FINDINGS.md` names the right one.

## Memory

A horizon of 1 s (N = 200) had not been tried on this laptop, and the memory cap of the pendulum's `CLAUDE.md`
(`systemd-run … MemoryMax`) could not be set in this session. So the closed-loop simulations were made one at a time, and
one of 0.05 s was made first: its process took 158 MB at most, and no process of the 12 took more than 174 MB.
