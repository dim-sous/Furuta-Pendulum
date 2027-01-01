# The scripts behind FINDINGS.md's three entries of 2026-12-26 on branch `one-ocp`

They ran in a scratch folder, against the branch before its commit and against a copy of `main` at `220b26f` made with
`git archive`; the paths inside them are that scratch folder's. Their saved simulations (55 MB) are not kept.

- `the-ocp-alone/`: one OCP, old code against new (`same.py`), the SQP step repeated against IPOPT (`why.py`, `tol.py`,
  `tol2.py`), its contraction rate with and without the terminal constraint (`rate.py`), deliberate mistakes (`mutate.py`).
- `closed-loops/`: closed loops with state feedback, old against new (`one.py`, `read.py`), the SQP step and the QPs
  compared (`step_*.py`, `exact.py`, `oldexact.py`, `qpstat.py`), the floor (`floor_jobs*.txt`), output feedback and
  CPU time (`rti-run.py`, `ekf_job.sh`), where the CPU time goes (`prof.py`, `loopprof.py`, `ipprof.py`, `feval.py`,
  `parts.py`, `penalty.py`, `split.py`).
- `stress-test/`: the cases (`cases.py`), one closed-loop simulation (`run.py`, `job.sh`, `jobs.txt`), the tables
  (`table.py`, then `report.py` -> `report.md`; `cputime.py` -> `cputime.md`; `inf.py` -> `inf.md`), where the objective
  accrues (`parts.py`), the stops looked at (`why24*.py`, `why28.py`), the figures (`figs.py` -> the two PNGs). After the
  refusal went: RTI with the terminal constraint in closed loop (`terminal.py`), and the commands that the issues #45 to
  #47 give, checked (`cases_for_issues.py`, `cases_for_issues2.py`).
