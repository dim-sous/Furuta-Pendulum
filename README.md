# Furuta Pendulum

A rotary (Furuta) inverted pendulum simulated from first principles in Python, with controllers that swing it
up from rest and balance it.

![Energy swing-up from rest, handing over to the PID near upright](media/swing_up.gif)

*Energy swing-up from rest handing over to the PID near upright, torque capped at 0.05 N m.*

## About

A learning project. The plant is a Quanser QUBE-Servo 2: a motor turns a horizontal arm, and a pendulum swings
freely at the arm's tip. Everything is built from the physics up:

- **Model.** Lagrangian equations of motion derived symbolically in [CasADi](https://web.casadi.org/),
  reproducing Cazzolato & Prime (2011), with smooth Stribeck friction and Quanser's published parameters.
- **Simulation.** The torque is held constant over each 1 ms controller sample and RK4 integrates in between;
  every run checks its energy balance.
- **Controllers.** Open loop; two summed PIDs (pendulum and arm) whose gains are tuned by IPOPT on the
  simulated closed loop; energy-based swing-up (Åström & Furuta 2000) handing over to the PID; a nonlinear MPC
  that swings up and balances in one law, with no switching, its problems solved to convergence by IPOPT or, about five
  times faster, by one real-time iteration each. Every controller is capped at 0.05 N m, the real
  motor at 10 V.
- **Disturbances.** A short torque pulse (a tap) on the pendulum while it balances.
- **Sensing.** The encoders' angles, rounded to whole counts, feed an extended Kalman filter whose estimate
  the controller can use instead of the true state; each run chooses.
- **Comparisons.** Runs are set, launched, saved and laid over each other on one local page, the Lab of
  [RunLab](https://github.com/dim-sous/RunLab), e.g. the energy swing-up + PID against the NMPC on the same task.

The equations, parameters, controller laws and their sources are in [docs/math.md](docs/math.md).

## Installation

Needs [uv](https://docs.astral.sh/uv/), and `gcc` for the gain tuner and the NMPC. From the project folder:

```
uv sync
```

This creates `.venv/` with Python 3.13 (pinned in `.python-version`) and the exact library versions pinned in
`uv.lock`.

## Usage

```
uv run lab
```

Opens the Lab in the browser. "New run" sets a run (controller, what it sees, start, tap, gains, the simulated
pendulum itself) and launches it; ticked runs are drawn together, chart by chart, with their key numbers side by side
and a 3D scene that plays each run in real time. The defaults of the NMPC's and the EKF's settings are typed where the
form declares them, in `bench.py`, each with the reason for it; every other default comes from `config.py`, which holds
every other parameter. A changed pendulum changes only the simulated one: the controllers and the EKF keep the values
of `config.py`.

The same from the command line, each run saved as `results/simulation/<name>.json`:

```
uv run furuta settings simulation
uv run furuta run simulation --set controller=NMPC --set tap_size=0.005 --name nmpc-tap
```

The NMPC compiles its solver with `gcc` on first use, and again for any new setting of its own but the values of its
limits (about 3 s, cached in the system's temporary folder); a 10 s NMPC run then takes about 20 s, or 7 s with
`--set nmpc_solver=RTI`, longer beside others, and 200 MB of memory. The Lab runs as many at once as the computer
has cores. To run several NMPC runs under a limit, start it with one, here 6 runs at a time and 4.5 GB in all:

```
PYTHON_CPU_COUNT=6 systemd-run --user --scope -p MemoryMax=4500M -p MemorySwapMax=0 uv run lab
```

```
uv run python tune.py
```

Tunes the PID gains by optimization and prints them, ready to paste into `config.PID_GAINS`. It compiles one
closed-loop sample to C, hence `gcc`.

```
uv run python sysid.py
```

Identifies the arm's friction from simulated encoder data, by the methods named in `config.SYSID_RUN`; minutes of
computing.

## Checks

Every run checks that the state stays finite, that the energy balance closes
(E(t) − E(0) = motor work + disturbance work − friction loss, within `config.ENERGY_TOL`), and that friction
never adds energy. A failed check does not stop the run: the run is saved, says in words on the page what failed, and
counts its failed checks among its key numbers.

`uv run pytest` checks the documents (every file and test they name exists), runs the linter, compares the energies
written by hand in `model.py` with their derivation from the rotation matrices, compares the EKF and the NMPC's OCP with
their formulas in `docs/math.md`, each worked out a second time with numpy, and makes a few simulations of half a second
or less, to check that the Lab can set, load and draw a run, that a tap lasts as long as set, and that a run that blows
up is kept and says so. It does not check a run's physics. GitHub runs the same on every pull request to `main` and every
push to it (`.github/workflows/checks.yml`).

## Project layout

| File | Role |
|---|---|
| `config.py` | every parameter and setting but the NMPC's and the EKF's on the form: plant, torque cap, PID gains, tuning, swing-up, a run's defaults, the friction of the EKF's model, the options of the NMPC's solvers |
| `bench.py` | the simulation on RunLab: its settings (the NMPC's and the EKF's with their values), its run, its key numbers and charts |
| `model.py` | the plant: kinematics, Lagrangian, equations of motion, friction, RK4 step |
| `control.py` | controllers (`open_loop`, `pid`, `swing_up`) and the PID law shared with the tuner |
| `nmpc.py` | the NMPC: its optimal control problem, written once, the solvers that take it (IPOPT, real-time iteration), and its controller |
| `estimator.py` | the extended Kalman filter on the encoder angles |
| `run.py` | simulation loop and checks |
| `tune.py` | PID gain tuning by optimization |
| `sysid.py` | friction identification: steady speeds with least squares, and the EKF's likelihood |
| `viz.py` | the 3D scene, and the figures of the friction identification |
| `docs/math.md` | model, numerics and controllers, with references |
| `docs/project/` | where the work stands (`status.md`); the events with no pull request; the decisions and why; what went wrong |
| `docs/design/` | the design pages, one per design: what was compared, what was chosen and why |
| `FINDINGS.md` | the log of results: each investigation, dated, with its conditions |
| `studies/` | the scripts, logs and figures of each investigation, as they ran |
| `tests/` | the checks on the documents, the linter, the energies written by hand, the EKF, the NMPC's OCP and its real-time iteration, and the bench |
| `media/` | the GIF above |

Each kind of information has one home; the table opens `CLAUDE.md`.

## Limitations

- Simulation only; no hardware.
- The encoders are ideal apart from their resolution: no electrical noise, missed counts or delay.
- The EKF claims about half of its true angle error: it takes the encoders' rounding error as fresh noise at
  every reading, while it repeats as long as the count does (see `docs/math.md`, section 7). The controllers use its
  estimate, not that claim.
- The motor is a pure torque source: its electrical dynamics and back-EMF are not modelled.
- The pendulum joint has viscous friction only; Quanser publishes no Coulomb value for it.

## References

The main sources; the full list is in [docs/math.md](docs/math.md#references).

- B. S. Cazzolato, Z. Prime, "On the dynamics of the Furuta pendulum", *Journal of Control Science and
  Engineering*, vol. 2011, art. 528341, 2011. doi:10.1155/2011/528341
- K. J. Åström, K. Furuta, "Swinging up a pendulum by energy control", *Automatica* 36(2), 287–295, 2000.
- J. A. E. Andersson, J. Gillis, G. Horn, J. B. Rawlings, M. Diehl, "CasADi: a software framework for
  nonlinear optimization and optimal control", *Mathematical Programming Computation* 11(1), 1–36, 2019.
- A. Wächter, L. T. Biegler, "On the implementation of an interior-point filter line-search algorithm for
  large-scale nonlinear programming", *Mathematical Programming* 106(1), 25–57, 2006.
- H. Homburger, J. Frey, S. Wirtensohn, M. Diehl, J. Reuter, "Millisecond NMPC for swing-up and stabilization of
  the Furuta pendulum in real world", *IEEE Transactions on Control Systems Technology*, 2025.
  doi:10.1109/TCST.2025.3616367

## License

[MIT](LICENSE)
