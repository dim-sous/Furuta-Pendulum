# Plan: one home for each setting, in three steps

Written 2026-12-29, on the pendulum's main at `5aba62f` and RunLab 1.31.0.

**Where it stands, 2027-01-01: the three steps are merged, and issue #41 is closed.** On 2026-12-29 you chose design B,
struck nothing and agreed to the seven checks. The same evening you ended the pendulum's use for learning design, so no
piece was written by hand: Claude built each step whole (the pendulum's `decisions.md`, 2026-12-29), between two pieces
of maths (you, 2026-12-31). Step 2.1 passed its four checks: the pendulum's #53. Step 2.2 passed its eight checks: #54.
Step 2.3, built after you agreed to its specification, passed its eight checks: #55. The pendulum's main is at
`69cae3f`. This file was to go when the work was merged. It stays for now: the pendulum's design page names its section
"What could go", and the sections from there on hold what has no other home yet (`status.md`, under "Left, in order").

Claude wrote it on your word of 2026-12-28: "for this first design attempt, i am gonna give the reins to you". The
git steps of steps 2.2 and 2.3 were made by Claude, each on your word of that day, and the merges on your word of
2027-01-01 ("merge everything, clean up and wrap up").

Three documents go together:

- **The design,** the pendulum's `docs/design/02-the-nmpc-settings.md`, with its drawing: two designs
  compared, the one chosen, its specification and its checks. Your answers are at its end.
- **This plan:** the order of the steps, how each step is proved, what could be removed first, and what waits.
- **How the design was made,** `design-walkthrough.md` in this repository's folder `learning`: the method, step by
  step, with what went wrong on the way.

The scripts of every check, the two prototypes as patches, the second designer's whole proposal and the reviewer's
report are in `studies/redesign-2026-12-29/`, beside this file. Its `README.md` says how to repeat each check.

## The idea

Today the name of an NMPC setting is typed in four places, and one of the four can be forgotten without an error. The
proposal makes the form's declaration the one home of a setting. The value and the reason for it move into the
declaration, the hand-written mapping goes, and a block is handed the settings of its group as one object.

No name on the form changes, and no saved simulation is touched. The map of task 1 keeps its ten files. It loses one
arrow: `control` no longer needs the OCP's file.

![The files today, and after steps 2.1 and 2.2](redesign-map.drawio.svg)

An arrow from A to B says that file A imports file B. The right panel is read from the prototype.

## Order

Each step is one pull request. The design page specifies all three.

| Step | What changes | Files | Who |
|---|---|---|---|
| 2.0 | You strike the settings that you no longer use, from the list below. | none: you struck nothing (2026-12-29) | done |
| 2.1 | A pure move: `ocp.py` becomes `nmpc.py`, and the NMPC's controller moves into it from `control.py`. | `ocp.py`, `control.py`, `bench.py`, the NMPC's test file, `pyproject.toml`, the README, the maths page, and comments in `config.py` and `estimator.py` | Claude |
| 2.2 | The form's declaration becomes the one home of an NMPC setting. The dict `NMPC` and the mapping go. | `bench.py`, `nmpc.py`, `config.py`, the NMPC's test file, the README, the maths page, the pendulum's `CLAUDE.md` and `decisions.md` | Claude; the pendulum's #54, built on 2026-12-31, waits for your merge |
| 2.3 | The same for the EKF's 12 settings. The dict `EKF` keeps the friction of the EKF's model, and the friction identification asks the form for the EKF's settings. | `estimator.py`, `bench.py`, `config.py`, `sysid.py`, a new test file, the README, the maths page, the pendulum's `CLAUDE.md` and `decisions.md` | Claude; the pendulum's #55, built on 2026-12-31 on top of #54, waits for your merge |

Issue #41 ends there. One decision is put off on purpose: whether the declarations then move from the form into the
blocks' own files (design A on the design page). It is decided when the controllers get files of their own (issue
#39), on that design's page. The design page of issue #41 says what would make that move worth its cost.

## How a step is proved

The checks are specified on the design page. This section says how to carry them out. Every command is run in the
pendulum's repository. `$S` stands for the study's folder, `studies/redesign-2026-12-29/`, and `$T` for a folder
outside the repository, so that no file is left in it.

| Check | Before the step, on main | After the step, on the branch | It passes when |
|---|---|---|---|
| The tests | | `uv run pytest` | every test passes |
| The form | `uv run python $S/dump_fields.py $T/form-before.json` | the same command, to `$T/form-after.json` | `cmp $T/form-before.json $T/form-after.json` prints nothing |
| The twelve comparison simulations | `uv run python $S/make_comparison.py $S/comparison_simulations.json $T/before` | `$S/repeat.sh . $T/before/simulation $T/copies` | the last line is "exit 0" |
| No solver compiled anew | `ls /tmp/furuta_nmpc > $T/solvers-before.txt` | the same, to `$T/solvers-after.txt` | `cmp` prints nothing for the two files |

The study already holds the list of the form's settings on main at `5aba62f`, as `form-on-main-5aba62f.json`.

On the prototype the twelve take 24 seconds to repeat. A closed-loop simulation with the NMPC runs under the memory cap
of the pendulum's `CLAUDE.md`, and `repeat.sh` sets it.

The twelve comparison simulations. Their exact settings are in `comparison_simulations.json`.

| Name | Controller | Feedback | What it sets besides |
|---|---|---|---|
| `open-pulse` | open-loop input | none | a pulse of the input, all four initial states, a disturbance |
| `open-sine-no-friction` | open-loop input | none | a sine of the input, friction of the simulated plant off |
| `pid-ekf-plant` | PID alone | output feedback | 40 settings: the six gains, all twelve of the EKF's, 14 of the simulated plant's 15, a step of the reference, a disturbance |
| `swing` | energy swing-up + PID | state feedback | the three settings of the swing-up, a disturbance |
| `swing-ekf` | energy swing-up + PID | output feedback | nothing more |
| `nmpc-default` | NMPC | state feedback | nothing more |
| `nmpc-tuned` | NMPC | state feedback | 21 settings: the NMPC's sampling time and integration steps, both horizons, every entry of the weighting matrices, the weight of the terminal cost, the input constraints, the constraints on the rate of change of the input, and a step of the reference that the NMPC sees ahead |
| `nmpc-terminal-set` | NMPC | state feedback | the terminal constraint, from an initial angle of the pendulum of 170° |
| `nmpc-soft-ekf` | NMPC | output feedback | soft constraints on the arm's angle θ_1, the estimated disturbance in the prediction, the estimated factor on the pendulum's length, a shorter pendulum, a disturbance |
| `nmpc-rti` | NMPC, real-time iteration | state feedback | a disturbance |
| `nmpc-limits-hard-60` | NMPC | state feedback | hard constraints on both angles; on main the solver reports an infeasible OCP at t = 0.300 s and the simulation ends there, as the saved simulation `limit60_hard` did on 2026-12-25 |
| `nmpc-limits-hard` | NMPC | state feedback | hard constraints on both angles, at other values |

What the twelve prove, and what they do not, is on the design page under "What check 3 sees". In short: every one of
the 80 settings holds another value than its default in at least one of them, and 63 of the 80 in exactly one. A
setting is seen only if the simulation responds to it, and three kinds of setting are known not to act in the twelve.

## What could go

You allowed this on 2026-12-28: "NMPC settings you no longer use may be deleted with their code in ocp.py. I first list
every setting with what uses it, and you say which go." This is the list. It is counted by a script, `census.py` of the
study, over the 62 saved simulations of `results/simulation/`. An older file lacks the settings that were added after
it, so the second number of a cell is how many files hold the setting.

| Setting | Label on the form | Default | Saved simulations with another value | Lines of the NMPC's file that read it |
|---|---|---|---|---|
| `nmpc_solver` | Solver | IPOPT | 10 of 21 | 1 |
| `nmpc_period` | Sample time | 0.005 | 0 of 62 | 3 |
| `nmpc_substeps` | Integration steps per sample | 3 | 0 of 62 | 2 |
| `nmpc_horizon` | Prediction horizon | 0.5 | 6 of 62 | 4 |
| `nmpc_control_horizon` | Control horizon | empty | 0 of 62 | 3 |
| `nmpc_q_pendulum` | Weight Q_α, pendulum angle | 131.312 | 0 of 62 | 1 |
| `nmpc_q_arm` | Weight Q_θ, arm angle | 3.64756 | 0 of 62 | 1 |
| `nmpc_q_pendulum_rate` | Weight Q_α̇, pendulum rate | 0.0 | 2 of 59 | 1 |
| `nmpc_q_arm_rate` | Weight Q_θ̇, arm rate | 0.0 | 2 of 59 | 1 |
| `nmpc_r` | Weight R, torque | 400.0 | 0 of 62 | 1 |
| `nmpc_r_change` | Weight RΔ, torque change | 1600.0 | 0 of 62 | 1 |
| `nmpc_preview` | Preview the reference | off | 1 of 56 | 1 |
| `nmpc_u_min` | Input min | -0.05 | 2 of 62 | 5 |
| `nmpc_u_max` | Input max | 0.05 | 2 of 62 | 5 |
| `nmpc_rate` | Limit the input rate | off | 1 of 62 | 4 |
| `nmpc_rate_min` | Input rate min | -0.025 | 0 of 62 | 5 |
| `nmpc_rate_max` | Input rate max | 0.025 | 0 of 62 | 5 |
| `nmpc_theta_min` | Arm angle min | empty | 7 of 53 | 1 |
| `nmpc_theta_max` | Arm angle max | empty | 7 of 53 | 1 |
| `nmpc_alpha_min` | Pendulum angle min | empty | 0 of 53 | 1 |
| `nmpc_alpha_max` | Pendulum angle max | empty | 0 of 53 | 1 |
| `nmpc_soft` | Soften the angle limits | off | 5 of 53 | 1 |
| `nmpc_soft_linear` | Weight ρ1, limit passed | 100000.0 | 0 of 53 | 1 |
| `nmpc_soft_quadratic` | Weight ρ2, limit passed squared | 3282.81 | 0 of 53 | 1 |
| `nmpc_terminal_weight` | Weight β, terminal cost | 1.0 | 19 of 47 | 3 |
| `nmpc_terminal_set` | Terminal constraint | off | 9 of 47 | 3 |
| `nmpc_disturbance` | Predict with the estimated disturbance | off | 1 of 39 | 4 |

Thirteen of the 27 never held another value in a saved simulation. The count does not say that a setting is unused: the
entries of the weighting matrices act in every simulation at their defaults, and the study scripts were not counted for
each setting. Two features are never switched on in a saved simulation: the control horizon, and the constraints on
the pendulum's angle θ_2.

The other groups, in short:

| Group | Settings | Never another value | Changed in a saved simulation |
|---|---|---|---|
| Run | 3 | 0 | the controller (57 of 62), what the controller sees (61), the duration (37) |
| Initial state | 4 | 3 | the pendulum's initial angle (15 of 62) |
| Reference | 2 | 0 | both (14 of 56) |
| Open-loop input | 5 | 5 | none |
| Disturbance | 3 | 1 | its size (20 of 62) and its start (11) |
| PID | 6 | 6 | none |
| Swing-up | 3 | 3 | none |
| EKF | 12 | 10 | "Estimate disturbance" (2 of 62), "Estimate length factor" (2) |
| Plant | 15 | 14 | the pendulum's length (2 of 62) |

In all, 55 of the 80 settings never held another value. No saved simulation uses the PID alone or the open-loop input:
57 of the 62 use the NMPC and 5 the energy swing-up + PID.

Claude proposes to strike nothing unseen, and offers three remarks:

- **The PID alone** is your own idea of 2026-12-28, and it belongs to issue #39. One measurement supports it. From an initial
  angle of the pendulum within the angle at which the PID takes over, the PID alone and the energy swing-up + PID give
  the same state and the same input at every sampling instant: from 170° under state feedback and from 165° under
  output feedback. From 150° and from 120° the PID alone does not reach the unstable equilibrium (`pid_vs_hybrid.py`
  of the study, 2026-12-28).
- **The open-loop input** is used by no saved simulation. The second designer would delete it. Claude would keep it:
  it is the only way to excite the simulated plant with no controller from the form, and two of the twelve comparison
  simulations use it.
- **The 15 model parameters of the simulated plant on the form** were changed in two saved simulations only. The
  robustness study on your list of ideas needs them.

**What the saved simulations hold.** Of the 57 saved simulations with the NMPC, 12 were made before the terminal cost
existed, and their files hold no value of the weight β. RunLab reads such a file without an error and gives the setting
today's default, 1. `status.md` already says so for the simulations that wait: "The runs already made have β = 0". The
proposal changes none of this, and it does not repair it either.

## What this work found for the other issues

This plan fixes nothing in them. Each gets its own design page first.

| Issue | What this work found |
|---|---|
| #40, the estimate by position | The NMPC reads the estimated disturbance as the fifth entry of what the estimator returns, and the factor on the pendulum's length as the last. `bench.py`, `control.py` and `run.py` each know the order. Step 2.2 leaves this as it is: the NMPC is told by two arguments what the estimator adds. |
| #39, the controllers | Nine lines of `bench.py` compare the controller's name today. Issue #39 counted 18 places at an older commit. Design A of issue #41 is one answer to "where do a controller's settings live", and it is weighed on that issue's design page. |
| #42, the signals | Nothing new. |

## Left out on purpose

Each with the event that would call for it.

- **The solvers in a file of their own.** The first prototype split them from the NMPC. Nothing else uses them, so
  they stay in the NMPC's file. A second user of a solver would call for the split.
- **The solvers' own options on the form.** The study scripts changed them by replacing the project's values. A study
  that needs them twice would call for it.
- **A simulated plant that can be advanced by one sampling time from outside.** Today the loop is one function. A
  program that trains a control law by reinforcement learning would call for it.
- **A repair of the saved simulations that lack a setting.** It is RunLab's to decide what a file without a setting
  means.

## For you to decide

The design page ends with your answers. One thing is left, and it keeps its default unless you say otherwise.

A setting that is declared on the form and never used fails a test (check 5), and the closed-loop simulation gets no
check of its own. This is Claude's to decide: "this does not sound like math" (you, 2026-12-31).

| # | Question | Default |
|---|---|---|
| 1 | Is the work of the study entered in `FINDINGS.md`? | no entry until you ask; the study's `README.md` holds it |

The entry that this design was Claude's, on your word, is in the pendulum's `decisions.md` under 2026-12-29.

## To report to RunLab

Four things that RunLab 1.31.0 does, found on the way. Each is yours to file. The scripts that show them are in the
study, and `runlab-facts.md` there lists what each one printed.

1. A saved file that lacks a setting, or holds it under an old name, is read without an error, and the setting gets
   today's default.
2. A setting cannot depend on a setting of another RunLab part, in either direction. A condition between two blocks
   can then not be shown on the form.
3. A setting of a RunLab part that is typed while the part does not apply is refused by the part's name. The refusal
   does not name the setting or its value.
4. A setting of a RunLab part gets a new name, the part's name and a dot before its own, and nothing maps an old name
   to it.

The first one touches the proposal's own proof, so it was checked: RunLab compares the settings as well as the
series, and a default that differs is reported.

## Not known

- The comparison simulations repeat to one part in 10⁹ on this computer. Whether they do on another computer was not
  tried.
- The Lab's page was not opened on the copy of the proposed design. The list of the form's settings is equal to
  main's, byte for byte, and the page is drawn from that list.
- How many study scripts change each setting was not counted.
- The books and papers cited in project-notes' `design-walkthrough.md`, in its folder `learning`, were quoted from
  memory and not looked up.
