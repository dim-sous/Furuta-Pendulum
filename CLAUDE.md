# Furuta Pendulum — a rotary inverted pendulum, simulated from first principles

What it is, how to run it and how it is laid out: `README.md`. A toy project: it will never ship.
Only advisory rules live here; a checked rule lives in its test. A rule cites what holds it: an
incident in `docs/project/failures.md` (tagged `F` and a number), a decision, or a test.

## Where things go: one home each

| Kind | Its one home |
|---|---|
| Where the work stands; what waits for the developer; what is left | dim-sous/project-notes (private), `furuta/status.md` |
| Finished work | the pull requests and `git log --first-parent` |
| Events with no pull request | dim-sous/project-notes, `furuta/log.md`, one line each |
| The developer's exercises; each investigation, dated, with its conditions | dim-sous/project-notes, folder furuta: `FINDINGS.md`. On the developer's computer this folder holds a link to it, which git ignores `[F1]` |
| The developer's tasks, and what came of each | dim-sous/project-notes, folder furuta: `tasks.md` |
| How to talk to the developer | dim-sous/project-notes, `how-we-work.md` |
| How to work here | this file, its length held by `test_claude_md_stays_within_its_heft_budget`; a checked rule in its test; a procedure in a skill (the `notes` plugin's) |
| What it is, how it works, how to run it | `README.md`; each equation with its source in `docs/math.md` |
| Every parameter and setting, with its source | `config.py` |
| Decisions and why | `docs/project/decisions.md` |
| What was measured | the run's record, `results/simulation/<name>.json`; what it showed, in `FINDINGS.md` |
| What went wrong | `docs/project/failures.md`; a rule cites its incident |
| Plans | the plan file: the work in progress; gone when merged |
| The project explained | dim-sous/project-notes, `furuta/explained.html`, made when asked (`/notes:explain`) |
| Claude's memory | facts about the machines only |

Changing this table is a decision, entered in `decisions.md`. Every session reads `status.md` first
(the `notes` plugin shows it; a cloud session attaches dim-sous/project-notes), or says at the
start that it cannot reach it. A branch ends with `/notes:close-branch`.

## How we work

- Python through uv only. The gate is `uv run pytest`: the documents, the linter, the energies written by hand, the
  NMPC's OCP and its real-time iteration on one OCP, and a few short runs through the bench. It does not check a run's
  physics or run the NMPC in closed loop, so a change to the code is proved by runs made before and after it, compared.
- One branch per gap, landed through a PR with a merge commit; never squash or rebase. The git steps are the
  developer's own: Claude makes no git write here.
- **The developer writes the code; Claude writes none of it** (the developer, 2026-12-27, `docs/project/decisions.md`):
  no source, no test, no configuration, no pipeline file, no solution in chat. The rule and its routine are in
  project-notes' `how-we-work.md`, "Where the developer writes the code"; `.claude/settings.json` refuses Claude's
  edits to `.py` files.
- The developer writes the pendulum again from a blank file, in a folder of their own (the root's flat files are
  Claude's), one task per sitting, each landed by their own pull request. Claude's files and Claude's pipeline are the
  answer key: frozen, called by the developer's tests for their numbers, reviewed by the developer once their own piece
  passes, deleted when the developer's version does what they do. Their open issues stay open as notes for that version.
- Claude cuts the tasks, gives hints in steps when asked, reviews with the design first, and runs the checks. Format
  is decided by a tool in the developer's pipeline. A task ends when its check passes and its review is answered.
- Minimal code: the simplest structure that works, flat files in the root, a file created only when
  the work needs it, no abstraction for a feature that does not exist yet.
- No corners cut on the maths: exact, full-fidelity formulations. Simplifying it is the developer's
  call, never a default. A method changes `docs/math.md` with it.
- A parameter is chosen on its merits, never to fit the computer; make the computation fit instead.
- Several NMPC runs at once go inside one memory cap for the whole batch, at most 6 at a time:
  `systemd-run --user --scope -p MemoryMax=4500M -p MemorySwapMax=0 …`. `[F2]`

## What protects the results

- Evidence over judgement: you are a programming assistant, not a scientist. Reproduce the cited
  reference, quote a named source, or say "I don't know; here is the experiment" and run it.
- Every number comes with its conditions: controller, what it sees, start, tap, and every setting off
  its default.
- Controllers are compared whole, on the same task, under the same torque cap (`config.MAX_TORQUE`).
  A hybrid is named as one ("energy swing-up + PID").
- The truth stays outside the models: the plant keeps its Stribeck friction, which neither the EKF nor
  the NMPC has. A test with the truth inside the model says so.
- A failed check stops nothing and hides nothing: the run is saved, says what failed and counts it.
- A comment is a function's doc with units, a citation, or a decision with its observed consequence.
- SI units and radians in the code; degrees in figures.
