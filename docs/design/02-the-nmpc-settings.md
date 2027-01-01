# 2. One home for each NMPC setting

Read on main at `5aba62f`, 2026-12-29. Issue #41.

Claude wrote this page on the developer's word of 2026-12-28: "for this first design attempt, i am gonna give the reins
to you". The context and the goals are the developer's answers of that day, quoted. The designs and the specification
are Claude's proposal. **The developer chose design B on 2026-12-29 and agreed to its seven checks.** The page ends with
the developer's four answers of that day. The same evening the developer ended the use of this project for learning
design, so Claude builds every step whole (`docs/project/decisions.md`, 2026-12-29).

Words used on this page. The last three are the terms of this task, each tied to an answer the developer gave on
2026-12-28:

- **Block:** one box of the block diagram that has code of its own: a controller, the estimator, the simulated plant.
- **The form:** the list of settings that the Lab's "New run" page and the command `furuta run simulation` take. It is
  the class `Config` in `bench.py`, and it holds 80 settings.
- **Declaration:** the one line of the form that states a setting: its name, its value, its label, its unit, its
  allowed interval, and the condition under which it applies.
- **Configuration:** the settings of one closed-loop simulation, all together: what the form holds.
- **Single source of truth:** one place states a fact, and every other place reads it from that place. The developer
  counted four places that state the name of one NMPC setting. None of the four is the source of the other three.
- **Validation:** refusing a value before it is used. The developer's answer "It runs with config's value" describes a
  value that is used with no validation.

## Context

**What hurts.** The name of one NMPC setting is typed in four places besides the line that uses it. For the prediction
horizon:

| Place | What is typed there |
|---|---|
| `config.py`, the dict `NMPC` | `horizon=0.5`, and the reason for 0.5 in a comment block above the dict |
| `bench.py` line 132, the form | `nmpc_horizon = _number(c.NMPC["horizon"], "NMPC", "Prediction horizon", "s", ...)` |
| `bench.py` line 284, the mapping | `horizon=cfg.nmpc_horizon` |
| `ocp.py` line 23, the arguments of `problem` | `def problem(*, period, substeps, horizon, ...)` |
| `ocp.py` line 66, the use | `n = round(horizon / period)` |

**What a change costs.** The form came with pull request #17. Of the 13 later pull requests that changed a Python file
of the root, eight added NMPC settings to the form: #19, #21, #27, #28, #29, #30, #31 and #38. Each of the eight
changed `config.py`, `bench.py` and `control.py` together. Pull request #27 added two entries of the weighting
matrices, and it changed those three files and two documents. In the term of task 1 this is coupling: one new setting
forces a change in three modules.

**What can go wrong without a word.** A setting that is added to the form and forgotten in the mapping is accepted on
the form, and the closed-loop simulation then uses the value of `config.py`. The developer named this outcome. No test
checks, for a setting of the NMPC or of the EKF, that a value typed on the form reaches its block.

**The same shape elsewhere.** The EKF's 12 settings reach `estimator.ekf` as five of its nine arguments: three lists
that are read by position and two dicts that are read by key (`bench.py` line 300). The three settings of the energy
swing-up reach `control.swing_up` by position (`bench.py` line 281). The six PID gains and the 15 model parameters of
the simulated plant on the form do not have this shape: one rule over a list of names carries each of the two groups
(`bench.py` lines 228 and 275), and a forgotten one raises an error.

## Goals and non-goals

**Goals.** The developer ticked these four on 2026-12-28, each with the check that was offered with it:

| Goal | As it was ticked | The check offered with it |
|---|---|---|
| 1. Typed once | "A new NMPC setting is typed in one place, besides the line that uses it." | "add a setting and count the places" |
| 2. Never silent | "A value typed in the form reaches the OCP, or the run stops with an error that names the setting." | "a test on code broken on purpose" |
| 3. No number moves | "Every run gives the same numbers before and after the change." | "the same runs made before and after, compared" |
| 4. The form stays the same | "The Lab's "New run" form keeps its fields, labels, groups, units and defaults." | "the list of fields before and after, compared" |

**What the developer allowed.** After "A better design might mean to remove old code", the developer ticked all four of
these, the same day:

1. The fields of the form may be renamed or regrouped.
2. The NMPC's values may leave `config.py`. This changes the rule that `config.py` is the home of every setting.
3. "NMPC settings you no longer use may be deleted with their code in ocp.py. I first list every setting with what uses
   it, and you say which go."
4. A closed-loop simulation at the default settings need not give the same values after the change as before.

The design proposed below uses the second of these and no other. It keeps goals 3 and 4 whole, because each of them is
also a proof: when no value and no field of the form moves, a difference after the change has one possible cause.
The third was the developer's to use first, and on 2026-12-29 the developer struck nothing. The list is in
`docs/project/redesign-plan.md`, under "What could go".

**Non-goals.**

- The developer's own pick: "The 18 places where the bench asks which controller it has (issue #39) are not touched;
  they are task 4." Today nine lines of `bench.py` compare the controller's name.
- Four more candidates were offered, and the developer answered "not sure" to each. Claude's proposal for each:

  | Candidate | Proposal | Why |
  |---|---|---|
  | The EKF's settings | in the task, as a step of their own (2.3) | issue #41 names them with the NMPC's |
  | Renaming settings | left out | the proposed design renames nothing |
  | Degrees said once | in, for the settings that a block is handed | it follows from the design at no cost; the other conversions of `bench.py` stay |
  | The PID's and the simulated plant's settings | left out | they travel by a rule today, so no place is gained |

- Proposed by Claude: the solvers' own options stay off the form; the estimate still reaches the NMPC by position
  (issue #40, task 3); the reference, the disturbance and the open-loop input keep their builders (issue #42, task 5).

## The designs compared

![One setting followed through today's code and through the two designs](02-the-nmpc-settings.drawio.svg)

Each column follows the prediction horizon from the place where its value is stated to the line that uses it. A box
with an orange border types the setting's name.

**Design A: each block declares its own settings.** The NMPC's file holds a class `Settings` with one declaration per
setting. The form holds that class whole, as a RunLab part: RunLab's way to put a class of settings into a form, where
the setting `horizon` of the part `nmpc` is then named `nmpc.horizon`. The bench hands the part to the NMPC as one
object, and the OCP reads `s.horizon`.

**Design B: the form declares every setting.** `bench.Config` stays one flat class. Each declaration takes its value
directly, with the reason for the value as a comment above it, and the dict `NMPC` of `config.py` goes. One new
function, `settings(cfg, "NMPC")`, hands the NMPC the settings of its group of the form as one object. The OCP reads
`s.nmpc_horizon`. No name on the form changes.

In both designs the mapping and the 27 arguments go, and the single source of truth of a setting is its declaration.
The designs differ in which module holds that declaration. In design A the NMPC's file knows everything about the
NMPC, and the form is put together from the blocks. In design B the form knows every setting of every block, and a
block knows only how to use the settings it is handed.

Design B came from a second designer: an agent that Claude started, told that a class of settings per block was the
obvious redesign, and asked for the least design that meets the goals. Its proposal covers the whole codebase and ends
with the strongest case against itself. It is in the study `studies/redesign-2026-12-29/`, as `second-design.md`.

Both designs were built on a copy outside the repository. What each costs:

| | Today | Design A | Design B |
|---|---|---|---|
| A new NMPC setting: places that type its name, besides its use | 4 | 1 | 1 |
| The files that this change edits | `config.py`, `bench.py`, `ocp.py` | `nmpc.py` | `bench.py`, `nmpc.py` |
| The settings of a new controller are declared in | `config.py` and `bench.py` | the controller's file | `bench.py` |
| The rest of a new controller: its choice, its condition, the lines that build it, its numbers and charts | `bench.py` | `bench.py` | `bench.py` |
| Names on the form | | all 27 change: `nmpc_horizon` becomes `nmpc.horizon` | none changes |
| Headings and order of the form | | five headings for one; three settings move | the same |
| "Predict with the estimated disturbance" while the EKF estimates none | greyed out on the form | refused when the simulation is built | greyed out on the form |
| An NMPC setting typed while another controller is chosen | refused, naming the setting | refused, naming the part | refused, naming the setting |
| The 62 saved simulations | | rewritten by a script | stay as they are |
| The proof that no value moved | | saved simulations are repeated after a script of Claude's has renamed their settings | saved simulations are repeated as they are |
| A setting in degrees reaches the block | converted by hand in the bench | in degrees | in radians, converted in one place |
| A test or a script that builds an OCP takes its settings from | the dict of `config.py` | the NMPC's own class | the form, so it imports `bench.py` |
| New to learn | | RunLab parts; one new file, `form.py` | one function of 11 lines |
| Lines of the Python files of the root (2145 today) | | 2147, in 12 files | 2138, in 10 files |

Four more designs were looked at and dropped:

- **The classes of design A, written in `config.py`.** This design needs the renaming of design A, and a setting is
  declared in another file than the one that uses it, as in design B. It has the costs of both designs.
- **The mapping derived by a rule,** as the simulated plant's is today. It removes one of the four places. The
  developer read this sketch on 2026-12-28: "I feel like you are defending the code".
- **Data classes or Pydantic models, and a form generated from them.** These are the tools that the task names. The
  form's class is RunLab's `Settings`, which is already this project's data class with validation. A second class
  beside it states each setting twice, or it needs new code that turns one into the other. Whether the developer
  wants to try one of the two tools here is the developer's call.
- **The form put together by inheritance from the blocks' classes,** with today's flat names. A script tried it on
  RunLab 1.31.0. The form works, and so does the condition between the NMPC and the EKF. The block's class cannot be
  built without the form, because its condition names the form's setting `controller`, and the order of the form
  turns around.

## The choice

**Design B now.** The second half of design A, which moves the declarations into the blocks, is decided when the
controllers get files of their own (issue #39), on that design's page. Claude proposed this, and the developer chose it on 2026-12-29: "B
now".

Why:

1. **On the count the two designs tie:** one place each. Design A edits one file where design B edits two.
2. **Design B meets the four goals as they were ticked, and uses one permission.** Design A also uses the first
   permission, and it loses one thing that no permission covers: the form no longer greys out "Predict with the
   estimated disturbance".
3. **Design B is the first half of design A.** In both designs the mapping goes and the NMPC takes one object. Going
   on from B to A later moves 27 declarations and renames them, and nothing done for B is undone.
4. **The developer's own rules point to it:** "Simple first", and "When in doubt, pick the simpler option". The
   pendulum's rule is "no abstraction for a feature that does not exist yet". What design A adds serves a controller's
   file that does not exist yet.
5. **Most of what design A costs comes from three limits of RunLab 1.31.0:** a setting of a part gets a new name, a
   condition cannot reach across a part, and a refusal names the part. RunLab is the developer's own library, and the
   three are listed in the plan to report to it.

What design B gives up:

- **`bench.py` stays the module that every change of a setting edits.** It is already the file that changes most
  often: 12 of the 14 pull requests since #17 changed it. It also becomes the home of the reasons for the NMPC's
  values, and it grows from 552 lines to 585.
- **A test or a script that builds an OCP imports the bench,** because the values now live in the form. Of the 83
  study scripts (in `studies/` since 2027-01-01), 31 build from the dict of `config.py` today. They are dated
  records, and they stop working in either design.
- **A group is found by its name as text,** in `settings(cfg, "NMPC")`. A group that does not exist is refused. A
  setting declared under a wrong group is missing from the object, and the first line that reads it stops with an
  error that names it.
- **The object that a block is handed has no declared fields.** Check 5 below covers a setting that is declared and
  never read. Python's own error covers a setting that is read and not declared.
- **The letter of two rules changes:** the row "Every parameter and setting, with its source: `config.py`" of
  `CLAUDE.md`'s table, and the developer's "Every tunable lives in one config module". Design A changes them too. A
  new row is proposed in step 2.2.
- **Nothing is learnt about data classes or Pydantic,** the tools that the task names.

What would make the second half of design A worth its cost: one file per controller (issue #39), so that a controller's
settings would otherwise sit in another file than its code; or a script that needs a block's settings and must not
import the bench; or RunLab without the three limits.

## The specification

Task 2 goes in three steps, each one pull request, and all three are specified here. Step 2.3 was specified on
2026-12-31, after step 2.2 was built. The developer agreed to it the same day, and it was built then.

### Step 2.1: the NMPC in one file

A pure move. It is the developer's idea of 2026-12-28: "the ocp should be part of the nmpc file i think not separate".

- **Moves:** the file `ocp.py` is renamed `nmpc.py`. The function `control.nmpc` (lines 96 to 148 of `control.py`)
  moves into it as `nmpc.controller`.
- **Does not change:** any list of arguments, any line of mathematics, any name on the form, any value of
  `config.py`. The ten files stay ten. The solvers stay in the NMPC's file, because nothing else uses them.
- **Also edited:** three lines of `bench.py`; the imports of `control.py`; the names in `tests/test_nmpc.py`; the list
  `py-modules` in `pyproject.toml`, and `uv sync` once after it; lines 104 and 105 of the README; lines 477, 478, 587 and 607
  of `docs/math.md`; the comments that name the old file in `config.py` (lines 123, 151) and `estimator.py` (line 41).
  The decision of 2026-12-26 in `docs/project/decisions.md` names `ocp.py`; it is history and stays as written.

### Step 2.2: the form is the one home of an NMPC setting

- **The 27 declarations `nmpc_*` of `bench.Config`** each take the value that the dict `NMPC` holds today, typed in
  the declaration. Nothing else of a declaration changes: not its name, label, unit, group, description, allowed
  interval or condition, and not its place in the form.
- **The reasons** move from the comment block of `config.py` (lines 123 to 150) to a comment above each declaration.
  A source "[n]" still points to the References of `docs/math.md`.
- **`config.py`:** the dict `NMPC` goes. The solvers' own options stay there, as `NMPC_OPTIONS`, with their reasons
  (lines 151 to 159).
- **`bench.settings(cfg, group)`, new.** It returns one object with one attribute per setting of the form's group
  `group`, named as on the form. A setting declared in `deg` or `deg/s` arrives in rad or rad/s. A setting that may
  be left empty, and is, arrives as `None`. A group that holds no setting is refused, with an error that names it.
- **The NMPC's interface:**

  ```
  nmpc.problem(s, *, friction_arm, friction_pend, length=False, push_tau=None)
  nmpc.controller(s, *, dt, friction_arm, friction_pend, reference=lambda t: 0.0, options=c.NMPC_OPTIONS,
                  length=False, push_tau=None)
  nmpc.limits(s)
  ```

  | Argument | What it is |
  |---|---|
  | `s` | the object of `bench.settings(cfg, "NMPC")`; the OCP reads `s.nmpc_horizon`, `s.nmpc_period` and so on |
  | `friction_arm`, `friction_pend` | the friction of the system model, as today |
  | `dt` | the sampling time of the loop |
  | `reference` | the reference of the arm's angle θ_1 as a function of time |
  | `options` | the solvers' own options |
  | `length` | whether the EKF estimates the factor on the pendulum's length |
  | `push_tau` | the time constant of the estimated disturbance; `None` unless the EKF estimates a disturbance |

  `nmpc.limits(s)` returns the constraints on the two angles in radians, as an array of two rows and two columns:
  the first row the arm's angle θ_1 and the second the pendulum's angle θ_2; the first column the lower end and the
  second the upper end; NaN where there is none.
- **Refusals:**
  - On the form, as today and by RunLab, each naming the setting: an NMPC setting while another controller is chosen;
    "Predict with the estimated disturbance" while the EKF estimates no disturbance.
  - In `nmpc.problem`, new: `s.nmpc_disturbance` on while `push_tau` is `None`. It serves a caller that does not come
    through the form.
  - By Python: a setting that the code reads and the form's group does not hold stops with an error that names it.
  - Today's refusals inside the OCP stay.
- **What the bench reads after the step:** the number `limit_passed` and the lines of the constraints in the two charts
  of the angles read `nmpc.limits(settings(cfg, "NMPC"))`. The chart of the input reads `cfg.nmpc_u_min` and
  `cfg.nmpc_u_max`, as today. The function `_output_limits` goes.
- **The tests:** `tests/test_nmpc.py` builds its settings through the form and `bench.settings`; about 50 of its lines
  change from keys of a dict to attributes. Two tests are new, checks 5 and 6 below.
- **The documents:** lines 51 and 101 of the README; line 478 of `docs/math.md`; the row of `CLAUDE.md`'s table and
  its entry in `docs/project/decisions.md`, which are the developer's. The row proposed: "A setting of the form, with
  its source: its declaration in `bench.py`. A value that the form does not show, with its source: `config.py`."
  The row as built on 2026-12-31 is narrower: "Every parameter and setting, with its source: `config.py`; an NMPC
  setting of the form: its declaration in `bench.py`." The PID's settings, the simulated plant's and the defaults of a
  closed-loop simulation are on the form too, and their values stay in `config.py` (the non-goals above), so the row
  proposed would have named a home that they do not have.
- **Not touched:** `sysid.py`, `tune.py`, `estimator.py`, `run.py`, `model.py`, `viz.py`, and every saved simulation.

### Step 2.3: the form is the one home of an EKF setting

Specified by Claude on 2026-12-31. It is the change of step 2.2 again, for the EKF's 12 settings. No equation of the
EKF changes.

- **The 12 declarations `ekf_*` of `bench.Config`** each take the value that the dict `EKF` holds today, typed in the
  declaration. Two of them stay formulas of the encoders' resolution, as today: the measurement noise R of an angle,
  `c.ENCODER_RESOLUTION**2 / 12`, and the initial standard deviation of an angle, `c.ENCODER_RESOLUTION / 12**0.5`.
  Nothing else of a declaration changes.
- **The reasons** move from the comment block of `config.py` (lines 96 to 122) to a comment above each declaration.
- **`config.py`:** the dict `EKF` keeps the two entries that the form does not show, `friction_arm` and
  `friction_pend`: the friction of the system model, which the EKF, the NMPC and the friction identification read. Its
  other entries go. The dict keeps its name, so the lines that read those two entries stay as they are.
- **The EKF's interface:**

  ```
  estimator.ekf(settings, *, friction_arm, friction_pend, dt, substeps)
  ```

  | Argument | What it is |
  |---|---|
  | `settings` | the object of `bench.settings(cfg, "EKF")`; the EKF reads `settings.ekf_q_arm` and so on |
  | `friction_arm`, `friction_pend` | the friction of the EKF's model, as today |
  | `dt` | the sampling time of the loop |
  | `substeps` | the RK4 steps of the prediction within one sampling time |

  Today's arguments `Q_c`, `R`, `P0_std`, `disturbance` and `length` go. The body reads a name where it read a
  position of a list or a key of a dict:

  | Today | After the step |
  |---|---|
  | `Q_c[0]`, `Q_c[1]` | `ekf_q_arm`, `ekf_q_pendulum` |
  | `R[0]`, `R[1]` | `ekf_r_arm`, `ekf_r_pendulum` |
  | `P0_std`, four numbers | `ekf_std_angle` for the two angles, `ekf_std_rate` for the two angular velocities |
  | `disturbance` given or not, its `tau` and `std` | `ekf_push`, `ekf_push_tau`, `ekf_push_std` |
  | `length` given or not, its `std` and `hold` | `ekf_length`, `ekf_length_std`, `ekf_length_hold` |

  One thing is given up. The EKF took four initial standard deviations, one for each state, and it now takes the
  form's two. No caller gave it four different ones. `ekf_length_hold` arrives in radians: `bench.settings` converts
  a setting that is declared in `deg`, as it does for the NMPC's constraints on the angles.

  One name differs from the specification as agreed, which called the object `s`, as `nmpc.py` does. In the EKF's file
  `s` is the factor on the pendulum's length, as on the maths page, so the object is called `settings` there. It was
  changed at the build, on 2026-12-31.
- **The bench:** `_estimator` becomes one call, `estimator.ekf(settings(cfg, "EKF"), ...)`. The bench goes on reading
  `cfg.ekf_push`, `cfg.ekf_push_tau` and `cfg.ekf_length` itself, to tell the NMPC what the EKF estimates and to keep
  those estimates in the record, as today.
- **The friction identification, `sysid.py`:** its negative log-likelihood runs the EKF with a process noise of its
  own, `config.LIKELIHOOD["Q_c"]`, and with the EKF's other values, which it reads from the dict `EKF` today. After the
  step it asks the form for them: `bench.settings(bench.Config(sees="EKF", ekf_q_arm=Q, ekf_q_pendulum=Q), "EKF")`.
  Measured on 2026-12-31, on the code of step 2.2: that object holds the very numbers which the friction
  identification reads today.
  So `sysid.py` imports `bench`. On the map of the ten files this is a new arrow, and `bench.py` is no longer a file
  that no other file needs. It is the cost that "What design B gives up" names: a script that builds a block imports
  the bench. The other way leaves the arrow out and types the measurement noise and the initial standard deviations a
  second time, in `sysid.py` or in `config.py`, which goal 1 rules out. The map page of task 1 is a record of
  2026-12-28 and is not drawn again.
- **Refusals:** none is new. The four settings behind the EKF's two switches are read by the EKF itself, and only
  while their switch is on; on the form they are greyed out and refused otherwise, as today.
- **The tests:** one is new, check 5 of this step, below.
- **The documents:** the README where it says what `config.py` and `bench.py` hold; lines 294, 356 and 364 of
  `docs/math.md`, which name `config.EKF`; the row of `CLAUDE.md`'s table, which then reads "an NMPC or EKF setting of
  the form"; the entry of 2026-12-31 in `docs/project/decisions.md`, which this step completes; the comments of
  `config.py` and of `sysid.py` that name the dict's entries.
- **Not touched:** `nmpc.py`, `control.py`, `run.py`, `model.py`, `viz.py`, `tune.py`, and every saved simulation.

### The checks

Proposed by Claude. The developer agreed to checks 1 to 7 on 2026-12-29: "All seven". Check 8 is the pendulum's own
rule.

1. **`uv run pytest` passes.** Among its tests, `test_the_ocp_is_the_one_of_the_maths_page` writes the OCP out with
   numpy from the maths page and compares, so an NMPC setting that reaches the wrong term of the OCP fails there.
2. **The list of the form's settings is the same before and after.** This is the developer's own check of goal 4. A
   script of 12 lines writes what RunLab reads of the form to a file: for each setting its name, value, label, unit,
   group, description, allowed interval, choices and condition. The file made on main and the file made after the
   step must be equal byte for byte.
3. **Twelve comparison simulations give the same values before and after.** They are made on main before the step.
   After the step RunLab repeats each one from the settings in its own file and compares every series that the file
   keeps, and the settings, to one part in 10⁹ (`furuta run simulation --refly`). This check does not depend on
   Claude's code: the files were made by the code before the change, nothing rewrites them, and the comparison is
   RunLab's.
4. **No solver is compiled anew.** A compiled solver's file is named from the text of its generated C program. The
   folder `/tmp/furuta_nmpc` holds the same files after check 3 as before it.
5. **Every setting of the NMPC's group is read,** a new test, in words: the OCP and the controller are built from
   settings in which every switch is on, through an object that notes each setting that is read. The test fails,
   naming the setting, when one is declared and never read.
6. **The new refusal refuses,** a new test, in words: `nmpc.problem` with `nmpc_disturbance` on and no time constant
   must raise an error.
7. **The count,** the check of goal 1, made by Claude on a copy outside the repository. It was agreed as the developer's
   own check by hand, and it is Claude's since the developer's decision of 2026-12-29 in the evening. In `bench.py` one
   declaration is added, `nmpc_q_new`, after `nmpc_r_change`. Then `uv run pytest` must fail in check 5, naming
   `nmpc_q_new`. In `nmpc.py` its term is added to `_stage_cost`. Then `uv run furuta run simulation --set
   controller=NMPC --set nmpc_q_new=5` must run. The places edited are counted: one, besides the use.
8. **Each new check fails once on code broken on purpose,** and Claude shows it.

What check 3 sees, and what it does not:

- Every one of the 80 settings holds another value than its default in at least one of the twelve. This is necessary
  and not enough: a setting is seen only if the simulation responds to it. In the developer's terms, an input that is
  switched on excites nothing while the output does not respond.
- Three kinds of setting are known not to act in the twelve. "Length factor held within" is changed in one
  simulation, in which the pendulum stays within 10° of the unstable equilibrium. "PID hands back beyond" is changed
  in one, in which the PID never hands back. The constraints on the pendulum's angle θ_2 are set in two, and they are
  never active.
- For the NMPC's 27 settings, the test of check 1 covers each term of the OCP on its own, so step 2.2 does not rest on
  the twelve alone. Step 2.3 has no such test, and it needs a comparison simulation in which the pendulum leaves the
  20° around the unstable equilibrium.
- A wrong default of an NMPC setting is seen. RunLab repeats a setting that does not apply at its default, so the five
  simulations of the other controllers report it.
- The key numbers and the charts of a file are not compared.
- One of the twelve ends early on main, and it is kept for that. With hard constraints of ±60° on the arm's angle θ_1
  the solver reports an infeasible OCP at t = 0.300 s, and the simulation ends there with two failed checks. After a
  step it must end at the same sampling instant with the same values.
- Check 4 knows a compiled solver by the name of its file, and the folder keeps the files that earlier breaks made on
  purpose left there. A generated C program that is equal to one of those compiles no new file, and check 4 does not
  tell it from main's. Seen on 2026-12-31: the tests with a default typed as 160 for 1600 compiled no solver, and
  loaded the eight that the same break had left on 2026-12-29. For step 2.2 the comparison was therefore made directly
  as well: the seven comparison simulations with the NMPC load the same five files on main's code and on the code after
  the step. A hard constraint on an angle does not change the generated C program: three of the seven differ only in
  such constraints and load one file. The test of check 1 sees those constraints, and check 3 sees the one on the arm's
  angle θ_1 that is active in one of the twelve; check 4 sees none.

### What the prototype showed

Claude built steps 2.1 and 2.2 on a copy outside the repository on 2026-12-29, from main at `5aba62f`, with RunLab
1.31.0. The copy is kept as two patches in the study `studies/redesign-2026-12-29/`, with the scripts of the checks.

| Check | After step 2.1 | After step 2.2 |
|---|---|---|
| 1. The tests | 26 passed | 28 passed, the tests of checks 5 and 6 among them |
| 2. The list of the form's settings | equal to main's, byte for byte | equal to main's, byte for byte |
| 3. The twelve, repeated as they are | every value the same | every value the same |
| 4. Compiled solvers | no new file | no new file |
| Lines of the ten files | 2145, as on main | 2138 |

In the seven of the twelve that use the NMPC, the two numbers of CPU time differ, as they do between any two
simulations.

Four breaks made on purpose, each on a copy of step 2.2:

| The break | What caught it |
|---|---|
| A setting declared on the form and never read | check 5 failed and named the setting |
| A setting read under a wrong name | check 1 failed: Python's error names it and offers the right name |
| A default typed as 160 for 1600 | check 2: the two files differ in that line. Check 3: RunLab reports a difference and names the setting, in the five simulations of other controllers. Check 4: eight new files. Check 1 passed. |
| The new refusal removed | check 6 failed |

Not checked: the Lab's page was not opened on the copy of design B; the charts of a repeated simulation were not
looked at; `sysid.py` and `tune.py` were not run; step 2.3 was not built; the suite of the repository itself was not
run, since none of its code changed.

### The checks of step 2.3

Proposed by Claude on 2026-12-31, and agreed to by the developer the same day: "Agreed, build it now". They are the
eight above, changed where the EKF differs from the NMPC.

1. **`uv run pytest` passes,** as above. No test compares the EKF with the maths page, as one does for the OCP. For
   the EKF this check sees only that it is built and that it runs, in the two short closed-loop simulations of the
   bench's tests.
2. **The list of the form's settings is the same before and after,** as above.
3. **Thirteen comparison simulations give the same values before and after:** the twelve and a new one,
   `swing-ekf-all`. Its conditions: the energy swing-up + PID sees the EKF's estimate and starts at the stable
   equilibrium; 3 s; the pendulum of the simulated plant is 8.5 % longer than in the system model; a disturbance of
   4 mN m at 2 s; all 12 settings of the EKF hold other values than their defaults, and two settings of the same kind
   hold two different values; "Length factor held within" is 35°.
   Measured on the code before the step (`f64ae0f`, 2026-12-31): the pendulum is outside those 35° for a fifth of the
   3 s and within 20° of the unstable equilibrium for most of the rest; it is stabilized from 1.68 s on; the estimate
   of the factor on the pendulum's length ends at 1.086, where the simulated plant has 1.085. Each of the 12 settings
   acts in it: with any one of them back at its default, the estimated state moves by more than 0.7 rad or rad/s
   somewhere in the 3 s. The comparison resolves one part in 10⁹.
   The 21 closed-loop simulations of 2026-12-31 are repeated as well: the NMPC with the EKF and its length factor,
   8 s each.
4. **Compiled solvers, compared directly:** the seven comparison simulations with the NMPC load the same files before
   and after. Counting the files of the folder is not enough, as step 2.2 found. The EKF has no compiled solver.
5. **Every setting of the EKF's group is read,** a new test, in words: the EKF is built with both of its switches on,
   through an object that notes each setting that is read. The test fails, naming the setting, when one is declared
   and never read.
6. **The friction identification's EKF is the same,** in place of check 6 above, since no refusal is new. A script
   makes a record of 20 s as the friction identification makes its own, and prints the negative log-likelihood at
   three pairs of the arm's viscous and Coulomb friction. The three numbers before and after must agree to one part in
   10⁹. Measured before the step: made twice, they are equal to the last digit.
7. **The count,** on a copy outside the repository. In `bench.py` one declaration is added, `ekf_length_start`: the
   factor on the pendulum's length at the start, today the number 1 in the estimator. Then `uv run pytest` must fail in
   check 5, naming it. In `estimator.py` its use is added. Then a closed-loop simulation with `ekf_length_start=1.1`
   must run and keep an estimate of the factor that starts at 1.1. The places edited are counted: one, besides the use.
8. **Each check fails once on code broken on purpose:**

| The break | What must catch it |
|---|---|
| A setting declared in the EKF's group and never read | check 5, naming the setting |
| A setting read under a wrong name | check 1: Python's error, in the bench's test that simulates with the EKF |
| The process noise of the two joints swapped in the EKF | check 3, in `swing-ekf-all` and in `pid-ekf-plant`; check 1 does not see it |
| "Length factor held within" taken in degrees for radians | check 3 |
| A default typed wrong | check 2, and check 3 in the simulations in which the setting does not apply |
| The friction identification's EKF built with the form's process noise | check 6 |

What these checks do not see:

- No test compares the EKF with the maths page. That each of the 12 settings reaches its place in the EKF is proved
  by check 3 alone. Such a test is a step of its own, after this one: the developer agreed to it on 2026-12-31, "Yes,
  after step 2.3", with its specification first.
- The friction identification's whole likelihood surface, 49 pairs on a record of 300 s, is not made again. Check 6
  covers three pairs on 20 s.

## Decided by the developer

On 2026-12-29, each as the answer to a question that Claude put:

1. **The design:** "B now". Design B is built. The second half of design A is decided with issue #39.
2. **What is struck first:** "Strike nothing". All 27 NMPC settings move as they are.
3. **The piece written by hand:** "bench.settings and its test". Withdrawn by the fifth answer.
4. **The checks:** "All seven". Checks 1 to 7 are added as proposed.
5. **Who builds, the same evening:** "This project is not a testing ground for me to learn code system design." Asked
   about the rest of issue #41, the developer chose that Claude builds each step whole, when asked. No piece is written
   by hand, and check 7 is made by Claude on a copy outside the repository (`docs/project/decisions.md`, 2026-12-29).

On 2026-12-31, each as the answer to a question that Claude put:

6. **The specification of step 2.3 and its checks:** "Agreed, build it now".
7. **A test that compares the EKF with the maths page,** as one does for the NMPC's OCP: "Yes, after step 2.3". It is
   a pull request of its own, with its specification first: what is compared, and to what tolerance.
8. **A test that `bench.settings` refuses a group which the form does not have,** shown by hand only until now: "Yes,
   with the EKF test". It goes into that pull request.

Three things keep a default, which holds unless the developer says otherwise:

- The twelve comparison simulations are made anew on main before each step. `status.md` holds a wider question open,
  "A safety net of frozen runs before the first redesign", and this default does not settle it.
- The row of `CLAUDE.md`'s table changes in step 2.2, with its entry in `docs/project/decisions.md`.
- Step 2.3 follows step 2.2, and its specification is written on this page first.
