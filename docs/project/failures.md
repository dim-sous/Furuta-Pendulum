# What went wrong

One entry per incident, oldest first, tagged `F` and a number. What was observed, with its
conditions; then the rule it produced and where that rule lives (`CLAUDE.md`, a test, a skill).
Every tag written here is cited by its rule, and every tag cited is written here
(`test_every_incident_cited_is_written_down_and_has_its_rule`).

## F1 — Git overwrote the developer's private log

- **Observed:** 2026-11-07, `FINDINGS.md` had just been taken out of git and ignored. `git switch main`
  replaced it, without a word, with the old copy `main` still held, and the pull that followed deleted
  it. It was restored from Claude Code's own file history.
- **Rule:** git keeps the log's history: the log is tracked here (`CLAUDE.md`, the table). From 2026-12-23 to
  2027-01-01 it lived in the private notes, with a link to it in this folder. A file that matters is not
  left untracked and ignored in this folder.

## F2 — Parallel NMPC runs took the whole Linux machine down

- **Observed:** 2026-11-08, WSL restarted in the middle of a sweep of 24 runs, 12 at a time, each
  process under a memory cap of its own (4 GB), on 7.8 GB. Every running job was lost and `/tmp` was
  wiped. Likely cause, not measured: several processes compiling the NMPC at once, about 2 GB per gcc.
- **Rule:** a batch runs inside one memory cap for all its processes, at most 6 at a time (`CLAUDE.md`,
  "How we work"). The NMPC also compiles one at a time since, under a lock (`ocp.py`, `_compiled`).
