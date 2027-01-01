# Which use of the estimated length factor carries its gain when the pendulum's length is wrong, with the weight of the terminal cost 1 (2027-01-01)

The scripts and their output for the entry of this date in `FINDINGS.md`, "which of its two uses carries the gain of the
estimated length factor when the pendulum's length is wrong, with the weight of the terminal cost beta = 1". The pendulum's code
is its branch `ekf-against-the-maths-page` at `eb84e2a`, unchanged and not dirty; no file of the pendulum was changed for this
study.

Every script is run in the pendulum's repository with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python <script> …`.

"Estimate length factor" switches two things at once: the EKF estimates the factor on the pendulum's length, and the NMPC
predicts with that estimate. The two cases that have one of them alone are not settings of the "New run" form: `bench.py` gives
one switch to both. So `mixed.py` wraps, in the running program, the function that builds the NMPC. A record made so does not
say what was changed and cannot be made again from its own settings. The 12 records, the 3 controls and the 4 records with the
integration step halved therefore go to a folder outside the repository, `<OUT>`, which was a temporary one and is not kept;
they are not in the pendulum's `results/simulation/` and not in the Lab. Their numbers are kept here, in the logs and in
`use.json`. The two cases that the form can state, "Estimate length factor" off and on, are the 12 records of the study
`length-wrong-beta1-2027-01-01`, which are in the pendulum's `results/simulation/` and are not made again.

| File | What it is |
|---|---|
| `mixed.py` | Makes the closed-loop simulations, one after the other (`… mixed.py <OUT> [names …]`): for the pendulum's length of the simulated plant times 0.7 and times 1.3, the EKF alone estimating the length factor (the NMPC built without it) and the NMPC alone predicting with the true factor (the EKF without it), three repeats each; and three controls of this way of making a record, one closed-loop simulation each. Its settings are read from `make.py` of the study `length-wrong-beta1-2027-01-01`. For each simulation it prints what `bench.py` asked the NMPC to be built with and what it was built with. |
| `controls.log`, `mixed.log` | Its output for the three controls, and for the 12. The largest resident memory of a process: 174 MB. |
| `halve.py`, `halve.log` | The check on the numerics: the first repeat of each of the four conditions again, with the integration step of the simulated plant and of the EKF halved (`… halve.py <OUT>`). The number of integration steps is not on the form, so it is set in the running program. |
| `use.py` | Reads the 12 records beside the 12 of the study `length-wrong-beta1-2027-01-01`, with that study's reader, after holding each record to the settings of its condition (`… use.py <OUT> use.json <the folder given to that study's halve.py>`). For each length it prints the numbers of the four cases, four differences between two cases beside their floor, and every failed check; then the three controls, each beside the record it should equal or be near, with where the two part; then the first repeat of each of the eight conditions beside the same with the integration step halved. |
| `use.log`, `use.json` | Its output. |
| `describe.py`, `describe.log` | What the records show beside those numbers, from the first repeat of each of the four new conditions (`… describe.py <OUT>`): each approach of the pendulum that falls back, each time it leaves the 2 deg again, the estimate of the length factor at the times read, where the arm is after 2 s, the share of each second with the motor torque at a limit, and IPOPT's iterations. For the condition whose records end early: the nearest approach and the state at the last sampling instant, for each of the three repeats. Copied from `describe.py` of the study `length-wrong-beta1-2027-01-01`. |
| `known.py`, `known.log` | The case with a known answer for the length factor (`… known.py`): the system model with the factor s is the system model of a pendulum s times as long at the same mass, at 1000 states, inputs and disturbances, for s = 0.7, 1 and 1.3. It makes no closed-loop simulation. |
| `figure.py`, `which-use-of-the-length-factor.png` | The figure, drawn from the json: `… figure.py use.json which-use-of-the-length-factor.png`. A filled mark is one closed-loop simulation, the three repeats of a case one above the other; a ring is a first repeat made again with the integration step halved. Colour says which length the NMPC predicts with, and the mark's shape says whether the EKF estimates the factor. Where a case has no number, a line of text says when its three simulations end. |

## What was said before it was made

The question, five predictions with their sources and what would show each wrong, two points with no prediction, the
conditions, the three repeats, the controls and the cost were said in the chat before the first closed-loop simulation. The
source of the third prediction is a sketch of mine, said as one.

## What was changed after the first reading

No record was made twice, and none was thrown away. `mixed.py`, `halve.py` and `describe.py` were not changed after they ran.
`use.py` was extended four times after its first run, and its log here is that of the last run. After each change the
new log was held beside the one before: the numbers that were already there did not move.

- The estimate of the length factor is read at the last sampling instant of a record. The first run read it at 8 s, as the
  study before does, and so had none for the three records that end at 0.635 s.
- The fourth of the differences was named again: "both" minus "the NMPC alone" changes two things, since in "both" the NMPC
  is handed the EKF's estimate and not the true factor.
- One number was added with no prediction: the RMS estimation error of the pendulum's angular velocity over the 0.3 s from the
  start of the disturbance. It was added after the largest angle after the disturbance turned out to be larger with the NMPC
  alone than with both.
- The two cases of the study before are read with the integration step halved as well, so that the estimation error of all
  four cases is over the same time; and for two records held side by side it prints where their inputs part, and what motion
  is left between 3 s and the disturbance.

`known.py` was written after the closed-loop simulations were made. `figure.py` was drawn twice: in the first picture a label
ran off the right edge, and the rings of the two earlier cases in the third panel were over another time than their marks; it
was not sent.

## Memory

The closed-loop simulations were made one at a time, since the memory cap of the pendulum's `CLAUDE.md`
(`systemd-run … MemoryMax`) could not be set in this session. No process took more than 174 MB.
