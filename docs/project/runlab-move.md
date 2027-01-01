# Plan: the Furuta pendulum onto RunLab

Written 2026-12-23, on RunLab 1.29.0. Not started. This file goes when the work is merged.

## Order

1. Done: the EKF's learnt length and its use in the NMPC, merged on 2026-12-23 (#15, `adbc0ac`). The
   developer stopped that session: documents and RunLab come first, and the control work goes on
   afterwards on a new branch, the 18 NMPC runs left in `FINDINGS.md` with it.
2. The pendulum moves to the common format, documents only, branch `common-format`. `FINDINGS.md`
   stays in project-notes, private, with a row of its own in the pendulum's table (the developer, 2026-12-23). It
   came into this repository on 2027-01-01.
3. The simulation on RunLab, a branch of its own (below).
4. The linear analysis, a branch of its own (below). It waits (the developer, 2026-12-26) for a place for analysis in
   the Lab, RunLab's issue #85.

## Decided by the developer, 2026-12-23

| Question | Answer |
|---|---|
| When | the format before RunLab; the control work after both |
| `run.py`'s experiment list, PNGs and overlays | RunLab replaces them |
| Motion | a 3D scene played on the page; the MP4 code goes |
| Who does what | the developer decides what the page shows, Claude writes |
| Settings on the form | everything the experiments use, and the plant |
| A changed plant | only the simulated pendulum changes; the controllers and the EKF keep `config.py`'s values |
| Charts | all of today's, a phase plot, and diagnostics like DeePC's |
| Diagnostics | NMPC solver charts; pole map; Bode and margins; step and impulse |
| Extra numbers | time to upright, largest arm swing, balancing chatter, tap recovery |

The README's usage, checks and layout change with it, and `docs/project/decisions.md` gets the entry.

## The simulation

**The form.** Defaults come from `config.py`; angles in degrees; a setting of a controller not
picked does not apply.

| Group | Settings |
|---|---|
| Run | controller (open loop, PID, swing-up + PID, NMPC), what it sees (true state, EKF), duration |
| Start | arm angle, pendulum angle, both rates |
| Open-loop torque | shape (none, pulse, sine), size, start, length, frequency |
| Tap | size (0: none), time, length |
| PID | the six gains |
| Swing-up | gain, the angle where the PID takes over, the angle where it hands back |
| NMPC | period, RK4 steps, horizon, the four scales of its cost |
| EKF | Q_c and R per joint, starting uncertainty, the push state, the learnt length and its hold |
| Plant | motor strength (1: as in the model), arm mass and length, rotor inertia, pendulum mass and length, friction on/off, each joint's friction |

Not on the form: the 0.05 N m cap (the rule every controller is compared under), the sample time,
IPOPT's options, and what `tune.py` and `sysid.py` use.

**The charts.** Arm angle; pendulum angle; distance from upright; both rates; torque (motor, tap,
the cap as bounds); energy balance; motor work; the phase plot (angle from upright against rate).
EKF runs: angle errors, rate errors, NEES and NIS with their 95% bounds. NMPC runs, per solve:
solve time, IPOPT iterations, cost.

**The scene.** The arm, the pendulum and the tip's trail: a plotly figure with frames, which
RunLab plays on its card, one per run shown.

**The words.** Each failed check is a `Message`, so the page's Messages card says it in full;
their count is in the table.

**The numbers.** Failed checks; energy balance residual; motor work; friction loss; EKF RMS errors
and shares inside the NEES and NIS bounds; mean and worst solve time; and the four chosen, defined
as in `FINDINGS.md`:

- time to upright: first within 2 degrees, and from when it stays there, up to the tap if there is one;
- largest arm swing: the furthest the arm turns from its start;
- balancing chatter: RMS motor torque from 5 s on, only for runs with no tap;
- tap recovery: how far the pendulum swings out, the time until it is back within 2 degrees for
  good, how far the arm swings from where it was.

**The code.** One new flat file holding the declaration, the settings, the record and the run.
`run.py` keeps `simulate` and the checks (`sysid.py` uses them) and loses its `main`. `model.py`
takes the plant's values as an argument, `config.py`'s by default. `viz.py` keeps the two friction
figures. `config.py` loses `EXPERIMENTS`, `RUN` and `COMPARE`. One test, `check_project`.

**Lost.** The runs saved until now (`results/`, `.npz`) are not listed on the page; they stay on
disk. A torque or tap that is not one of the shapes above needs a change in the code.

**Memory.** The Lab starts as many runs as the computer has cores, 12 here; the project allows
about 6 NMPC runs in WSL's 7 GB (it restarted WSL on 2026-11-08). The Lab is started with
`PYTHON_CPU_COUNT=6`, inside the memory cap the project already uses. RunLab is not changed.

**How it is checked.**

1. Every experiment of the present list run before and after, equal bit for bit; independent runs
   side by side, at most 6, under the memory cap.
2. A rod 30% longer on the form gives the other session's result of 2026-12-23: the NMPC loses it
   with the nominal length and balances it with the learnt one.
3. Each of the four new numbers against its value in `FINDINGS.md`, on the code version it was
   measured on.
4. `check_project`; then the Lab driven by Claude, and a walkthrough for the developer.

## The linear analysis

A second piece: the pendulum linearised about upright, the PID closing the loop, sampled at the
controller's 1 ms with the torque held.

- Pole map: without control, and with the PID.
- Bode magnitude and phase of the loop opened at the motor torque; its margins in the table.
- Step and impulse on the pendulum's joint: the response of the pendulum and of the arm.

To settle when it is planned: friction near rest, and whether the EKF belongs in the loop.

Both change the answer. Calculated in scratch on 2026-12-26, `3a5c825`, the script not kept: `config.py`'s gains, sampled at
1 ms, the loop opened at the motor torque, the EKF at its steady-state gain (equal to `estimator.py`'s own to 3e-9), the
same friction slope in the plant and in the filter. **Not checked against a simulation.**

| Friction slope | Feedback | Phase margin | Gain margins | Ms |
|---|---|---|---|---|
| viscous only (the arm moving faster than about 0.01 rad/s) | true state | 55 deg | -16.0, +31.8 dB | 1.09 |
| viscous only | EKF | 30 deg | -9.4, +10.2 dB | 2.04 |
| at zero speed, 13 times the viscous one | true state | 88 deg | -5.5, +31.8 dB | 1.17 |
| at zero speed | EKF | 42 deg | -15.0, +12.1 dB | 1.68 |

## Tried in scratch, 2026-12-23

A made-up flat project, in a folder with a space in its name, on RunLab 1.29.0 (`ecded4d`): one
module is both the declaration and the piece; a run and a sweep of three are saved;
`check_project` passes; the page answers; a setting that does not apply is refused; two runs
overlaid on a line that doubles back (the phase plot). Not tried: a scene, a message, the
pendulum's own code.
