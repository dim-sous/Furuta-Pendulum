# Design "delete_first": one declaration per setting, read by the form's own names; two controllers, the same ten files, one new helper

*How to read this page.* `file:line` refers to main at `5aba62f`. "FACTS n" is fact n of the lead's `spikes/FACTS.md`
(measured there by small experiments; I did not repeat them). "The form" is the list of settings that RunLab 1.31.0 (the
developer's library) shows on its "New run" page and accepts as `--set name=value`; the class `bench.Config`
(bench.py:79-232) declares it. A "group" is the heading a setting sits under on the form. A "place" is one separate spot
to edit: one line or a few adjacent lines. Every count says how it was made (lines read, or the `grep` named). I ran
nothing: no test, no simulation, no CasADi code. Where a claim needs a run it says "not checked". Line counts of the
target are estimates. Code names are kept as they are in the code (`tap_size`, `sees="truth"`); in the prose a "run" is a
closed-loop simulation, the "tap" is the disturbance, the "cap" is the torque limit.

## 1. The idea

1. The change that this project has paid for most often is one more NMPC setting on the form: 7 of 27 code pull requests
   in three days (history.md), 8 places for one setting (duplication.md D1), and its cause is one expression,
   bench.py:283-294, which copies 20 names by hand on top of a dict of defaults that fills in, silently, any name the
   copy forgot.
2. So the declaration of a setting on the form becomes its only home: default, unit, range, text and reason in one
   place; `config.py` keeps only what the form does not own.
3. A block (a controller, the estimator) is handed the settings of its group of the form as one object, under the form's
   own names and with angles already in radians: `s = settings(cfg, "NMPC")`, and the line that uses a setting reads
   `s.nmpc_q_arm_rate`.
4. No name of a kept setting changes, so the 62 saved simulations, the tests, the conditions written in `FINDINGS.md`
   and the proof by re-flight (FACTS 12, 17) stay valid, and a condition between two blocks can stay a gate of the form.
5. Before any structure is added, structure is deleted: the open-loop input and "PID" alone leave the form (no saved
   simulation uses either, and the developer's own list of four controllers has neither), and with them go one signal
   builder, five gates and the question "is this a feedback controller".
6. Two controllers are left, each in its own file once the NMPC's 53-line function joins its OCP; they are chosen by one
   if-chain that ends in an error, not by a list.
7. The estimate stays a vector with its covariance matrix; the estimator states the names of its entries once, and the
   NMPC asks for an estimated quantity by name.
8. Refused, each with the event that would call for it: a settings class per block, a list of controllers, an object for
   the simulated plant, a split of `bench.py`, a record made of named logs.
9. Not fixed, and said so in section 9: a new controller still costs about seven places, six of them in `bench.py`, and
   a limit of the simulated plant (#35) about eleven.
10. The target is the same ten files (one renamed), about 60 lines fewer, and one new helper of ten lines.

## 2. Files of the target

| File | Lines, estimated (today) | The one thing it knows | Imports |
|---|---|---|---|
| `config.py` | 125 (213) | Every value the form does not own: gravity, the nominal plant and its friction (datasheet), the device's constants (sampling time, encoder, torque limit), results pasted from the scripts (identified friction, tuned gains), the solvers' options, the scripts' own settings | numpy |
| `model.py` | 139 (130) | The physics: kinematics, energies, equations of motion, the friction law, one RK4 step; the names of the state; the model of a fading disturbance | casadi, numpy, config |
| `run.py` | 83 (83) | The closed loop over time (simulated plant, encoder, estimator, controller) and its two checks (energy, consistency) | numpy, scipy.stats, config, model |
| `estimator.py` | 99 (97) | The EKF, and the names of what it estimates | casadi, numpy, model |
| `control.py` | 88 (148) | The controller written by hand: the PID law (shared with the tuner) and the energy swing-up that hands over to it | casadi, numpy, config, model |
| `nmpc.py` | 476 (`ocp.py` 421 + 53 of `control.py`) | The NMPC: its OCP, its solvers, its controller | casadi, numpy, scipy.linalg, config, model, and the standard library as `ocp.py` today |
| `bench.py` | 575 (552) | What RunLab needs: the form (the only home of each setting of the form), how the blocks are put together for one closed-loop simulation, what is saved, measured and drawn. The only root file that imports RunLab (today too: `grep -n runlab *.py`) | runlab, param, numpy, config, model, control, estimator, nmpc, run, viz |
| `viz.py` | 221 (221) | The drawings RunLab does not make: the 3D scene, the two figures of the identification | matplotlib, numpy, config, model |
| `sysid.py` | 192 (193) | Friction identification | numpy, config, bench, estimator, model, run, viz |
| `tune.py` | 87 (87) | PID tuning | casadi, numpy, config, control, model, run |

Total about 2085 lines against 2145 (`wc -l` today). The gain is not in lines; it is in places per change (section 9).

One line per file of today:

- `config.py`: kept, shrunk. `RUN`, `REFERENCE`, `TORQUE`, `TAP`, `SWING_UP` go (each has one reader, the form's default:
  `grep -n "c\.RUN\b"` and the like give only bench.py:80-124). `NMPC` becomes `NMPC_OPTIONS`; `EKF` becomes
  `MODEL_FRICTION`. The rest stays.
- `model.py`: kept; gains `STATES` and two one-line functions (section 5).
- `run.py`: kept, unchanged.
- `estimator.py`: kept; `ekf` takes the group's settings and states `names`.
- `control.py`: kept; loses `nmpc` (moved) and `open_loop` (deleted).
- `ocp.py`: renamed `nmpc.py`, and `control.nmpc` (control.py:96-148) merged into it.
- `bench.py`: kept in one file, with its three jobs.
- `viz.py`, `tune.py`: kept, unchanged.
- `sysid.py`: kept; three call sites change (section 11, increments 4 and 6).
- New files: none. Deleted files: none. `pyproject.toml:26` changes one name (`ocp` to `nmpc`), README.md:101-110 two rows.

The whole design, to redraw from memory:

```
 the form: bench.Config, one declaration per setting
      |   settings(cfg, group): the group's values under the form's names, angles in rad
      v
 reference(t) --> [ controller: swing-up + PID | NMPC ] --u--> [ simulated plant ] --x--> encoder --y--> [ EKF ]
                         ^                                        ^ disturbance(t)                         |
                         +----------------- x_hat, P, and the names of x_hat's entries -------------------+
 run.simulate turns this loop.  bench.run builds the blocks, cuts, checks and measures.  bench.Record keeps and draws.
```

Five sentences: (1) a setting is declared once, on the form; (2) a block reads the settings of its group by the form's
names; (3) a controller is a function `u = controller(t, x)`, the estimator a function
`(x_hat, P, nis, log_p) = estimate(y, u_prev)` that says what `x_hat` holds; (4) `run.simulate` turns the loop and knows
no block by name; (5) `bench.py` is the only file that knows RunLab, so it alone knows the form, the record and the charts.

## 3. Interfaces

Every value that crosses, with its shape and unit:

| Value | Shape | Unit and meaning |
|---|---|---|
| `x` | (4,) | rad, rad, rad/s, rad/s: arm angle, pendulum angle (0 hanging down), their angular velocities; the order is `model.STATES` |
| `u` | scalar | N m: the torque asked of the motor, held over one sampling time `dt` |
| `d` | scalar | N m: the disturbance torque on the pendulum's joint, held over `dt` |
| `y` | (2,) | rad: the two encoder readings, multiples of 2 pi / 2048 (run.py:10-12) |
| `x_hat` | (m,), m = 4, 5 or 6 | the estimate, in the order of `names`: the four states, then "disturbance" [N m] and "length" [-] if estimated |
| `P` | (m, m) | the covariance of `x_hat`, same order |
| `nis`, `log_p` | scalars | the normalised innovation squared [-]; the log-density of the reading (estimator.py:34-36) |
| `names` | tuple of str | the names of the entries of the `x` that a controller is given |
| `reference(t)` | function | s to rad: the arm angle to hold |
| `s` | `types.SimpleNamespace` | one group of the form: `s.<name of the form>`; angles in rad, an empty setting `None` |
| `log` | dict of str to list of float | per OCP, the values a controller reports, by the record's field names |
| `failures` | list of str | messages of what a controller could not do |

```python
# bench.py -- the only new helper
def settings(cfg, group):
    """The settings of one group of the form as the code reads them: SimpleNamespace(name=value) under the form's own
    names. One declared in "deg" or "deg/s" arrives in rad or rad/s; an empty one is None."""

def run(cfg):                                   # unchanged: the settings of one simulation -> Record

# model.py -- added
STATES = ("theta", "alpha", "theta_rate", "alpha_rate")          # the order of x everywhere
def fading(d, tau):    """Rate of change [N m/s] of a disturbance d [N m] that fades with time constant tau [s]."""
def faded(t, tau):     """Its solution: the fraction of d left after t [s]."""

# run.py -- unchanged (run.py:10, 15-16, 52, 67)
def encoder(x)                                                     # (4,) -> y (2,)
def simulate(x0, t_end, controller, with_friction, dt, substeps, disturbance=lambda t: 0.0, estimate=None,
             friction_arm=c.FRICTION_ARM, friction_pend=c.FRICTION_PEND, plant=c.PLANT)
    # -> t (n+1,) s; x (n+1, 4); u (n,) N m; motor_work (n+1,) J; friction_loss (n+1,) J; d (n,) N m;
    #    tap_work (n+1,) J; estimates: dict(x_hat (n, m), P (n, m, m), nis (n,)) or None
def energy_checks(x, motor_work, tap_work, friction_loss, plant=c.PLANT)   # -> E (n+1,) J, residual J, messages
def consistency(x, estimates)                                              # -> estimates + error, NEES, bounds

# estimator.py
def ekf(s, friction_arm, friction_pend, dt, substeps):
    """s: the group "EKF" (12 settings). friction_*: dicts(viscous, coulomb, breakaway, w_breakaway) of the model.
    Returns estimate(y, u_prev) -> (x_hat, P, nis, log_p), with estimate.names, the names of x_hat's entries:
    model.STATES, then "disturbance" with s.ekf_push, then "length" with s.ekf_length."""

# control.py
GAINS = (...)                                   # unchanged, control.py:13
pid_step                                        # unchanged CasADi function, control.py:33-41 (tune.py:39 needs it)
def pid(Kp_pendulum, Ki_pendulum, Kd_pendulum, Kp_arm, Ki_arm, Kd_arm, dt, reference=lambda t: 0.0)   # unchanged
def swing_up(s, gains, dt, reference=lambda t: 0.0):
    """s: the group "Swing-up" (swing_k [N m/J], swing_enter, swing_leave [rad]); gains: dict by GAINS."""
# each returns controller(t, x) -> u, with t [s] and x (>= 4,), its first four entries in the order of model.STATES

# nmpc.py
def problem(s, *, friction_arm, friction_pend, length=False, push_tau=None)       # -> the OCP, as ocp.py:182-187
def ipopt(ocp, options); def sqp_step(ocp, options); def rti(ocp, options); SOLVERS   # unchanged
def controller(s, names, dt, reference=lambda t: 0.0, *, options, friction_arm, friction_pend, push_tau=None):
    """s: the group "NMPC" (27 settings). names: what the x it will be given holds. dt [s]: the loop's sampling time.
    options: config.NMPC_OPTIONS. push_tau [s]: the disturbance model's time constant, used with s.nmpc_disturbance.
    Returns controller(t, x) -> u, with controller.failures (list of str) and controller.log (dict name -> list)."""
```

The first four entries of `x` keep their position: it is the state vector's order in every file (model.py:18-22) and a
legitimate shared convention. Names are for what is optional: the extra entries of the estimate.

## 4. Settings

**Where each setting is declared.** In `bench.Config`, once, as today's declaration but with the default typed in it and
its reason as a comment above it. This holds for 54 of the 75 settings that are left: the groups Run 3, Initial state 4,
Reference 2, Disturbance 3, Swing-up 3, NMPC 27, EKF 12 (counted in bench.py:79-199). The other 21 are the group Plant
(15, of which the switch `friction` is already a literal, bench.py:209) and the six PID gains: their values come from
outside the form (the datasheet, config.py:11-26; the tuner, which prints `PID_GAINS` to paste, tune.py:83), other files
read them without the form (`grep` gives control.py:75-77, model.py:62, 67, 85, run.py:16, 52, tune.py:49,
tests/test_model.py:45), and they already cross the form by a loop over their keys, where a forgotten one raises
(bench.py:228, 232, 275). They keep two homes: the value with its source in `config.py`, the field on the form with
`c.PLANT["l_pend"]` as its default. For these 20 the developer's first outcome is not met: the name is typed three
times besides its use (the key, the field, the reference to the key).

**How the form is assembled.** As today: RunLab reads the one flat class `bench.Config` (runlab/record/config.py:308-350)
and puts each setting under the group its declaration names, in declaration order. Nothing is generated.

**How a typed value reaches its block.** By `settings(cfg, group)`, about ten lines: it walks the declarations of the
class (`type(cfg).param.objects(instance=False)`, the call RunLab itself makes at runlab/record/config.py:109) and
returns the values of every setting whose `metadata["group"]` is the group asked for. Every declaration has a group:
RunLab refuses a setting without one (runlab/record/config.py:92-99). There is no mapping to forget and no dict of
defaults behind it, so the silent path of bench.py:283 does not exist. A name that the code reads and the form does not
declare stops the simulation with `AttributeError: ... has no attribute 'nmpc_q_arm_rate'`, which names it. The reader
itself was not run: a five-line experiment (section 12).

**A value the closed-loop simulation would not use.** Three cases. (1) Behind a closed gate (`needs`, RunLab's
condition "this setting applies only when that one holds one of these values"): RunLab refuses it when the `Config` is
built, naming it: "... is set, but ... applies only when ...; the run would ignore it"
(runlab/record/config.py:253-267; FACTS 2, 3). Unchanged. (2) Declared and read by no line: nothing stops at run time.
I propose one check for the gate, not yet agreed by the developer: every name of `bench.Config` occurs in a root file
besides its declaration (about six lines in tests/test_bench.py). (3) The values no gate can guard (issue #43, item 9):
the soft limits on with no limit set (ocp.py:83), the disturbance's time and duration with a size of 0
(bench.py:108-110), the reference's step time with a reference of 0. Unchanged, and said plainly: the last two are a
product with zero; for the first I propose one `ValueError` in `nmpc.problem` that names `nmpc_soft`. RunLab's runner
turns a `ValueError` into a one-line refusal (runlab/runner.py:93-94).

**A setting shown in degrees says so once.** By its declared unit: `"deg"` or `"deg/s"`, already the fourth argument of
`_number` (bench.py:41-46). `settings()` converts every such value with `np.deg2rad`, and nothing else does. Today the
same fact is said four times for one setting: `deg(20)` in config.py:61, `_deg(...)` and `"deg"` in bench.py:121, and
`np.deg2rad(...)` in bench.py:281. The five conversions at bench.py:254, 269, 281, 304, 314 go, and so do the nine calls
of `_deg` on defaults, which serve the 12 settings in degrees (`grep -n "_deg(" bench.py`: lines 74, 88, 89, 91, 92, 94,
121, 123, 198; the tenth, `_deg(c.UPRIGHT)` at 376, is a key number's threshold and stays, so `_deg` stays with one
caller). A chart that shows the form's own unit reads `cfg` directly.

**`config.py` and its long comments.** A reason travels with its value. For a setting of the form it becomes a comment
above the declaration: 28 of the 37 lines of config.py:123-159 (period to preview) move above the NMPC's declarations,
config.py:95-121 above the EKF's, config.py:57-59 above the swing-up's. The nine lines on the solvers' options
(config.py:151-159) stay with `NMPC_OPTIONS`. `config.py` remains because it has readers that have no form: `tune.py`,
`sysid.py`, the models' nominal plant, three test files. Its content is then exactly what the decision "The project moves
onto RunLab" lists as "Not settable from the page: the torque cap, the sample time, IPOPT's options, and what `tune.py`
and `sysid.py` use" (docs/project/decisions.md:245-255), plus the nominal plant and the pasted results. Four texts state
the old rule and change with it: config.py:1-4, bench.py:4 ("Every default comes from config.py"), README.md:51 and 101,
and the row of CLAUDE.md:19 ("Every parameter and setting, with its source | `config.py`"). That row is the one project
rule this design changes. Why: the developer's first outcome cannot hold while a setting of the form has its default in
one file and its declaration in another. What the developer would have to decide (CLAUDE.md:28 makes it a decision): the
new row, for example "A setting of the form, with its source | its declaration in `bench.py`. A value the form does not
show, with its source | `config.py`".

**The 62 saved simulations (FACTS 8).** No name of a kept setting changes, so each file loads and re-flies as today.
The five names that go (`torque_shape`, `torque_size`, `torque_start`, `torque_length`, `torque_frequency`, and nothing
else) are left unread: "an entry the class does not read stays in the file and is left unread"
(runlab/record/__init__.py:819-825, said there of a record's fields; for a config's entries FACTS 8 observed the same),
and no saved simulation has them off their default (usage.md: open-loop 0 of 62). A file whose `controller` is a
removed choice would lose its whole config (runlab_record.md): 0 of 62 (usage.md: "PID" alone 0, open-loop 0). No
default changes its value: the same literal is typed in the declaration, and `furuta settings simulation` (FACTS 13)
printed before and after must be the same text.

**A condition that spans two blocks (FACTS 4, 23).** Twice, and both work because the names stay flat. On the form, as a
gate: `nmpc_disturbance` needs `ekf_push` (bench.py:179-181), as today; with a settings class per block this gate cannot
be written. In the code, where the blocks are put together: `nmpc.controller` is given `names` and raises a `ValueError`
that names `nmpc_disturbance` when "disturbance" is not among them. The two hand-made conditions of bench.py:291 and 293
(`and cfg.sees == "EKF" and cfg.ekf_push`) go.

**Two real settings, as they are today and as they would be.**

```python
# TODAY: nmpc_q_arm_rate, 8 places in 3 files (the name is typed 9 times besides its use)
# config.py:136-137   ... q_pendulum_rate, q_arm_rate: the weights on the squared rates, 0 as in the PID tuner's cost ...
# config.py:172                   q_pendulum_rate=0.0, q_arm_rate=0.0,            # s^2/rad^2, 0: no term
# bench.py:144-145    nmpc_q_arm_rate = _number(c.NMPC["q_arm_rate"], "NMPC", "Weight Q_θ̇, arm rate", "s²/rad²",
#                                               "Times θ̇².", low=0, needs=_NMPC)
# bench.py:286            q_pendulum_rate=cfg.nmpc_q_pendulum_rate, q_arm_rate=cfg.nmpc_q_arm_rate, r=cfg.nmpc_r,
# ocp.py:23           def problem(*, period, ..., q_pendulum_rate, q_arm_rate, r, r_change,
# ocp.py:107              y_stage, W_stage = _stage_cost(period, q_pendulum, q_arm, q_pendulum_rate, q_arm_rate, r, r_change)
# ocp.py:207          def _stage_cost(period, q_pendulum, q_arm, q_pendulum_rate, q_arm_rate, r, r_change):
# ocp.py:216                       (q_arm_rate, x[2]),                              <- the line that uses it

# AFTER: one declaration, one use
# bench.py, in Config:
    # The weights on the squared angular velocities: 0 as in the PID tuner's cost; [27] weighs each 1/500 of the
    # pendulum angle's.
    nmpc_q_arm_rate = _number(0.0, "NMPC", "Weight Q_θ̇, arm rate", "s²/rad²", "Times θ̇².", low=0, needs=_NMPC)
# nmpc.py, in _stage_cost(s):
             (s.nmpc_q_arm_rate, x[2]),                                            # <- the line that uses it
```

```python
# TODAY: swing_enter, 5 places in 3 files; "degrees" is said four times
# config.py:61                        enter=deg(20),                  # rad from upright
# bench.py:121-122    swing_enter = _number(_deg(c.SWING_UP["enter"]), "Swing-up", "PID takes over within", "deg",
#                                           "From upright.", low=0, high=180, needs=_SWING)
# bench.py:281            return control.swing_up(gains, cfg.swing_k, np.deg2rad(cfg.swing_enter), np.deg2rad(...
# control.py:63       def swing_up(gains, k, enter, leave, dt, reference=lambda t: 0.0):
# control.py:84               if error < enter or (balance is not None and error < leave):   <- the line that uses it

# AFTER: one declaration, one use; "degrees" is said once, by the unit
# bench.py, in Config:
    swing_enter = _number(20.0, "Swing-up", "PID takes over within", "deg", "From upright.", low=0, high=180,
                          needs=_SWING)
# control.py, in swing_up(s, gains, dt, reference):
        if error < s.swing_enter or (balance is not None and error < s.swing_leave):        # <- the line that uses it
```

`20.0` is what `_deg(deg(20))` gives today (bench.py:36-38 rounds to nine decimals), and `np.deg2rad(20.0)` is the call
bench.py:281 makes today: the same number reaches control.py:84.

**Why not a settings class per block.** RunLab's "part" is a `Settings` class that another one holds; its settings
appear as `nmpc.horizon`. It would put the NMPC's declarations in the NMPC's file, so that one more setting touches one
root file where this design touches two. I refuse it today for four measured reasons. (1) Every name changes, and an old
file is then misread without a word: `nmpc_horizon: 1.0` loads and the part holds today's default (FACTS 8). The
developer allows old simulations to stop being comparable; a silent misreading is worse than that. (2) A gate cannot
name a setting of another part or of the holder (FACTS 4, 23), so `nmpc_disturbance needs ekf_push` leaves the form and
becomes a refusal at run time only. (3) The proof by re-flight compares only names that the old and the new file share
(FACTS 21), so each increment would first need its reference files translated. (4) The tests (14 names in
tests/test_bench.py, tests_ci.md), the study scripts (`bench.Config(**k)`, usage.md) and the conditions quoted in
`FINDINGS.md` use the flat names. Where this stops being right: the day a second RunLab piece (say "training" beside
"simulation") needs the same block's settings, a part is the tool made for it, and the reader of this design is then
replaced by the part, block by block.

**With a RunLab change.** None is needed. Two would remove reasons (1) to (3): a table of old names to new ones applied
when a file is read, and a gate that may name a setting inside a part. With both, I would declare `class Nmpc(Settings)`
in `nmpc.py` and `class Ekf(Settings)` in `estimator.py`, hold them in `bench.Config`, and pass the part in place of
`settings(cfg, "NMPC")`; everything else in this design stays.

## 5. Controllers and estimators

**What a controller is.** A function `u = controller(t, x)` that remembers what it was built with (a "closure"; Python
writes it as a function defined inside the function that builds it, control.py:55, 81, 124). It may carry two
attributes: `failures` and `log`. This is today's form (control.py:147, read at bench.py:316 and 351); only `solves`, a
list of 4-tuples read by position (control.py:138, bench.py:352), becomes `log`, a dict by name.

**How the choice is made in code.** By one if-chain in `bench._controller`, with two branches and a last line that
raises. Today the NMPC is the unnamed last branch (bench.py:283): a choice added to the form with no branch would
silently simulate the NMPC.

```python
def _controller(cfg, names):
    gains = {name: getattr(cfg, name) for name in control.GAINS}
    if cfg.controller == "swing-up+PID":
        return control.swing_up(settings(cfg, "Swing-up"), gains, c.DT, _reference(cfg))
    if cfg.controller == "NMPC":
        return nmpc.controller(settings(cfg, "NMPC"), names, c.DT, _reference(cfg), options=c.NMPC_OPTIONS,
                               **c.MODEL_FRICTION, push_tau=cfg.ekf_push_tau)
    raise ValueError(f"no controller is built for the choice {cfg.controller!r}")
```

No list of controllers (a "registry": a table from a name to the thing that builds it). What breaks today without one
is the scattering that issue #39 counted: names typed in the choice, in the gates and in ten branches. Of those ten
(bench.py:316, 333, 345, 347, 351, 380, 397, 461, 467, 487), three ask "is it open-loop" and go with the open-loop
input (380, 397, 461); two ask which entries the estimate has, not which controller (345, 347; by name after increment
9); two read an attribute that a controller may carry (316, 351); three ask "is it the NMPC" in order to read the NMPC's
own limit settings (333, 467, 487). The last three need no edit when a controller is added, and issue #35 replaces them.
A table for two entries would hold less than the if-chain says. The event that calls for a list: a fifth choice, or a
second file that must name every controller.

**What a controller states about itself.** Nothing but `failures` and `log`. "It follows a reference" needs no statement
once every choice is a feedback controller. "It has limits" is not a property of the controller object: the limits are
settings, and a chart of a saved simulation can read only the saved config and fields (FACTS 11).

**How it hands values to the record.** `controller.log` holds one list per name, and the names are the record's field
names: `solve_at`, `solve_time`, `solve_iterations`, `solve_cost`. `bench.run` copies every name it finds into the
record; the `Record` declares the field and `series()` draws it when the field is there (bench.py:515, as today).

**What an estimator is.** A closure `estimate(y, u_prev) -> (x_hat, P, nis, log_p)`, as today (estimator.py:88-95),
that also carries `estimate.names`. Without an estimator the controller is given the state, and the names are
`model.STATES`. The choice is the two-branch function of bench.py:297-304, which shrinks to:

```python
def _estimator(cfg):
    if cfg.sees == "truth":
        return None
    return estimator.ekf(settings(cfg, "EKF"), **c.MODEL_FRICTION, dt=c.DT, substeps=c.RK4_SUBSTEPS)
```

**The form of the estimate.** A vector and its covariance matrix, as now: numerical code wants arrays, and `P` is a
matrix. What is added is one tuple, stated where the layout is decided (estimator.py:44-53):
`names = (*model.STATES, *(["disturbance"] if push else []), *(["length"] if learn else []))`. Today that layout is
known by position in four files: estimator.py:48, control.py:132 and 134 (`x[4]`, `x[-1]`), bench.py:346 and 348
(`[:, 4]`, `[:, -1]`), run.py:74 (`[:, :4]`); and it is decided twice, by the switches of bench.py:303-304 and again by
those of bench.py:291, 293 (duplication.md D3).

**How an EKF-estimated quantity reaches the NMPC by name.** `nmpc.controller` is given `names` when it is built. It
works out once where each quantity it wants sits, and stops if one is missing:

```python
    wanted = ["disturbance"] * s.nmpc_disturbance + ["length"] * ("length" in names)
    if s.nmpc_disturbance and "disturbance" not in names:
        raise ValueError("nmpc_disturbance is on, but no disturbance is estimated (it needs sees = EKF and ekf_push): "
                         f"the controller is given {names}")
    where = {name: names.index(name) for name in wanted}
    ...
        values |= {name: x[i] for name, i in where.items()}       # in place of control.py:131-134
```

The OCP's parameters already have these two names (ocp.py:88-89) and `pack` already refuses a wrong name
(ocp.py:149-151). `bench.run` cuts the record the same way: `estimates["x_hat"][:, names.index("disturbance")]`.

**Where the disturbance's fading law is stated once.** In `model.py`, as two adjacent one-line functions: `fading(d,
tau) = -d / tau`, which the EKF's model uses (estimator.py:49), and its solution `faded(t, tau) = exp(-t / tau)`, which
the OCP uses (ocp.py:100). The time constant stays the EKF's setting `ekf_push_tau`, handed to the NMPC where the blocks
are put together. Today's expression is `np.exp(-(np.arange(substeps * n) + 0.5) * period / substeps / push_tau)`; the
new one computes the same times and then `-t / tau`. A sign change is exact in floating point, so the same numbers reach
the same expression; the proof is that no new compiled library appears (FACTS 15) and that the reference
`nmpc-soft-ekf`, which has `nmpc_disturbance` on, re-flies.

## 6. The loop, the simulated plant, the record, the charts

**The loop.** `run.simulate` takes and returns what it does today (section 3). It already knows no block by name: it
calls `controller(t, x)`, `estimate(y, u_prev)` and `disturbance(t)` (run.py:40-47). I leave its eight values returned
by position (run.py:49), although four callers unpack them (bench.py:313, sysid.py:60, 136, tune.py:74) and the order
motor work, friction loss, `d`, disturbance work is easy to get wrong. Nothing breaks today. The event that calls for a
dict: one more signal out of the loop, and issue #35 brings one (the torque applied beside the torque asked for); the
change belongs to that increment.

**The simulated plant.** It stays what it is: `model.dynamics` and `model.rk4_step` built inside `simulate`
(run.py:32-33) from the plant's values and its Stribeck friction (config.py:19-26), which neither the EKF nor the NMPC
has: both models take `config.MODEL_FRICTION` (today `EKF["friction_arm"]`, `EKF["friction_pend"]`, config.py:105-107,
and the NMPC's are the same two objects, config.py:182). No object for the plant: nothing calls it but `simulate`.

**What later training code would call.** `run.simulate`, once per episode, with the policy as the controller: it
returns `x`, `u` and `d` for the whole episode, from which the observations (`run.encoder`), the rewards and the
transitions are computed. Each call builds the CasADi functions again (run.py:32-33); how long that takes is not known
(one timed call with `t_end = dt` would tell; not run here). If it is too slow for thousands of episodes, those two
lines become a function that returns `step`, and the training code calls `step(x, u, d)` itself: one place.

**The record.** The same class in `bench.py`, the same 25 fields (bench.py:425-449), the same names; so every saved
simulation is read as today. I keep `nees_bounds` and `nis_bounds`, which bench_run.md calls "constants saved in every
run" (they are, run.py:80): they are what the saved number `nees_inside` was judged by, and a chart may read only the
record and its config (FACTS 11). One field `dict[str, np.ndarray]` in place of the four `solve_*` fields would work
(FACTS 10, 18), but it renames record fields, and re-flight does not see a field that only the old file has (FACTS 21).
The event that calls for it: a second controller that reports values per sampling instant.

**Who declares a chart and a key number.** `bench.Record`, by hand, as today (`series()` bench.py:455-521,
`number_specs()` bench.py:530-552). A block declares no chart: when a chart is drawn there is no block, only a file. The
rule that already holds for four charts is kept for all: a chart is drawn when its field is in the record
(bench.py:494, 506, 509, 515). The key numbers are typed twice (computed at bench.py:331-354 and 377-404, described at
532-551); RunLab refuses a number without a description (FACTS 11), so a forgotten one fails loudly. Left as it is.

**What a saved simulation needs to be drawn again.** Its fields, its config, today's `series()`, and four constants of
today's `config.py`: `DT` (through `_reference`, bench.py:255, and viz.py:174), `MAX_TORQUE` (bench.py:487),
`PLANT["l_pend"]` (bench.py:512), `SCENE_FPS` and `TRAIL_S` (viz.py). This design does not change that. It bites on the
day `DT` or the torque limit changes; issue #35 makes the limit a setting, which is then saved with the config.

## 7. The developer's three ideas

**One file per controller: kept, with no new file today.** After the open-loop input and "PID" alone leave the form,
`control.py` holds exactly one controller of the form, the energy swing-up + PID (`pid_step`, `pid`, `swing_up`, about 88
lines), and `nmpc.py` holds the other. What I refuse is a file for each function: `pid` is 12 lines, `open_loop` 3,
`swing_up` 31, and `swing_up` builds `pid` (control.py:86) while `tune.py` needs `pid_step`, `pid` and `GAINS` together
(tune.py:39, 49, 68, 74). The PID law and the swing-up are one controller, "a hybrid named as one" (CLAUDE.md). I do not
rename `control.py`: nothing breaks under its name, and a rename ripples into `tune.py`, whose history is six one-line
ripples in eight pull requests (history.md). A new root file costs `pyproject.toml:26`, a row of README.md:101-110 and
`uv sync` (FACTS 22). The rule for later: a controller gets its own file when it arrives if it brings its own library
or more than about 50 lines; a learnt policy will (it brings a neural-network library).

**"PID" alone removed from the choices: kept, and the open-loop input with it.** Evidence: no saved simulation uses
"PID" alone (usage.md, 0 of 62; none of the 449 study simulations); started inside the hand-over angle it is the same
closed-loop simulation as the swing-up + PID, array for array (FACTS 24), and from 150 and 120 degrees it never reaches
the unstable equilibrium. The function `control.pid` stays: the swing-up builds it and the tuner simulates with it
(tune.py:74). The developer's list of four ("swing up with pid, nmpc, imitation learning, reinforcment learning") has
no open-loop input either, and nothing uses it: no saved simulation, no test, no study script, only five experiments of
2026-11-01 (usage.md). What is lost is in section 10.

**The OCP inside the NMPC's file: kept, the other way round.** The NMPC's 53 lines (control.py:96-148) move into the
OCP's 421-line file, which takes the NMPC's name. No file is added. The gain is small and I say so: a new estimated
quantity (S5) touches one root file fewer, and so does a value that comes out of a solver, such as the QP iterations of
ocp.py:389 and 395, which the studies took by wrapping `ocp.sqp_step` from outside (usage.md); and `import control` in
`tune.py` no longer loads the OCP. Nothing breaks today without it; it is kept on the developer's word and on those two
savings, it is the least supported increment of the path, and it can be dropped without touching the others. The
sentence of ocp.py:5, "`problem` knows no solver, and a solver knows the pendulum only through what `problem` returns",
stays true inside the file; the decision "One OCP, any solver" (docs/project/decisions.md:86-106) is touched only in
the file's name. The variant that keeps the name `ocp.py` saves the four places of the rename (section 11, increment 8).

## 8. The issues' questions

**#39, "The form of the list of controllers, and what a controller states about itself".** No list: two choices, one
if-chain that ends in an error naming a choice without a branch. A controller states nothing but `failures` and `log`;
"follows a reference" is true of every choice once the open-loop input is gone, and the limits are settings of the
form, read from the saved config.

**#39, "How a block hands over its values by name, and how the record keeps what it is given".** `controller.log[name]`
is copied into the record's field of the same name, which `Record` declares. One more value is three places (S8).

**#40, "The form of the estimate: names to values, and its covariance".** A vector and its covariance matrix as today,
plus one tuple of names in the same order, stated by the estimator where it decides the layout. A reader finds a
quantity by `names.index(...)`; the first four entries are the state, in the model's order.

**#40, "Where the disturbance's model is stated".** In `model.py`: its rate of change and that equation's solution, side
by side; the EKF calls the first, the OCP the second.

**#41, "a part of the form ... or the mapping is derived from `config.py`'s keys".** Neither. The mapping is derived
from the form's own declarations (a block is handed its group), and `config.py` loses those keys: the default lives in
the declaration. Not a part, for the four reasons of section 4. The plant and the PID gains keep the loop over
`config.py`'s keys that they have.

**#41, "How a setting that the page shows in degrees says so once".** By its declared unit, `"deg"` or `"deg/s"`;
`settings()` is the only place that converts.

**#42, "Which shapes, and whether the tap takes them too".** The developer's, because it is a choice of experiments. The
evidence for it: the studies needed two sines, two square waves, a ramp and random steps of the reference and got them
by replacing `bench._reference` from outside (usage.md, 91 of 449 simulations); usage.md records no study that replaced
the disturbance's shape. Each shape costs one branch of one builder in `bench.py` and its declarations.

**#42, "What 'settling time' and 'recovery time' mean for a reference that keeps moving".** The developer's, because it
is a definition of control performance. The least answer inside today's code: both are measured up to the reference's
step (bench.py:380-382), and a number that a simulation does not reach is left out (bench.py:374); for a reference that
never rests they are left out, and the RMS of the tracking error is reported.

**#43.** Nothing is asked. Of its eleven items this design closes one, by deletion: the open-loop sine's 2.06 Hz typed
as a number (item 11, config.py:75). Item 9, settings accepted and not used, gets the two proposals of section 4. The
other nine stay (items 1 to 8 and 10), each to be closed "when its file is open anyway", as the issue says.

**#35, which characteristics.** The developer's. The torque first: its limit exists already, on nine lines of four root
files (`grep -n "c\.MAX_TORQUE" *.py`: bench.py, control.py, ocp.py, tune.py). **What an angle limit means for a
plant.** The developer's, because it is physics: a hard stop is a new model; the least is a failed check that says the
arm left its range, since "a failed check stops nothing".
**Whether the NMPC's own limits go or stay.** Stay, as a tightening inside the plant's: ocp.py:74-76 already requires
them inside the torque limit. **Whether a controller may be told a wrong limit.** The developer's; this design allows
it at the cost of one setting, because the plant's limit would be a setting of the group Plant while each controller
keeps the nominal `config.MAX_TORQUE`, as the plant's mass does today. **Which torque the EKF gets.** The developer's,
because it says what the real device knows; today run.py:42 gives the torque asked for, which is the torque applied.
**Whether the PID is tuned again.** The developer's.

## 9. Cost of each scenario

Root files and places are counted by reading the lines listed. "Docs" are documents outside the code; a new feature
always costs `docs/math.md` and one entry of `docs/project/decisions.md` (history.md: 20 of 23 and 15 of 15).

| | Today's cost, and where it comes from | This design: root files / places / tests / docs | The places |
|---|---|---|---|
| S1 one more NMPC weighting factor on the form | 3 root files, 9 places; tests 2; docs 2. history.md: PR #27, 11 edit sites in 5 files; duplication.md D1 | 2 / 3 / 2 / 2 | bench.py: the declaration with its reason. nmpc.py: the line of `_stage_cost`'s list; the formula in `problem`'s docstring. Tests: `EVERYTHING` and the formula in tests/test_nmpc.py. A setting that is not a new term of the cost: 2 / 2 |
| S2 a controller (a policy from a file, its settings, one chart) | 3 root files, 10 places; tests 1; docs 3. issues.md #39; by reading: control.py 1, config.py 2, bench.py 7 (choice 80-83, gate 66-69, `_FEEDBACK` 69, declarations, branch 276-294, record field, chart) | 2 (one new) / 7 / 1 / 3, plus `pyproject.toml:26` and a README row | The new file. bench.py: the choice, one gate constant, the declarations, the branch, the record field, the chart |
| S3 "PID" alone removed | 1 root file, 4 places (bench.py:66, 69, 81, 278-279); tests 6 lines (tests/test_bench.py:16, 17, 50, 57, 63, 73); control.md: no line of control.py | Done by increment 7 at that cost; nothing afterwards | |
| S4 an estimator (Quanser's 50s/(s+50)) | 3 root files, 9 places. history.md: #6 cost 11 files, 6 root, before `bench.py`; by reading: estimator.py 1, config.py 2, bench.py 6 (84-85, 67, declarations, 297-304, 338-350, 494-505) | 2 / 7 / 1 / 2 | estimator.py: the function with its `names`. bench.py: the choice, a gate constant, its declaration, the branch, and the two spots that assume a covariance (it returns `P` and `nis` as NaN, which run.py:72-73 already takes) |
| S5 an EKF-estimated quantity that the NMPC reads | 6 root files, about 16 places. history.md: #15, 5 root files, +101 -65; by reading: model.py 1, estimator.py 1, control.py 1, ocp.py 3, bench.py 8, config.py 2 | 4 / 11 / 2 / 2 | model.py: the dynamics take it. estimator.py: the state and its name (44-53). nmpc.py: the parameter's name, the model's input, `_over_a_period`, `wanted`. bench.py: the declarations, the cut by name, the record field, the chart, the number |
| S6 a sine for the reference, a second shape for the disturbance | 2 root files, 8 places (bench.py 6, config.py 2). usage.md: done from outside by replacing `bench._reference` | 1 / 6 / 1 / 2 | bench.py: two blocks of declarations, the two builders, a gate, `_balance_numbers` (380-382) |
| S7 robustness study, plant mass and friction 30 % off | 0 places; 5 values typed per simulation (`m_pend` and the four friction coefficients that are not 0). usage.md | 0 / 0 / 0 / 0, the same 5 values | The models keep `config.PLANT` and `config.MODEL_FRICTION`. One factor on the friction would make it 2 values: one declaration and one use, not included |
| S8 a value per sampling instant from inside a controller | 2 root files, 5 places (control.py:138; bench.py:352, 353, 446-449, 516-520); issues.md #39 counts six | 2 / 3 / 0 / 0 | nmpc.py: one `log[...].append`. bench.py: the record field, the chart |
| S9 training by reinforcement | no precedent (history.md). By reading: 0 places to call `run.simulate` per episode; 1 place (run.py:32-33) for single steps | the same; the training program is a new root file (`pyproject.toml:26`, README row) and the policy is S2 | |
| S10 another friction law, in the plant only | no precedent. By reading: 4 root files, about 5 places (model.py:74-82 and 85-107, run.py:32, config.py, bench.py) | the same: 4 / 5. Not improved | |
| S11 an OCP solver | 2 root files, 3 places (ocp.py: the function and `SOLVERS` 418-421; config.py:161-165); tests 1. history.md: #44 | the same: 2 / 3 / 1 / 2 | nmpc.py, config.py |
| S12 a limit of the plant that every controller respects (#35) | 5 to 6 root files, about 11 places. issues.md #39: "about ten places in three files" for one more signal of the loop; duplication.md D11: the limit at control.py:57, 91, ocp.py:74-76, bench.py:151-152, 486-487 | the same: about 11. Not improved | The declaration reaches the loop by name (1 + 1); each controller's own limit stays where it is |

What the small change set does not fix, and what that costs: S2 and S4 keep six places in `bench.py` each (planned:
two learnt controllers, one filter); S12 keeps about eleven (planned once); S10 keeps five (not planned). S1, the one
that happened seven times, falls from nine places to three.

## 10. What is deleted and what is added

**Deleted outright.**

| What | Where, lines | Evidence | What the developer loses; the decision it touches |
|---|---|---|---|
| The open-loop input: one choice, 5 settings, their builder, 5 gate constants, 3 conditions, `control.open_loop`, `config.TORQUE` | bench.py:64-65, 69, 81, 99-106, 258-264, 276-277, and the conditions at 380, 397, 461; control.py:44-46; config.py:72-75; about 30 lines | usage.md: no saved simulation, no test, no study script; 5 experiments of 2026-11-01 | A prescribed torque or a free pendulum from the form; the 5 experiments can be repeated only at `5aba62f`. `sysid.py` keeps its own two lines (a lambda at 59 and 137). Touches "The project moves onto RunLab" ("A run sets anything the experiments used", decisions.md:245-255) and "The arm follows a reference" (190-197) |
| "PID" alone as a choice | bench.py:66, 81, 278-279; 4 lines | usage.md: 0 of 62 and 0 of 449; FACTS 24 | The demonstration from the form that the PID alone cannot swing up. `control.pid` stays. "Controllers are compared whole" (decisions.md:324-330) is not contradicted: the hybrid keeps its name |
| The hand-made mapping and the dict of defaults behind it | bench.py:283-294 (12 lines to 3); config.py:160-183 except its options | It is the silent path: any key of `config.NMPC` not named at 284-292 passes at its default | Nothing. tests/test_nmpc.py reads the NMPC's defaults from the form (8 lines: 20, 26, 54, 155, 156, 189, 190, 192) |
| The nested dicts of the OCP's settings (`rate`, `arm`, `pendulum`, `soft`, `terminal`) and `_output_limits` | config.py:176-180; bench.py:267-271, 288-290; ocp.py reads at 77-83, 110-134, 274-278 | A second set of names for the same 14 settings (`nmpc_terminal_set` is `terminal["constraint"]`) | Nothing |
| `config.RUN`, `REFERENCE`, `TAP`, `SWING_UP`; the dict `config.EKF` | config.py:57-81, 105-121 | One reader each, the form's default (`grep`); `EKF` also at sysid.py:112 | `config.py` no longer "holds every parameter" (README.md:51): the row of CLAUDE.md:19 changes, a decision of the developer |
| Nine calls of `_deg` on defaults and five `np.deg2rad` | bench.py:74, 88-94, 121, 123, 198; 254, 269, 281, 304, 314 | duplication.md D10 | Nothing |
| The two conditions that repeat the estimate's layout | bench.py:291, 293 | duplication.md D3 | Nothing; a contradiction now stops with an error that names the setting |

**Not deleted, although the stance looked at it, and why.**

- The likelihood grid of the identification ("step 2a": sysid.py:101-174, viz.py:86-122, config.py:194-208, the
  estimator's fourth value `log_p`, about 130 lines). It is off by default and no closed-loop simulation uses it. But
  `FINDINGS.md` speaks of the likelihood on 23 lines (`grep -c -i likelihood`), among them "Step 2 (later): the user's
  maximum-likelihood method on dynamic data" (line 620), and the ideas list of `status.md` has "Friction by maximum
  likelihood, with a better likelihood than this EKF's". It is the start of work the developer plans. Its cost in this
  design: one more call site follows the EKF's signature (sysid.py:112-114), and `sysid.py` imports `bench` for the
  EKF's defaults. Here the stance stops being right: usage counts do not see intent.
- The three features that are kept off: the EKF's disturbance state, the learnt length, the NMPC predicting with the
  estimated disturbance (2, 2 and 1 of 62 saved simulations, none of 449; usage.md). Each has its own decision to keep
  it (decisions.md:291-298, 272-279, 160-167: "Merge it, off"), and the 18 simulations that wait need the learnt length
  (`status.md`). They are the only reason the question "how does an estimated quantity reach the NMPC" exists.
- The 43 settings never changed in any saved or study simulation (usage.md). Once a setting costs one declaration, a
  rarely used one costs two lines; and "The developer decides what the page shows" (decisions.md:245-255). Removing the
  five plant settings that nothing ever changed (`l_arm`, `j_rotor`, `pend_coulomb`, `pend_breakaway`,
  `pend_w_breakaway`) would even add code: the loops of bench.py:228 and 232 would need a merge with `config.py`'s dict.
- The record's fields `nees_bounds` and `nis_bounds` (section 6), and the chart `motor-work`, which repeats a trace of
  the chart `energy` (bench.py:491, 493): one line, the developer's form.

**Added.** One helper, `settings()` (10 lines). One tuple on the estimator, `names`, and the three-line check that uses
it. Two one-line functions and one tuple in `model.py`. One `raise` at the end of `_controller`. Two names in
`config.py` (`NMPC_OPTIONS`, `MODEL_FRICTION`) for values that exist today.

**New concepts a reader must learn: three.** (1) A block reads the settings of its group as `s.<name of the form>`.
(2) The estimate has names. (3) `controller.log`, which replaces `controller.solves`. No new class, no new file.

**Concepts that go: seven.** The dict of defaults plus the mapping; the second set of names of the OCP's settings; the
round trip of degrees; the open-loop input with its builder; the question "is it a feedback controller"; the estimate's
layout known by position in four files and decided twice; the unnamed last branch.

## 11. The path

**Before the first increment: the reference simulations.** The twelve of FACTS 16 (2 open-loop, 1 "PID", 2 swing-up +
PID, 7 NMPC; together they set every one of the 80 settings off its default) were made at `5aba62f` and lie in the
session's scratchpad, `spikes/refs/main/simulation/`, which a reboot clears. They are made again at `5aba62f` from
`spikes/reference_runs.json` into a folder that stays. Whether that folder is in the repository is the developer's open
question ("A safety net of frozen runs", `status.md`). The proof of an increment is then one command per file, on a
copy, since a re-flight that matches rewrites its file: `uv run furuta run simulation --refly <copy>`; exit 0 means
that every field is equal within 1e-9 relative (FACTS 12), about one minute for the twelve (FACTS 17), the NMPC ones
inside the memory limit of CLAUDE.md. Two more proofs cost nothing: the text printed by `furuta settings simulation`
(FACTS 13) compared before and after, and the count of files in the folder of compiled OCPs (`furuta_nmpc` in the
system's temporary folder, ocp.py:310), where a new file means that a number or an expression of the OCP changed
(FACTS 15).

1. **The reader, and the six weighting factors of the stage cost** (issue #41, first slice; scenario S1 itself).
   *Moves:* `settings()` is added. `_stage_cost` reads `s.nmpc_q_pendulum`, `s.nmpc_q_arm`, `s.nmpc_q_pendulum_rate`,
   `s.nmpc_q_arm_rate`, `s.nmpc_r`, `s.nmpc_r_change`. The six names leave `problem`'s signature, the mapping
   (bench.py:285-287) and `config.NMPC` (config.py:170-174); their defaults and reasons are typed in their declarations.
   *Files:* bench.py (the helper, six declarations, the mapping), ocp.py (23, 107, 207, 214-219), control.py (96, 112),
   config.py, tests/test_nmpc.py (`settings()`, `EVERYTHING`, `CASES`, and the reads of the six names).
   *Proof:* the settings text is identical; the 7 NMPC references re-fly (`nmpc-tuned` has all six off default); no new
   compiled library. *Shown failing once:* a declaration renamed on purpose stops the simulation with an
   `AttributeError` that names it. *By hand:* `settings()`, with two checks: a setting in "deg" arrives in radians
   (`settings(Config(), "Swing-up").swing_enter == np.deg2rad(20)`), and the group "NMPC" has its 27 names and no other.
2. **Timing and the input's limits** (second slice, 11 settings: solver, sampling time, steps, the two horizons,
   preview, the input's limits and its rate's). *Moves:* as in 1, for ocp.py:66-78, 127-128, 143-144 and `_terminal`
   (246-282); `control.nmpc` reads `s.nmpc_solver` and `s.nmpc_preview`. *Files:* the same five. *Proof:* as in 1
   (`nmpc-tuned`, `nmpc-rti`, `nmpc-terminal-set`).
3. **The outputs' limits, the soft limits, the terminal cost, the disturbance switch** (third slice, 10 settings).
   *Moves:* as in 1, for ocp.py:79-83, 110-134; the nested dicts and `_output_limits` go; `config.NMPC` becomes
   `NMPC_OPTIONS` and the mapping of bench.py:283-294 is gone. *Proof:* as in 1 (`nmpc-soft-ekf`, the two
   `nmpc-limits-hard` references, of which one ends at 0.300 s as it does today, FACTS 16). **Issue #41 is then closed
   for the NMPC's settings: each is typed once besides the line that uses it, and none can be dropped on the way.**
   In the two states between, `problem` takes `s` and the keyword arguments not yet converted; a converted name leaves
   the signature, the mapping and `config.NMPC` in the same increment, so no name ever has two routes.
4. **The EKF's twelve settings the same way** (the other half of #41). *Moves:* `estimator.ekf(s, friction_arm,
   friction_pend, dt, substeps)`; the defaults into the declarations; `config.EKF` becomes `MODEL_FRICTION`;
   bench.py:297-304 shrinks; sysid.py:112-114 builds its settings from `bench.Config` and imports `bench`. *Files:*
   bench.py, estimator.py, config.py, sysid.py. *Proof:* settings text identical; `pid-ekf-plant`, `swing-ekf`,
   `nmpc-soft-ekf` re-fly. For `sysid.py` there is no test: its step 1 (2 minutes) printed before and after, and one
   point of the likelihood grid; not run here. *By hand:* the three lines that build `Q_c`, `R` and `P0_std` from `s`.
5. **The other groups: Run, Initial state, Reference, Disturbance, Swing-up.** *Moves:* defaults into declarations;
   `config.RUN`, `REFERENCE`, `TAP`, `SWING_UP` go; `control.swing_up(s, gains, dt, reference)`; the last
   `np.deg2rad` leave `bench.py`. *Files:* bench.py, control.py, config.py. *Proof:* settings text identical; all twelve
   re-fly (`open-pulse` is the only one with every initial value off default, so this increment comes before 6).
6. **The open-loop input leaves the form.** *First*, at the parent commit, two references replace the two that retire:
   the swing-up + PID with `open-pulse`'s initial state, and one with `friction=false`. *Moves:* the lines of section 10;
   sysid.py:59 and 137 take a lambda and `import control` goes. *Files:* bench.py, control.py, config.py, sysid.py,
   README.md:104. *Proof:* the settings text differs by exactly five settings, one choice and the gate of the two
   reference settings; the other ten references and the two new ones re-fly.
7. **"PID" alone leaves the choices (S3).** *Files:* bench.py (3 places), tests/test_bench.py (6 lines lose
   `controller=PID`). *Proof:* FACTS 24; a copy of `pid-ekf-plant` with its `controller` rewritten to `swing-up+PID` is
   expected to re-fly (it starts 10 degrees from the unstable equilibrium, inside the 20); if it does not, the re-flight
   lists what differs. That copy is kept: it is the only reference with the plant's settings and `ekf_length_hold` off
   their defaults (read in `spikes/reference_runs.json`). *Values that may move:* the test cases "unbalanced" and
   "blown-up" (tests/test_bench.py:16-17) throw the pendulum out of the PID's region, where the hybrid then swings up;
   whether they keep their meaning is not checked: both are run before and after. *By hand:* the last line of
   `_controller` and its test, a choice without a branch stops with an error that names it.
8. **The NMPC in one file.** *Moves:* control.py:96-148 into `ocp.py`; `git mv ocp.py nmpc.py`. *Files:* control.py,
   nmpc.py, bench.py (the import and one line), tests/test_nmpc.py (the import, the 6 lines that say `ocp.` and the 2
   that say `control.`, by `grep -c`), `pyproject.toml:26`, README.md:104-105, three lines of `docs/math.md`; then
   `uv sync` (FACTS 22). *Proof:* the 7 NMPC references re-fly; no new compiled library. Without the rename: four
   places fewer (`pyproject.toml`, the README's row, the test's lines, the document's lines).
9. **The estimate has names (#40).** *Moves:* `model.STATES`; `estimate.names`; `nmpc.controller(s, names, ...)` with
   its check; bench.py:345-348 cut by name; bench.py:291, 293 go. *Files:* model.py, estimator.py, nmpc.py, bench.py.
   *Proof:* `nmpc-soft-ekf` (disturbance and length on) and the other EKF references re-fly. *Shown failing once:* with
   the gate of bench.py:181 removed on purpose, `nmpc_disturbance=true` without `ekf_push` stops with the `ValueError`.
   *By hand:* the tuple `names` and the check.
10. **The fading law once (#40).** *Files:* model.py, estimator.py:49, nmpc.py (ocp.py:100). *Proof:* `nmpc-soft-ekf`
    re-flies; no new compiled library. *By hand:* the two functions, with a test that the second solves the first.
11. **Values per OCP by name (#39).** *Moves:* `controller.solves` becomes `controller.log`; bench.py:351-354 copies by
    name, as float arrays, which is what `np.array(solves).T` gives today. *Files:* nmpc.py, bench.py. *Proof:* the NMPC
    references re-fly; the record's field names do not change, so the proof is valid (FACTS 21).

Each increment ends with its entry in `docs/project/decisions.md`; the rule of CLAUDE.md:19 changes with increment 3,
on the developer's decision. `tune.py` is touched by no increment. The study scripts outside the repository
(usage.md: `stress-test/run.py` and others) call `ocp.problem`, `control.nmpc(**c.NMPC | ...)` and replace
`bench._reference`; they break at increments 1 to 3 and 8 and need a few lines each. The 18 simulations that wait use
only the form.

## 12. Risks, what needs an experiment first, and what is left out on purpose

**Risks.**

- The tests of the OCP are edited in the same increments as the OCP (about 57 reads of settings in
  tests/test_nmpc.py:57-137, counted by `grep -o 's\["[a-z_]*"\]'`), so a mistake could be made twice. The re-flight
  and the compiled-library count do not depend on the tests, and the numbers the tests expect do not change.
- Re-flight compares within 1e-9 relative, not bit for bit (FACTS 12). The compiled-library count is the stricter
  evidence for the NMPC; for the others, `np.array_equal` on the two files is a few lines.
- A group's name is a text typed in each declaration (22 times "NMPC", duplication.md D1) and once at the reader. A
  misspelt one puts the setting under another heading and out of `s`; the first read stops with an error that names it,
  and the proposed check of section 4 catches one that nothing reads.
- `s` is a plain object: no editor completion, and no check before the code runs.
- `sysid.py` is edited twice with no test, and whether it runs on main today was not checked (INDEX.md).
- `bench.py` stays the largest file and still changes in almost every pull request, now in one place per setting.

**What needs an experiment first.** (1) The reader on the real `Config`: the 27 names of "NMPC", a "deg" setting in
radians, an empty limit as `None`, and the same on the config of a loaded file; five lines. (2) Increment 1 alone, with
its three proofs, before 2 and 3 are planned in detail. (3) The two test cases of increment 7 with the hybrid. (4) One
call of `run.simulate` with `t_end = dt`, timed, to know what S9 starts from. (5) `sysid.py`'s step 1 on main.

**Left out on purpose, with the event that would call for it.**

| Left out | The event |
|---|---|
| A settings class per block (RunLab's part) | A second RunLab piece needs a block's settings; or RunLab gains a table of old names and gates across parts |
| A list of controllers | A fifth choice; or a second file that must name every controller |
| A file for the form, or for the record | `bench.py` passes about 700 lines; or a file that `bench.py` imports needs a declaration (an import in a circle) |
| An object for the simulated plant, with reset and step | Training needs single steps (S9); or #35 puts limits inside the plant |
| The loop's values returned by name | One more signal out of the loop: #35 |
| One record field for all named logs | A second controller reports values per sampling instant |
| Generated declarations for the plant and the gains | Plant parameters are added more than once or twice |
| The friction law as an argument of the dynamics | S10 |
| The models' plant as an explicit argument, not the default `plant=c.PLANT` (model.py:62, 67, 85; duplication.md D7) | A model that must believe another plant than the nominal one |
| The repeats of issue #43 (RK4 twice, "a whole number of sampling times" in six places, and the others) | Each "when its file is open anyway", as the issue says |
| Data classes, Pydantic, protocols, a type checker: the tools that `tasks.md` (17-18, 24-26) names to learn | The code does not need them yet. If learning the tool is the aim, that is a reason outside this design's criterion, and the developer's call |

## 13. The strongest case against this design

*Written as its critic would write it.*

This design fixes last week's most frequent change and calls that a design. Seven pull requests in three days tell you
what was being tuned in those three days, not what the next six months hold. The developer's own list of what comes
next is two learnt controllers, a second estimator, limits of the plant and a robustness study. Those are S2, S4, S12
and S7, and for exactly those the table of section 9 says "seven places", "seven places", "about eleven, not improved"
and "the same five values". The one scenario it makes cheap is the one that is mostly over.

It leaves the real coupling where it was. `bench.py` still declares every block's settings, builds every block, cuts
every block's results and draws every block's charts: 575 lines, three jobs, touched by every change, and now also the
home of about 50 lines of reasons for the NMPC's and the EKF's values, which have nothing to do with a form. The
developer said
"I feel like you are defending the code"; a design that ends with the same ten files and the same largest file is that
defence, with a helper added. Parnas would ask which decision `bench.py` hides, and the honest answer is "none of
them: it knows all of them".

Its central argument against a settings class per block is weaker than it sounds. The developer has already said that
old simulations need not stay comparable; the 62 files are two days of work; translating twelve reference files is a
ten-line script. What remains is one gate between two blocks, which a refusal at run time replaces. Against that, the
design accepts for good that the NMPC's settings are declared in a file that is not the NMPC's, that the OCP's tests
import the form, and that `sysid.py` imports the whole bench to learn three numbers of the EKF. RunLab is the
developer's own library and parts exist in it for this purpose; that no sibling project uses them yet (siblings.md)
says nothing about whether they fit here.

The reader it adds is typed by text. A group is found by a string that is repeated 22 times; a block receives an
object with no declared fields; a setting that nothing reads is caught only by a text search in a test that is itself
only proposed. This is the kind of convenience that the project's rule "pure maths that fails loudly" was written
against, moved from the mathematics to the wiring.

It refuses a list of controllers for two entries, but the two entries are there only because it deleted the other two
first; the plan says four. With four, the choice, the gate constant, the declarations, the branch, the record fields
and the charts are six places per controller in one file, which is the scattering issue #39 was filed about, and the
design's answer is to wait for the fifth.

Its deletions are convenient rather than principled. It removes the open-loop input, which is the only way to check
the simulated plant against a free pendulum from the form, on the evidence that nobody did so for two months; it keeps
130 lines of likelihood code that nothing runs, on the evidence of a plan. Both calls may be right, but they are
judgement, and the project's rule is evidence over judgement.

And it teaches the developer little. The tasks were written as lessons: one home for data with a data class, a
contract with type hints, polymorphism with a protocol. This design gives the smallest thing that works in each place
(a namespace, a tuple of names, an if-chain) and so skips the very tools the developer set out to learn. "The least
design" is a good answer to "what does this code need"; the developer asked a second question as well, "how do I
design software", and a design that mostly declines to design is a thin answer to it.
