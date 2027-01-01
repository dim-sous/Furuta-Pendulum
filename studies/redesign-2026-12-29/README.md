# The scripts and records behind the design of task 2, one home for each NMPC setting

Made on 2026-12-28 and 2026-12-29 by Claude, on the developer's word: "for this first design attempt, i am gonna give
the reins to you". The three documents that came of it: the pendulum's `docs/design/02-the-nmpc-settings.md`;
`redesign-plan.md`, two folders above this one; and `design-walkthrough.md`, in this repository's folder `learning`.

**Conditions of every result here:** the pendulum's main at `5aba62f`, RunLab 1.31.0, this laptop. The two designs
were built on copies of the repository in a scratch folder; no file of the repository's code was changed. The paths
inside `build_design_b.py` are that scratch folder's. `FINDINGS.md` has no entry for this work.

## What is here

| File | What it is |
|---|---|
| `comparison_simulations.json` | the comparison simulations: the name of each and its settings. Twelve were made on 2026-12-29; the thirteenth, `swing-ekf-all`, was added on 2026-12-31 for step 2.3 |
| `make_comparison.py` | makes them with the pendulum's own command, one at a time |
| `repeat.sh` | lets RunLab repeat copies of saved simulations with the code of one folder, inside the memory cap |
| `coverage.py` | counts the settings that hold another value than their default in at least one of the twelve |
| `dump_fields.py` | writes the list of the form's settings, as RunLab reads it, to a file |
| `solvers_of.py` | simulates saved simulations again with the code of one folder, and notes which compiled solvers each one loads |
| `likelihood_at_three_pairs.py` | prints the friction identification's negative log-likelihood at three pairs of the arm's viscous and Coulomb friction, on a record of 20 s |
| `likelihood_grid_small.py` | makes the friction identification's likelihood grid as its script does, in parallel processes and with its figure, on a record of 20 s and a grid of 3 by 3 |
| `ekf_settings_act.py` | simulates `swing-ekf-all` once, and once more for each of the EKF's 12 settings with that one setting back at its default, and prints how far the estimates move |
| `form-on-main-5aba62f.json` | that list on main at `5aba62f` |
| `census.py` | counts, over the saved simulations of `results/simulation/`, how often each setting held another value than its default |
| `history.py` | counts which files the merged pull requests changed together, and which pull requests added NMPC settings |
| `dsm.py` | prints the design structure matrix of a folder's Python files: which file imports which |
| `design-b-step-2.1.patch`, `design-b-step-2.2.patch` | design B as built on the copy; applied in this order on main at `5aba62f` they give the trees that were checked |
| `build_design_b.py` | the script that made those two trees |
| `design-a-steps-2.1-and-2.2.patch` | design A as built on the first copy |
| `parts_spike.py`, `gate_spike.py`, `inherit_spike.py`, `record_spike.py` | four small experiments on RunLab 1.31.0 |
| `pid_vs_hybrid.py` | compares the PID alone with the energy swing-up + PID from four initial angles of the pendulum |
| `runlab-facts.md` | what each experiment printed, as noted on 2026-12-28 |
| `second-design.md` | the whole proposal of the second designer, an agent; design B came from it |
| `review.md` | the report of the reviewer, an agent, on the first full draft of the three documents |
| `make_settings_designs.py` | draws the pendulum's `docs/design/02-the-nmpc-settings.drawio.svg` |
| `make_map.py`, `map_panels.json` | draw `redesign-map.drawio.svg` |

`review.md` judges the documents as they were before they were corrected, so most of what it reports is no longer in
them. One of its claims was wrong, and the third break below shows it.

## How to repeat a check

Every command is run in the pendulum's repository. `S` is this folder, and `T` a folder outside the repository.

```
uv run python S/dump_fields.py T/form.json                 # the list of the form's settings
cmp T/form.json S/form-on-main-5aba62f.json                 # prints nothing when the form is main's

uv run python S/make_comparison.py S/comparison_simulations.json T/before    # on the code before a change
S/repeat.sh . T/before/simulation T/copies                  # on the code after it; the last line is "exit 0"

uv run python S/coverage.py S/comparison_simulations.json
python3 S/census.py S/form-on-main-5aba62f.json results/simulation
python3 S/history.py

python3 S/make_settings_designs.py T/02-the-nmpc-settings.drawio.svg
python3 S/make_map.py S/map_panels.json T/redesign-map.drawio.svg
```

The prototype of design B on a copy: export main at `5aba62f` into an empty folder, apply the two patches in order
with `patch -p1`, and give the copy a git history of its own, because RunLab stamps each saved simulation with the
commit.

## What came out

Design B, the two steps, each checked on its own copy:

| Check | After step 2.1 | After step 2.2 |
|---|---|---|
| The tests | 26 passed | 28 passed |
| The list of the form's settings | equal to main's, byte for byte | equal to main's, byte for byte |
| The twelve, repeated as they are | RunLab's exit code 0 | RunLab's exit code 0 |
| Compiled solvers in `/tmp/furuta_nmpc` | no new file | no new file |
| Lines of the ten Python files of the root | 2145, as on main | 2138 |

In the seven of the twelve that use the NMPC, RunLab reports the two numbers of CPU time as new. It leaves them out of
the comparison.

Four breaks made on purpose, each on a copy of step 2.2:

| The break | What caught it |
|---|---|
| A setting `nmpc_q_energy` declared on the form and never read | the new test failed and named it |
| `s.nmpc_q_arm_rat` read in the NMPC | Python's error named it and offered `nmpc_q_arm_rate` |
| The default of `nmpc_r_change` typed as 160 for 1600 | the list of the form's settings differed in that line; RunLab's exit code was 3, naming `config.nmpc_r_change`, in the five simulations of other controllers; eight new compiled solvers appeared while the tests ran on that copy; the tests passed |
| The new refusal removed from `nmpc.problem` | its test failed |

The rest, each with its script:

- **The twelve comparison simulations.** Every one of the 80 settings holds another value than its default in at least
  one of them, and 63 of the 80 in exactly one (`coverage.py`). Repeated on unchanged code, every value came back the
  same. One of the twelve, `nmpc-limits-hard-60`, ends at t = 0.300 s with an infeasible OCP, on main as after each
  step.
- **Three kinds of setting do not act in the twelve.** In `pid-ekf-plant` the pendulum stays within 10.0° of the
  unstable equilibrium, so "Length factor held within" at 15° never acts. In `swing` the largest distance after the
  PID takes over is 24.9°, so "PID hands back beyond" at 50° never acts. The constraints on the pendulum's angle θ_2
  are never active in the two simulations that set them.
- **The saved simulations.** 55 of the 80 settings never held another value than the default in the 62 saved
  simulations; for the NMPC's 27 it is 13 (`census.py`). The table is in the plan, under "What could go".
- **The history.** 27 merged pull requests changed a Python file of the root. Eight of the 13 that came after the form
  added NMPC settings to it, and each of the eight changed `config.py`, `bench.py` and `control.py` (`history.py`).
- **Design A on its copy.** The tests passed and the twelve came back the same after a script had renamed the settings
  in the copies. Against main's form, 27 names and 27 headings differ, three settings change their place, and
  "Predict with the estimated disturbance" loses its condition on the EKF.
- **Inheritance.** A form put together from the blocks' classes by inheritance works on RunLab 1.31.0, and the
  condition between the NMPC and the EKF works. The block's class cannot be built alone, and the form's order turns
  around (`inherit_spike.py`).
- **The PID alone.** From 170° under state feedback and from 165° under output feedback, the PID alone and the energy
  swing-up + PID give the same state and the same input at every sampling instant. From 150° and from 120° the PID
  alone does not reach the unstable equilibrium (`pid_vs_hybrid.py`).

## Step 2.1 as built in the repository, 2026-12-29

The developer chose design B that day. Step 2.1 was then built in the pendulum's working tree, on main at `5aba62f`,
from `design-b-step-2.1.patch` and eight lines of documents and comments that name the old file. The "before" was made
the same evening on the untouched tree: the suite, the list of the form's settings, the twelve, and the list of the
compiled solvers. The twelve were also repeated on the untouched tree first, and every value came back the same.

| Check | Before, on main | After step 2.1 |
|---|---|---|
| 1. `uv run pytest` | 26 passed | 26 passed |
| 2. The list of the form's settings | 80 settings | equal, byte for byte |
| 3. The twelve, repeated as they are | made | RunLab's exit code 0: 5 the same, 7 with only the two numbers of CPU time new |
| 4. Compiled solvers in `/tmp/furuta_nmpc` | 205 files | the same 205 files |

The moved function has 53 lines before and after. Fourteen of them differ, each by a name: the function, a local
variable, the inner function, two names in its description. The ten Python files of the root hold 2145 lines before
and after.

Three breaks made on purpose, each on a scratch copy of the built tree:

| The break | Check 1 | Check 2 | Check 3 | Check 4 |
|---|---|---|---|---|
| One line of the moved controller garbled: the estimated disturbance read from `x[3]` | passed | passed | failed: `nmpc-soft-ekf` differs | passed |
| A default of `config.py` typed as 160 for 1600 | passed | failed: one line differs | failed: five simulations name `config.nmpc_r_change` | passed |
| One term of the stage cost doubled in the OCP | failed: three tests of the maths page | passed | failed: the seven with the NMPC differ | failed: five new files |

Not checked for this step: the Lab's page; `sysid.py` and `tune.py`; a closed-loop simulation longer than 4 s.

## Added for steps 2.2 and 2.3, 2026-12-31

What each step measured as built is in its pull request in the pendulum: #54 for step 2.2, #55 for step 2.3. Here is
only what the checks of the two steps added to this folder. A script is run on the code before a step and on the code
after it, and the two files that it writes are compared.

- **`solvers_of.py`**, added with step 2.2. The folder `/tmp/furuta_nmpc` keeps the compiled solvers of earlier breaks
  made on purpose, so counting its files does not tell a solver of main from one of those. The script notes the files
  that a simulation loads. The seven comparison simulations with the NMPC load five files between them.
- **`swing-ekf-all`**, the thirteenth comparison simulation, added with step 2.3. Its conditions: the energy swing-up +
  PID sees the EKF's estimate and starts at the stable equilibrium; 3 s; the pendulum of the simulated plant is 0.14 m
  long, 8.5 % longer than in the system model; a disturbance of 4 mN m at 2 s; all 12 settings of the EKF hold other
  values than their defaults; "Length factor held within" is 35°.
  Measured on the pendulum at `f64ae0f`, the code of step 2.2, with RunLab 1.31.0: no failed check; the pendulum is
  outside those 35° for 20 % of the samples and within 20° of the unstable equilibrium for 78 %; it is stabilized from
  1.68 s on; the estimate of the factor on the pendulum's length ends at 1.086, where the simulated plant has 1.085.
- **Each of the EKF's 12 settings acts in `swing-ekf-all`** (`ekf_settings_act.py`, same conditions). With any one of
  them back at its default, the estimated state moves by between 0.79 and 14.4 rad or rad/s somewhere in the 3 s.
- **With thirteen simulations** every one of the 80 settings still holds another value than its default in at least
  one, and 53 of the 80 in exactly one (`coverage.py`).
- **The friction identification's negative log-likelihood** at three pairs of the arm's viscous and Coulomb friction,
  on a record of 20 s with 20000 readings (`likelihood_at_three_pairs.py`, the pendulum at `f64ae0f`): made twice, the
  three numbers are equal to the last digit, so the comparison before and after a step resolves any change.

```
uv run --no-sync python S/solvers_of.py T/solvers.json T/before/simulation/nmpc-*.json
uv run --no-sync python S/likelihood_at_three_pairs.py T/likelihood.json
uv run --no-sync python S/likelihood_grid_small.py T/grid T/grid.json
uv run --no-sync python S/ekf_settings_act.py T/acts
```

`repeat.sh` runs RunLab inside a memory cap. Without the cap the same comparison is the pendulum's own command,
`furuta run simulation --refly` on copies of the saved files, one process at a time.

## Not checked

- Nothing was built or run in the repository itself, apart from `dump_fields.py`, `coverage.py`, `census.py`,
  `history.py` and the making of the twelve on main.
- The Lab's page was not opened on the copy of design B, and the charts of a repeated simulation were not looked at.
- `sysid.py` and `tune.py` were not run on either copy.
- Step 2.3, the EKF's settings, was not built.
- Whether the twelve repeat to one part in 10⁹ on another computer.
