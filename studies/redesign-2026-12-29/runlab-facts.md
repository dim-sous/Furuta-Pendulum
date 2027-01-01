# Facts established by experiment or by reading the library's source (the lead, 2026-12-28)

Each was run or read by the lead on this machine, RunLab 1.31.0, the project at `5aba62f`. The scripts are beside this file.

## RunLab "parts": a form composed of one Settings class per block (`parts_spike.py`, run)

A part is `param.ClassSelector(class_=Block, default=Block(), label="NMPC", metadata=dict(group="NMPC", needs={"controller": {"in": ["NMPC"]}}))`
inside the form's `Config(Settings)`, where `Block` is itself a `Settings` subclass whose every setting has its own
`metadata["group"]`.

1. Every surface names an inner setting `part.setting` (`nmpc.horizon`), under the heading `"<part label> · <inner group>"`
   ("NMPC · Sampling"). The part's own gate (`needs`) is merged into every inner setting's gate.
2. `--set nmpc.horizon=0.4` with `controller=NMPC` works. With another controller it is REFUSED: "nmpc is set, but nmpc
   applies only when controller is one of ['NMPC'] (it is 'swing-up+PID'); the run would ignore it".
3. A gate between two settings inside one part works (`rate_max` needs `rate`), and a value behind it is refused: "nmpc:
   rate_max=0.01 is set, but rate_max applies only when rate is one of [True] (it is False); the run would ignore it".
4. A gate from inside a part on a setting OUTSIDE the part is impossible: inner gates are checked on the part alone
   (`AttributeError: 'Bad' object has no attribute 'ekf.push'`). A condition between two blocks (the NMPC's "predict with
   the estimated disturbance" needs the EKF's "estimate the disturbance") cannot be a gate; it must be checked where the
   blocks are put together.
5. An unknown name is refused, naming the valid ones ("nmpc: unknown setting 'horizonn' on Nmpc; valid: [...]"); a bound
   inside a part is enforced.
6. A part works alone, with no form: `Nmpc(horizon=1.0)`, `with_overrides(Nmpc(), [("q_pendulum", "10")])`. It is
   immutable ("Constant parameter 'horizon' cannot be modified"); two forms never share one part object.
7. A saved run holds a part as a nested dict (`"nmpc": {"horizon": 0.4, ...}`) and reads back equal.
8. OLD RUN FILES ARE MISREAD AFTER A RENAME. A run saved with flat names (`nmpc_horizon: 1.0`) loads without error under
   the new form and `config.nmpc.horizon` is today's default, 0.5: `from_saved` drops an entry the class has no setting
   for. The Lab's listing (`listed_settings`) shows the stray old entry AND the new name at its default. RunLab has no
   facility for renamed settings (grep for rename/migrate: none). `results/simulation/` holds 62 saved runs today (7
   distinct sets of keys, 80 names in all); `FINDINGS.md` cites runs by name and the developer compares new runs with them.
   So a design that renames settings must say what happens to the saved runs (translate their `config`, or set them aside).
9. An optional number (None) inside a part can be set and emptied again (`none`).

## RunLab's record and command line (source read)

10. A `Record` field may be `dict[str, np.ndarray]`: `_jsonable` writes a dict, `_decode` rebuilds `dict[str, np.ndarray]`
    (`runlab/record/__init__.py`, `_decode`, the `origin in (dict, typing.Dict)` branch). So a record can keep named series
    that it does not declare one by one.
11. Every key of `numbers` must have a `Number` in `number_specs()`, or `save` refuses the record. `series()`,
    `figures()`, `number_specs()` are methods of the loaded record: they run on a record read from a file, when the
    controller object no longer exists. They can read `self.config` and the saved fields, nothing else.
12. `furuta run simulation --refly <run.json> ...` (RunLab's `refly.py`) flies a saved run again from its own settings and
    compares every field with what the file holds (numbers within rtol 1e-9, atol 1e-12; fields marked
    `metadata={"clock": True}`, the name, the provenance and the numbers are left out). Exit 3 and the differences in words
    when it differs; when it matches it rewrites the file with what it lacked. This is a ready-made proof that a change
    of structure moved no value, if the run's settings can still be read (see 8).
13. `furuta settings simulation` prints every setting under its group with its unit, default, range and description:
    one command shows every value, wherever it is declared.
14. A stamp of a record calls `git rev-parse` in the project's ROOT with check=True: a run needs a git repository.

## The NMPC's compile cache (source read; `understand/ocp.md`, section 9.3)

15. The cache's key is a hash of the generated C source. How the settings reach `ocp.problem` (a dict, an object) does
    not change it, as long as the same floats reach the same expressions built in the same order. So a restructuring that
    only changes how settings travel must give the SAME library file name and bit-identical runs.

## Reference runs (`reference_runs.json`, `coverage.py`, run)

16. Twelve short runs (1 to 4 s of simulated time; open-loop, PID, swing-up + PID, NMPC with IPOPT and RTI, with and
    without the EKF) together set ALL 80 settings of today's form off their default at least once (checked by
    `coverage.py` through RunLab). Made on `5aba62f` into `refs/main/simulation/`, they are the "before" for any proof
    by re-flight. One of them, the NMPC with hard limits of +-60 deg on the arm, ends at t = 0.300 s with "IPOPT:
    Infeasible_Problem_Detected", as the saved run `limit60_hard` did on 2026-12-25: a known behaviour, kept as a
    reference of a run that fails.
17. THE PROOF BY RE-FLIGHT WORKS ON THIS CODE (run 2026-12-28): copies of the twelve runs, flown again on the same code
    with `furuta run simulation --refly`, all came back the same (exit 0). For the seven NMPC runs it said only
    "numbers now today's: solve_time_mean, solve_time_max", the two wall-clock numbers. So a closed-loop simulation with
    IPOPT or with the real-time iteration repeats itself within rtol 1e-9 on this machine, and a restructuring that
    claims to move no value can prove it in about one minute. Always fly copies: a matching file is rewritten.

## A record that keeps named series (`record_spike.py`, run 2026-12-28)

18. A record field typed `dict[str, np.ndarray]` is saved and read back exactly, a NaN included, and the charts of a
    LOADED record can be made from the dict's names. So a block can hand over values by name, and the record can keep
    them without one declared field per value.
19. A second dict field marked `metadata={"clock": True}` is left out of the re-flight's comparison: the home for
    wall-clock values such as the CPU time of each OCP.
20. The re-flight finds a named series that moved ("log.iterations: largest difference 1e-06 at [2]") and one that is
    gone ("the re-flight has none"). It does NOT report a named series that was added.
21. THE RE-FLIGHT IS BLIND TO A FIELD THAT ONLY THE OLD FILE HAS. `compared` walks the fields of today's record class;
    a field of the saved file that the class no longer has is not compared and nothing is said. The same holds for
    settings: only names in both are compared. So an increment that renames or moves RECORD FIELDS cannot be proved
    by the re-flight alone; it needs a comparison that maps each old field to its new place (a few lines of numpy with
    the same tolerances), or it keeps the old field names.
22. A new root file is not importable by the installed commands until `pyproject.toml`'s `py-modules` lists it and
    `uv sync` has run: the editable install holds a fixed table of the ten module names (bench report, risk R1; the
    file `.venv/lib/python3.13/site-packages/__editable___furuta_pendulum_0_1_0_finder.py`). `uv run pytest` finds new
    files anyway only if pytest's rootdir is on the path; to be tried in the prototype.

## Two more experiments (run 2026-12-28)

23. A GATE CANNOT NAME A SETTING INSIDE A PART, from anywhere (`gate_spike.py`): a setting at the top of the form with
    `needs={"ekf.push": {"in": [True]}}` makes every `Config()` fail with "AttributeError: 'Config' object has no
    attribute 'ekf.push'". With fact 4: in RunLab 1.31.0 a condition that spans two blocks cannot be a gate, wherever
    the gated setting is declared. (RunLab is the developer's own library; a gate on a dotted name would be a change
    to RunLab, which is not part of this job.)
24. "PID" ALONE AND "swing-up+PID" ARE THE SAME CLOSED-LOOP SIMULATION WHEN THE PENDULUM STARTS INSIDE THE HAND-OVER
    ANGLE (`pid_vs_hybrid.py`): from 170 deg with the true state, and from 165 deg with the EKF, a disturbance of 20 mN m
    and a step of the arm's reference, the states and the inputs are identical sample by sample (np.array_equal). From
    150 deg and from 120 deg the PID alone never brings the pendulum upright and the hybrid does. So removing "PID" as a
    choice loses only closed-loop simulations in which the PID alone fails (and those in which a disturbance pushes the
    pendulum beyond the hand-back angle, where the hybrid swings up again). `tune.py` still needs the PID law as a
    function (`control.pid_step`, `control.pid`, `control.GAINS`: tune.py lines 39, 49, 68, 74).

## The form today (`uv run furuta settings simulation`, 2026-12-28)

80 settings in 10 groups: Run 3 (controller, sees, duration), Initial state 4, Reference 2, Open-loop input 5,
Disturbance 3, PID 6, Swing-up 3, NMPC 27, EKF 12, Plant 15.
