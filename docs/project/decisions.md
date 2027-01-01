# Decisions

One entry per decision, newest first: the date it was taken, the decision, who stated it, the
reason where one was given, and where it lives. A measured number stays where it was measured: an
entry points to it and does not copy it. Changing where a kind of information lives (the table at
the top of `CLAUDE.md`) is an entry here.

The entries before 2026-12-23 were gathered that day from the earlier `CLAUDE.md`, the log and
Claude's notes, with the dates written there.

## 2027-01-01 — The notes live in this repository, and are public as it is

- **Decision:** where the work stands, the events with no pull request, the log of results and the scripts of its
  investigations live here: `docs/project/status.md`, `docs/project/log.md`, `FINDINGS.md` and `studies/`. The plans
  that wait came with them, to `docs/project/`. The status is rewritten in the branch and lands with its pull request,
  so a result, its study folder and the status are one pull request, with the code if any changed. The linter leaves
  `studies/` out: a study's scripts are the record of an investigation and stay as they ran (ruff found 746 findings
  in them that day and none in the rest of the repository). RunLab's check of a project's imports leaves `studies/`
  out as well: seven scripts of `studies/redesign-2026-12-29/` read RunLab's internals of their day, which that check
  refuses, so the bench's test gives it all of the repository but `studies/`. How to talk to the developer, the
  developer's terms and the `notes` plugin stay in dim-sous/project-notes, which every project shares. This ends the
  private home of the log and of the status (2026-12-23, "The common format", which stays as written below) and the
  link to the log in this folder (`failures.md`, F1).
- **Stated by:** the developer, 2027-01-01. First: "why did we decide to house all notes in project-notes? i am
  starting to think it was not a good idea". Then, asked what in the notes has to stay private: "Nothing AND the same
  goes for my other projects. If a project is public (or private) then all its documentation can be public (or
  private)". The places in this repository, the linter's exclusion and leaving the earlier history behind were
  proposed by Claude and agreed to the same day. That RunLab's check leaves `studies/` out too was not in the
  proposal: Claude found the need while building and chose it, as the only way that keeps the scripts as they ran.
- **Why:** with the notes in another repository, every code change needed git steps in two repositories, a result was
  kept away from the code that it measures, and GitHub's check never read the log. The other repository was there
  because the log holds the developer's own exercises and this repository is public; the developer lifted that.
- **Where:** `CLAUDE.md`, the table; `pyproject.toml`; `tests/test_bench.py`; `README.md`, "Project layout";
  `failures.md`, F1. The files arrived as they were in project-notes at its commit `8e886e4`; their history before
  that is there.

## 2026-12-31 — An NMPC or EKF setting of the form has its home in its declaration, in `bench.py`

- **Decision:** the value of an NMPC or EKF setting of the form, and the reason for it, are typed once: in the
  setting's declaration in `bench.py`. The dict `NMPC` of `config.py` is gone, and the dict `EKF` keeps only the
  friction of the EKF's model. The options of the NMPC's solvers, which the form does not show, stay in `config.py` as
  `NMPC_OPTIONS`, and so does every other parameter and setting. The row "Every parameter and setting, with its
  source" of `CLAUDE.md`'s table names both homes. The NMPC's settings moved with step 2.2 of issue #41, the EKF's with
  step 2.3.
- **Stated by:** the developer. On 2026-12-28 the developer ticked "config.py's rule", the permission that the NMPC's
  values may leave `config.py`, and on 2026-12-29 chose the design that uses it: "B now". That the row changes with
  step 2.2 is on the design page, under "Decided by the developer". The wording of the row is Claude's, and it is
  narrower than the row which that page proposed: the PID's settings, the simulated plant's and the defaults of a
  closed-loop simulation stay in `config.py`. On 2026-12-31 the developer agreed to the specification of step 2.3,
  which moves the EKF's settings: "Agreed, build it now".
- **Why:** the name of an NMPC setting was typed in four places besides the line that uses it, and a setting left out
  of the mapping between the form and the OCP ran with the value of `config.py`, without a word. The designs compared
  and the other reasons are on the design page.
- **Where:** `docs/design/02-the-nmpc-settings.md`; `bench.py`, the declarations `nmpc_` and `ekf_` of `Config` and
  the function `settings`; `nmpc.py`; `estimator.py`; `config.py`, `NMPC_OPTIONS` and `EKF`; `CLAUDE.md`, the table.

## 2026-12-29 — The developer does not learn design here; Claude designs and builds

- **Decision:** this project is no longer where the developer learns software design. The design work goes on, and it
  is Claude's: Claude proposes each design on its page in `docs/design/`, with the designs compared and the
  specification with its checks, and writes the code once the developer has agreed to the page. The developer judges
  what the result does: its maths, its results and its performance, never its code. The developer writes no piece by
  hand, and there are no tasks: the open issues are ordinary work. It replaces the entry of 2026-12-27 below, "The
  developer designs; Claude builds". Three things of that entry stay: the code in the root is redesigned in place, by
  its open issues; a design has its page in `docs/design/` and is not written again here; the git steps are the
  developer's. The table of `CLAUDE.md` loses the row of the developer's tasks, and its row of the design pages no
  longer says "one page per task, the developer's". For issue #41 the developer's answers on
  `docs/design/02-the-nmpc-settings.md` stand, except the piece written by hand: Claude builds steps 2.2 and 2.3 whole,
  each when asked, and makes check 7 on a copy outside the repository. That design was Claude's, on the developer's
  word of 2026-12-28: "for this first design attempt, i am gonna give the reins to you".
- **Stated by:** the developer, 2026-12-29: "i dont think i can learn here. Lets clean up and wrap up. Keep the preject
  what it is: a state-of-the-art codebase/project for controlling a furuta pendulum with different controllers,
  state-of-the-art meaning using existing tools instead of reinventing the wheel and proper, validated mathematical
  work whether that may be robotics, ml or smth else . This project is not a testing ground for me to learn code system
  design. I will learn that outside of here". Asked what happens to step 2.1: "removing the
  developer-learns-how-to-design does not mean that the codebase should not have a good design nor that the design work
  so far is unwanted nor that it has stopped. It only means that i cant do it". Asked about the rest of issue #41, the
  developer chose that Claude builds it later; asked about the learning material, that it moves out of the pendulum's
  notes. Asked who makes the git steps of that day's work, the developer chose Claude, this once, with one pull request
  that holds step 2.1 of issue #41 and these documents together.
- **Why:** the developer, earlier that evening: "i think we are drifting from the goal. Me learning code system
  design". And on three questions about the design just chosen, each answered against the page: "thats because i
  guessed. I am still learning how to design and i still have a rough idea of what a good design is".
- **Where:** `CLAUDE.md`, the table and "How we work"; `README.md`, the row of `docs/design/`; `docs/design/README.md`;
  `docs/design/02-the-nmpc-settings.md`, "Decided by the developer"; project-notes: `how-we-work.md`,
  `furuta/status.md`, and the folder `learning`, which holds the task list and the account of how the design of
  issue #41 was made.

## 2026-12-28 — Task 1's drawing, page and git steps were Claude's, this once

- **Decision:** for task 1, the map, Claude laid out the developer's sketch in rows and drew the map read from the code
  beside it, wrote the page from the developer's answers to its questions, and made the git steps. The rules of the
  entry below are not changed by it: the page says which of its lines are Claude's. Task 2 goes "in incremental
  steps".
- **Stated by:** the developer, 2026-12-28. On the drawing: "Lets break the instructions a little bit. Fix up my sketch
  and add next to it the correct one so i can compare". On the page: "in chat, guide me with questions. Writing a page
  on my own will not work yet", and then "write the page for me from this chat". Asked who closes the task, git steps
  named: "you do all".
- **Why:** "Task 1 might have been a bad idea (or a bad design decision) given the fact that I DONT KNOW HOW TO DESIGN
  SOFTWARE. my only guide is "simple, minimal, modular, flexible" but that is the result, not what made the result".
  The task asked for a map and gave no way to read on it what a change costs.
- **Where:** `docs/design/01-the-map.md`; project-notes: `how-we-work.md`, "Where the developer designs and Claude
  builds", the line of 2026-12-28.

## 2026-12-27 — The developer designs; Claude builds

- **Decision:** the developer owns each task's problem, requirements, choice of design, specification with its checks,
  review and merge, and writes one small piece of its code; Claude writes the rest. The code in the root is redesigned
  in place, by its open issues, and is no longer frozen; the folder `manual` and the lock on `.py` files are gone. The
  table of `CLAUDE.md` gets one row: a task's design is on its page in `docs/design/`, and is not written again here.
  Of the two entries below, two things stay: the git steps are the developer's, and the tasks have their row in the
  table. Three are not decided: who builds the pipeline, whether C++ follows, and whether a safety net of frozen runs
  comes before the first redesign (project-notes, `furuta/status.md`). The rest of the two no longer holds.
- **Stated by:** the developer, 2026-12-27, after writing two pieces by hand: "I can code, what i cant do is design. And
  design will make my projects better, my results better, my career better." On their own code: "Okay, i will write
  some". Asked what to build on, the developer chose to redesign the old code; asked where the design pages go, this
  repository.
- **Why:** the tasks trained writing code from a blank file, which was not what held the developer back; vocabulary, the
  existing tools, design and the direction of an LLM were.
- **Where:** `CLAUDE.md`, the table and "How we work"; `docs/design/README.md`; `.claude/settings.json`; project-notes:
  `how-we-work.md`, "Where the developer designs and Claude builds", and, in its folder furuta, `tasks.md`.

## 2026-12-27 — The developer's tasks go the whole way to `main`; how code is built is trained on purpose

- **Decision:** the rule of the entry below widens. The git steps of this project are the developer's: branch, commit,
  push, pull request, merge; Claude makes no git write here, and a document that Claude edits is committed by the
  developer. The pipeline is the developer's, built from an empty file by tasks of its own; Claude's
  `.github/workflows/checks.yml` is an answer key like Claude's code, and stays until the developer's pipeline does what
  it does. Once a piece of the developer's passes, the developer reviews Claude's version of it. How code is built is
  trained on purpose: format is decided by a tool in the developer's pipeline; every review goes in the order of
  Google's guide for reviewers, the design first; about every third or fourth task changes a requirement on a piece
  already merged; a design note of a few lines comes before a bigger piece. Once the base passes in Python (the model,
  the simulation loop, one controller), the developer writes the same pieces again in C++.
- **Stated by:** the developer, 2026-12-27, asked which of the git steps, the pipeline and the review join: "all three
  but i have not yet seen any mention of code structure, shape and/or format". Asked in turn, the developer chose the
  four ways of training it, and C++ after the Python base.
- **Why:** the sources read on 2026-12-27 judge code by its reader and by its next change, and leave format to a tool.
  Google's guide for reviewers: "The most important thing to cover in a review is the overall design"; "On matters of
  style, the style guide is the absolute authority." *Software Engineering at Google*, chapter 1: "Software engineering
  is programming integrated over time." Here no formatter was ever set up: ruff's, with its default settings, would
  rewrite 14 of this repository's 19 Python files.
- **Where:** `CLAUDE.md`, "How we work"; project-notes: `how-we-work.md`, "Where the developer writes the code", and,
  in its folder furuta, `tasks.md`.

## 2026-12-27 — The developer writes the code; Claude writes none of it

- **Decision:** from this day the developer writes every line of this project that is merged: source, tests and
  configuration. Claude writes none of it and gives no solution to a task. The developer writes the pendulum again from
  a blank file, in a folder of their own beside Claude's files, one task per sitting. Claude's files are the answer key:
  frozen, called by the developer's tests for the numbers a piece must reproduce, and deleted when the developer's
  version does what they do. Their 14 open issues (#13, #20, #24, #26, #35, #37, #39 to #43, #45 to #47) stay open as
  notes for the developer's version; none is fixed in Claude's files. Claude cuts the tasks, gives hints in steps when
  asked, reviews what the developer wrote, runs the checks and writes the notes. `.claude/settings.json` refuses Claude's
  edits to `.py` files; it does not cover shell commands, which the rule covers. The table of `CLAUDE.md` gets one row,
  the home of the tasks. It replaces "Claude writes the code" in the entry of 2026-12-23 on RunLab, and the plan for
  issue #39, of which nothing was built.
- **Stated by:** the developer, asked to choose the design of issue #39: "You are never again writing code for me in
  this project. You can help with other ways." And: "I need to regain ownership of my projects". Asked in turn, the
  developer chose: to write the pendulum again; hints in steps and never the answer; the same repository and a new
  folder; the lock; this project first.
- **Where:** `CLAUDE.md`, "How we work" and its table; `.claude/settings.json`; project-notes: `how-we-work.md`, "Where
  the developer writes the code", and, in its folder furuta, `tasks.md`.

## 2026-12-26 — One OCP, any solver

- **Decision:** the NMPC's OCP is written once, in `ocp.py`, with no solver in it. A solver is an entry of one list,
  `SOLVERS`: it takes the OCP and gives the plan. The real-time iteration's QP is derived from that OCP by CasADi, and so
  are the matrices of the LQR behind the terminal cost; nothing of the OCP is written a second time. The controller,
  `control.nmpc`, keeps the sampling, the references and the records, and never asks which solver it has. The real-time
  iteration now takes every setting of the OCP, the terminal constraint included, with no rule of its own for any of
  them: where it fails, it fails as every OCP does, with a failed check. It replaces, in the entry below, "The settings
  it does not have yet are refused."
- **Stated by:** the developer, on finding the OCP written once for IPOPT and once more, by hand, as the QP: "Why is the
  solver tied with the ocp? The shape and form of the ocp should not matter whether I use ipopt, gurobi or smth else."
  And: "Two solvers do not require two controllers or two OCPs the same way we dont have a different copy for each
  different constraint set." Asked what to do with the other places of the same kind that a search then found, the
  developer chose to file them as issues (#39 to #43) and to take the OCP first. On the terminal constraint, which the
  branch at first had the real-time iteration refuse because its Hessian has none of a constraint's curvature: "Ideally,
  the code and work flow should be the same and errors should be loud. If RTI fails with terminal constraint on then
  that's fine. I prefer it over adding a hyper specific rule".
- **Why:** a new constraint or term of the cost was written in up to six places, and a second solver had brought a second
  copy of the OCP that lacked six of its settings.
- **Where:** `ocp.py`; `control.py`, `nmpc`; `config.py`, `NMPC["options"]`; `bench.py`; `tests/test_nmpc.py`;
  `docs/math.md`, section 10. What was measured is in `FINDINGS.md`, 2026-12-26.

## 2026-12-26 — The NMPC can use the real-time iteration

- **Decision:** a second solver for the NMPC, the real-time iteration: the first OCP to convergence with IPOPT, then one
  Gauss-Newton SQP iteration at each sampling instant, its QP solved by the HPIPM inside CasADi. It reopens the entry of
  2026-11-07, "solved to convergence at every sample": that stays the default and the reference. A QP that is not solved
  ends the run, with no fallback. The settings it does not have yet are refused. It is the second step on the NMPC's CPU
  time (issue #26).
- **Stated by:** the developer, "Aim for real time", then choosing HPIPM in CasADi over acados, which needs an
  installation of its own that GitHub's check would have to build. After the measurements, the developer chose to finish
  it with its limit written down (it keeps a poor first plan, as from 90° with the terminal cost on), and to give the
  terminal cost an issue of its own, #37. The limit stands in the setting's description, which `furuta settings` prints
  and the Lab's form does not show, and in `docs/math.md`.
- **Where:** `control.py`, `nmpc` and `_one_iteration`; `config.py`, `NMPC`; `bench.py`; `tests/test_nmpc.py`;
  `docs/math.md`, section 10. What was measured is in `FINDINGS.md`, 2026-12-26.

## 2026-12-26 — The energies are written by hand

- **Decision:** the kinetic and potential energy are written by hand, in their short form; CasADi still derives the
  equations of motion from them. The derivation from the rotation matrices, which the code used before, is now the
  test that holds them. It is the first step on the NMPC's CPU time (issue #26): the OCP, IPOPT and solving to
  convergence stay as they are.
- **Stated by:** the developer, choosing from options, over writing the equations of motion by hand and over changing the
  solver first; and "time it first".
- **Where:** `model.py`, `_energies`; `tests/test_model.py`; `docs/math.md`, section 1. The times are in `FINDINGS.md`,
  2026-12-26.

## 2026-12-26 — GitHub runs the gate

- **Decision:** GitHub runs `uv run pytest` on every pull request to `main` and every push to it, after RunLab's own
  workflow. `main` takes a change only through a pull request whose check has passed. The check does not run the NMPC,
  whose first run compiles for 2 minutes and takes 2 GB, so a green one says nothing about it.
- **Stated by:** the developer, picking issue #22 from options, and blocking over only showing the mark.
- **Where:** `.github/workflows/checks.yml`; the blocking is a setting of the repository on GitHub, the protection of the
  branch `main`.

## 2026-12-26 — The 3D scene has solid bodies and one fixed scale

- **Decision:** the scene draws the arm, the pendulum and the motor post as solid bodies on a floor, at one scale for all
  its frames. It stays a plotly figure. The post, the floor and the thickness of the bodies are only drawn: they are no
  dimension of the plant.
- **Stated by:** the developer, choosing from options, over fixing the scale and keeping the thin lines (issue #25).
- **Where:** `viz.py`, `scene`.

## 2026-12-25 — The NMPC's terminal cost is on by default, β = 1

- **Decision:** the default NMPC adds the LQR's cost to go from the last predicted state, with weight 1; the terminal
  constraint stays off. It settles a step of the arm sooner and with less overshoot, for a little more lean after a tap
  and a little more torque noise (`FINDINGS.md`, 2026-12-25). NMPC runs saved before this have β = 0; started again from
  the form, they take β = 1.
- **Stated by:** the developer, choosing from options after seeing the runs of the arm step and of the taps.
- **Where:** `config.py`, `NMPC`, `terminal`; `docs/math.md`, section 10.

## 2026-12-25 — The NMPC can predict with the estimated disturbance; it stays off

- **Decision:** where the EKF estimates the disturbance, the NMPC can predict with it, fading as the filter expects, by a
  switch of its own. It is merged switched off: in the runs made it brought more torque noise and no clear gain after a
  tap (`FINDINGS.md`, 2026-12-25). It is kept for a better estimator of the disturbance.
- **Stated by:** the developer, choosing from options: the fading form and the separate switch; and, after seeing the
  runs, "Merge it, off" over dropping the code.
- **Where:** `control.py`, `nmpc`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, sections 7 and 10.

## 2026-12-25 — A terminal cost and a terminal constraint for the NMPC

- **Decision:** the NMPC can add β times the LQR's cost to go from the last predicted state, and can ask that state to
  lie in the set V_f ≤ c, with c computed from the torque's limits. Both are off by default, and β stays 0 until the
  five settings are merged, since each branch is checked against the default run; whether β = 1 becomes the default is
  decided after that. This reopens the entry of 2026-11-07, "One NMPC, alone, from hanging to balanced", which had
  chosen the stage cost alone.
- **Stated by:** the developer, choosing from options: the set rather than a fixed end point, its level computed; and,
  after seeing the runs, β = 0 for now.
- **Where:** `control.py`, `nmpc` and `_terminal`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, section 10.

## 2026-12-25 — Limits on the NMPC's outputs, hard or soft

- **Decision:** the NMPC takes a lower and an upper limit on each angle, none by default. They are hard, or, with one
  switch for all of them, soft: the angle past a limit is weighed linearly (ρ1) and squared (ρ2). ρ1 is 100,000 1/rad,
  above the largest Lagrange multipliers measured with hard limits on the arm; ρ2 is 1/(1°)². A hard limit that leaves
  the problem without a solution ends the run, as any solve that does not converge.
- **Stated by:** the developer, choosing from options: both angles, both terms of the penalty, and ρ1 after seeing the
  measured multipliers.
- **Where:** `control.py`, `nmpc`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, section 10.

## 2026-12-25 — The arm follows a reference

- **Decision:** a run can step the arm's reference, from 0 to an angle at a set time, and every controller with feedback
  follows it. The NMPC predicts with the present reference over its horizon; a switch, off by default, gives it the
  future values instead.
- **Stated by:** the developer, choosing from options: the PID and the NMPC both, so that they are compared on the same
  task; the preview as a switch.
- **Where:** `config.py`, `REFERENCE` and `NMPC`; `control.py`; `bench.py`; `docs/math.md`, sections 3 and 10.

## 2026-12-25 — Five more settings for the NMPC, one branch each

- **Decision:** the NMPC gets, in this order, weights on the angular velocities, an arm reference, limits on the
  outputs, a terminal cost and constraint, and the disturbance that the EKF estimates. Each is off by default and
  must leave the default run unchanged. It goes on from the three steps of 2026-12-23, below: the terminal cost is
  computed from the weights and the reference, so it comes after them. The solver that does not converge (#20)
  waits; the CPU time is an issue of its own (#26).
- **Stated by:** the developer: "forget step 1, it is just an observation, there is no clear plan to fix it yet.
  Lets plan and build steps 2-6"; the order chosen from options.
- **Where:** the first, `control.py`, `nmpc`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, section 10. The
  others come with their branches.

## 2026-12-23 — The NMPC's weights are typed as weights

- **Decision:** the form and `config.NMPC` hold the cost's weights themselves (Q_α, Q_θ, R, RΔ), no longer the
  largest acceptable value each was made from. A weight of 0 switches its term off. The defaults are the same
  weights as before, to six digits. The PID's tuner keeps its largest acceptable values.
- **Stated by:** the developer, of the fields before: "it is not clear what these are", "where are the weights
  of the norms in the objective function?"; chosen from options.
- **Where:** `control.py`, `nmpc`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, section 10. A run saved
  before still loads; started again from the form, it takes the default weights.

## 2026-12-23 — The NMPC gets the classical settings, in three steps

- **Decision:** the NMPC takes the settings of a classical MPC: first a control horizon and lower and upper
  limits on the input and on its rate; then limits on the outputs, hard and soft; then a terminal cost and
  constraint. Every new constraint starts switched off, so a run changes only when one is used. Horizons
  are in seconds, rates in N m per sample; a weight is typed as the largest acceptable value of what it
  weighs, under the weight's name (Q, R, RΔ) (changed by the entry above). The input's limits stay inside
  the torque cap that every controller shares.
- **Stated by:** the developer, who found the MPC "to lack classical configurations and names"; the units,
  the way weights are typed and the three steps chosen by them from options.
- **Where:** `control.py`, `nmpc`; `config.py`, `NMPC`; `bench.py`; `docs/math.md`, section 10.

## 2026-12-23 — The Lab names things by their role in the control loop

- **Decision:** charts and numbers are grouped as Outputs, States, Inputs, Disturbance, Energy, Estimation
  and Solver (numbers also as Checks), as in the developer's DeePC project, and carry the standard terms of
  control ("Settling time (±2°)" for "Within 2° of upright for good"). The form uses the same terms. The
  tap has a chart of its own, under Disturbance. The NMPC's settings keep their names until its
  constraints are added.
- **Stated by:** the developer, of the names before: they "feel off"; the new ones approved from a list.
- **Why:** the groups before mixed physics, a check and code modules, and the numbers were sentences.
- **Where:** `bench.py`. The keys a run is saved under are unchanged, so old runs still load; beside others, one
  can keep a number's old words until it is made again.

## 2026-12-23 — The project moves onto RunLab

- **Decision:** the simulation is a piece of the developer's bench library, RunLab. Its Lab replaces
  `run.py`'s list of experiments, the figures, the overlays and the videos; the motion is a 3D scene
  played on the page. A run sets anything the experiments used, and the simulated pendulum itself, with
  a new setting, the motor's strength; a changed pendulum leaves the controllers' and the EKF's model as
  it is. Torques are typed in N m, the tap's too. Not settable from the page: the torque cap, the sample
  time, IPOPT's options, and what `tune.py` and `sysid.py` use. The developer decides what the page
  shows, Claude writes the code.
- **Stated by:** the developer, knowing that it contradicted the `CLAUDE.md` of the time.
- **Where:** `bench.py`; `config.py`, `RUN`, `TORQUE`, `TAP`; `tests/test_bench.py`.

## 2026-12-23 — The common format: one home for each kind of information

- **Decision:** `CLAUDE.md` opens with the one-home table of the developer's personal projects.
  `METHODS.md` became `docs/math.md`; this file and `failures.md` are new; where the work stands and
  the ideas for later went to the private notes. The code stays in flat files in the root. The
  document tests came with it, which ends "no test suite": they check the documents and the linter,
  not the simulation.
- **Added to the table:** a row for the private log, `FINDINGS.md`, which the format has no place for.
  It holds the developer's own exercises and this repository is public, so it stays in the notes.
- **Stated by:** the developer, 2026-12-11, for every personal project (project-notes, its
  decisions); 2026-12-23, for this one, the log's home and the ideas list asked on their own.
- **Why:** in the developer's words, the format is there "to make minimal but accurate, fast and
  necessary edits to documents to avoid wasting time and losing focus".
- **Where:** the table at the top of `CLAUDE.md`; `tests/test_conventions.py`.

## 2026-12-23 — The learnt pendulum length stays off

- **Decision:** the EKF can learn the pendulum's length and the NMPC can predict with it, but
  `config.EKF["length"]` is off unless a run turns it on.
- **Stated by:** the pull request (#15), merged by the developer.
- **Why:** it helps when the length is what is wrong, and hurts when the motor or the mass is: the
  filter then blames the length. The same test with the NMPC has not been run.
- **Where:** `config.py`, `EKF`; `docs/math.md`, section 7.

## 2026-12-23 — The EKF uses the standard update again

- **Decision:** a reading is the angle plus white noise of the rounding error's variance; $Q_c$ is the
  one number tuned. It replaces the update that conditioned on the encoder's count (2026-11-07), and
  the check that came with it is gone.
- **Stated by:** the pull request (#14), merged by the developer.
- **Why:** the earlier update claimed too little error, failed its own check under the NMPC and lost
  the pendulum after a 20 mN m tap.
- **Where:** `estimator.py`; `docs/math.md`, section 7.

## 2026-11-08 — The EKF's push state stays off

- **Decision:** an unknown push on the pendulum's joint can be a state of the EKF, but
  `config.EKF["disturbance"]` is off unless a run turns it on.
- **Stated by:** the pull request (#12), merged by the developer.
- **Why:** tried against taps, no setting worked for both controllers. Not tried again since the
  update changed (2026-12-23).
- **Where:** `config.py`, `EKF`; `docs/math.md`, section 7.

## 2026-11-08 — Reference material stays out of git

- **Decision:** papers and literature digests are kept in a `references` folder that git ignores.
- **Stated by:** the developer.
- **Where:** `.gitignore`.

## 2026-11-07 — One NMPC, alone, from hanging to balanced

- **Decision:** one law swings up and balances: no energy swing-up, no PID, no switching. Its cost is
  the PID tuner's, periodic in both angles, plus the change of torque; no terminal cost or
  constraint; solved to convergence at every sample with the exact Hessian. It was built from
  balancing up to the swing-up, one harder start at a time (2026-11-08).
- **Stated by:** the developer, 2026-11-07 and 2026-11-08, choosing the stage cost alone over a
  terminal LQR cost, and the penalty on the change of torque.
- **Where:** `control.py`, `nmpc`; `docs/math.md`, section 10.

## 2026-11-07 — A parameter is never chosen to fit the computer

- **Decision:** horizons, sample times and grids are chosen on their merits, and the computation is
  then made to fit. A 10 s run in about 2 minutes is a wish, not a limit (2026-11-08).
- **Stated by:** the developer: "the device specs should and must not limit us in choosing parameter
  values".
- **Where:** `CLAUDE.md`, "How we work".

## 2026-11-07 — Controllers are compared whole, under one torque cap

- **Decision:** every controller's torque is capped at 0.05 N m, about what the real motor gives at
  10 V, and controllers are compared on the same task. A combination is named as one. The plant itself
  has no limit.
- **Stated by:** the developer.
- **Where:** `config.MAX_TORQUE`; `docs/math.md`, section 1.

## 2026-11-07 — The EKF's arm friction is the identified one

- **Decision:** the EKF uses the viscous and Coulomb friction found from the steady speeds (step 1),
  not the maximum-likelihood estimate through the filter (step 2a).
- **Stated by:** the pull request (#11), merged by the developer.
- **Why:** the likelihood is biased by the filter itself.
- **Where:** `config.FRICTION_ID`; `docs/math.md`, sections 8 and 9.

## 2026-11-07 — Results never go in the README

- **Decision:** results, sweeps and investigations go to the private log, with their date and
  conditions. The README changes only when what the project is, or how it is used, changes.
- **Stated by:** the developer.
- **Where:** the table at the top of `CLAUDE.md`.

## 2026-11-06 — A failed check does not stop a run

- **Decision:** a run that fails a check is still saved and drawn, up to the moment it blew up if it
  did. The run says in words what failed and counts it (on its figure, in red, before the move onto
  RunLab). A mistake in the settings still stops it.
- **Stated by:** the developer: the plots are how they debug.
- **Where:** `run.py`, `bench.py`; `README.md`, "Checks".

## 2026-10-31 — The project grows one increment at a time

- **Decision:** the developer picks each increment; there is no plan of stages in the repository. The
  code is the simplest that works, and the maths is exact.
- **Stated by:** the developer.
- **Where:** `CLAUDE.md`, "How we work".
