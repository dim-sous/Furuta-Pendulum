# Why the arm turns when the friction of the simulated plant is higher than in the system model (2026-12-31)

The scripts and their output for the entry of this date in `FINDINGS.md`, "why the arm turns whole turns when the friction of
the simulated plant is higher than in the system model". The pendulum's code is its branch `ekf-against-the-maths-page` at
`eb84e2a`, unchanged and not dirty; no file of the pendulum was changed for this study.

Every script is run in the pendulum's repository with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync python <script> <OUT> …`,
where `<OUT>` is a folder outside the repository. The records that the pendulum's own command makes go to the pendulum's
`results/simulation/` and can be opened in the Lab. A record made in the running program (below) goes to `<OUT>/simulation/`:
its settings do not say what was changed, so it cannot be made again from them and is kept out of the Lab. The folder
`<OUT>` was a temporary one and is not kept: `make.py` and `halve.py` make its records again, and the two controls show that
a record made twice is the same bit for bit.

| File | What it is |
|---|---|
| `make.py` | Makes the closed-loop simulations, one after the other. With names after `<OUT>`, only those conditions. |
| `make.log` | Its output for the first 25: the friction of both joints times 1.05, 1.1, 1.15, 1.2, 1.25; of one joint alone times 1.3; of both joints times 1.3 with the same in the system model of the NMPC and of the EKF; and the control of that second way of making a record. |
| `make2.log` | Its output for the 8 added after the first results: the friction in the system model of the NMPC alone, of the EKF alone, the control of the wrapping, and the friction times 1.1 for 30 s. |
| `table.py` | Reads every record and prints the numbers: one line for each closed-loop simulation, one for each condition, and whether each control equals the record it is held beside. |
| `table.log`, `table.json` | Its output. |
| `describe.py`, `describe.log` | What the records show beside those numbers, from the first repeat of each condition: each time the pendulum comes towards the unstable equilibrium and falls back, what the arm and the motor torque do in each second, the EKF's estimation errors, IPOPT's iterations, and the energy that the friction of each joint takes. |
| `halve.py`, `halve.log` | The check on the numerics: one closed-loop simulation of each of the ten conditions made here, and the one of 30 s, again with the integration step of the simulated plant and of the EKF halved. A first pass over the first eight conditions was made with an earlier form of the script; the log is of the second pass, in which those eight came back with the same numbers. |
| `figure.py`, `arm-turns.png` | The figure, drawn from `table.json`: `… figure.py table.json arm-turns.png`. |

## The three ways a record is made here

1. **By the pendulum's own command** (`furuta run simulation --name … --set …`): every condition that the "New run" form can
   state. The friction of the simulated plant is on the form (`arm_viscous`, `arm_coulomb`, `arm_breakaway`, `pend_viscous`,
   `pend_coulomb`, `pend_breakaway`).
2. **In the running program, with `config.EKF` changed before the command's own function is called.** The friction of the
   system model of the NMPC and of the EKF is not on the form: `bench.py` hands `config.EKF["friction_arm"]` and
   `config.EKF["friction_pend"]` to both. The control: with the factor 1.0 this way gives the record of the pendulum's own
   command, bit for bit.
3. **In the running program, with `nmpc.controller` and `estimator.ekf` wrapped,** each multiplying the friction it is
   handed, to give the two system models different frictions. The control: with both wrapped at 1.3 this way gives the record
   of way 2, bit for bit.

"The friction times f" multiplies the three friction torques of a joint (viscous, Coulomb, breakaway) by f; the breakaway
speed stays. In the system model the same three numbers of `config.EKF` are multiplied, so the model with the factor 1.3
stands to the plant with the factor 1.3 as the model with no factor stands to the plant with none: it keeps its own
identified values and has no Stribeck peak.

## What was not said before it was made

The predictions for the first 25 closed-loop simulations were drafted before the first of them and were not said to the
developer before it; the entry in `FINDINGS.md` says so. The predictions for the 8 that were added were said in the chat
before they were made.
