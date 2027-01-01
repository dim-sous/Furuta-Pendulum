# Furuta Pendulum: status

Written 2027-01-01, in #57. Rewritten in each branch, before its merge (`/notes:close-branch`):
what holds now only. Finished work is in the pull requests and `git log --first-parent`; the
decisions in `docs/project/decisions.md`; the exercises and investigations in `FINDINGS.md`.

## Where it stands

- **The notes live in this repository,** and are public as it is: this status, `log.md` beside it, `FINDINGS.md`
  and `studies/` (you, 2027-01-01: "If a project is public (or private) then all its documentation can be public
  (or private)"; `decisions.md`). A result, its study folder and this status land in one pull request, with the
  code if any changed. The study scripts stay as they ran: the linter and RunLab's check of a project's imports
  leave `studies/` out. Their history before 2027-01-01 is in dim-sous/project-notes.
- **Claude designs and builds; you judge what the result does:** its maths, its results and its performance, never its
  code (you, 2026-12-29; the pendulum's `decisions.md`). The design work goes on: "removing the
  developer-learns-how-to-design does not mean that the codebase should not have a good design". The git steps are
  yours.
- **What the project is** (you, 2026-12-29): "a state-of-the-art codebase/project for controlling a furuta pendulum
  with different controllers, state-of-the-art meaning using existing tools instead of reinventing the wheel and
  proper, validated mathematical work whether that may be robotics, ml or smth else".
- **You learn design outside the pendulum.** The task list and the account of how one design was made are in
  project-notes' folder `learning`.
- **The code in the root is redesigned in place,** by its open issues. Each design has its page in the pendulum's
  `docs/design/`, proposed by Claude and agreed to by you before any code of it.
- **The map of the ten files** is the pendulum's `docs/design/01-the-map.md`, with its drawing beside it: what each
  file knows, how a change's cost is read on the map, and the two places where a change costs most.
- **Each NMPC and EKF setting is typed once,** in its declaration on the form, and the NMPC is in one file,
  `nmpc.py`: its OCP, its solvers and its controller. That is issue #41, closed: the design B that you chose on
  2026-12-29, on the pendulum's `docs/design/02-the-nmpc-settings.md`, built in three pull requests (#53, #54, #55)
  in which no number moved. The scripts and records that show it are in `studies/redesign-2026-12-29/`.
- **A test holds the EKF to the maths page:** section 7 of the pendulum's `docs/math.md` written out with numpy, on
  `docs/design/03-the-ekf-against-the-maths-page.md` (the pendulum's #56). `uv run pytest` passes with 34 tests.
- **A design step is built between two pieces of maths,** one pull request each, with the proof that no number moved
  (you, 2026-12-31). Its design page comes first, and you agree to the page before any code.

## Waiting for you

- **Your judgement of the two results of 2026-12-31 on the length factor with the NMPC,** when the motor torque, the
  pendulum's mass or the friction of the simulated plant is 30 % off (`FINDINGS.md`, 2026-12-31, two entries): the
  EKF's estimate of the factor on the pendulum's length, and what changes for the NMPC when it predicts with that
  estimate ("Estimate length factor" on) or with the nominal length (off). The figure of the second is
  `studies/length-mismatch-2026-12-31/on-and-off.png`. In the Lab:
  - All seven plants with the estimate on: click "None", type
    `duration = 8 alpha0 = 0 ekf_length = true nmpc_terminal_weight = 0` in the box "Filter runs", and click "All".
    7 records are shown. Open "Upright error" and "Arm angle θ" (under Outputs), and "Length factor" (under
    Estimation).
  - One plant, on and off: type
    `duration = 8 alpha0 = 0 arm_viscous > 0.00128 pend_viscous > 0.00006 nmpc_terminal_weight = 0 nmpc_horizon = 0.5`
    for the friction 30 % high, or `duration = 8 alpha0 = 0 m_pend < 0.02 nmpc_terminal_weight = 0` for the mass 30 %
    low. Two records are shown.
- **Your judgement of the result of 2026-12-31 on why the arm turns** (`FINDINGS.md`, 2026-12-31, "why the arm turns
  whole turns when the friction of the simulated plant is higher than in the system model"). The arm turns when the
  friction of the simulated plant is higher than the friction in the NMPC's system model, not because the friction is
  high. With the friction 10 to 20 % above the model's the pendulum is not stabilized at all, in 8 s and in 30 s; with
  25 and 30 % above it is, after 3 and 4 turns of the arm. The figure is `studies/arm-turns-2026-12-31/arm-turns.png`.
  In the Lab:
  - The nine conditions that the form can state: click "None", type
    `duration = 8 alpha0 = 0 ekf_length = false motor = 1 m_pend = 0.024 arm_viscous >= 0.001 nmpc_terminal_weight = 0 nmpc_horizon = 0.5`
    in the box "Filter runs", and click "All". 9 records are shown: the friction of both joints times 1.0 to 1.3 in
    seven steps, and of one joint alone twice. Open "Upright error" (under Outputs), beside "Arm angle θ".
  - The motion that does not end, for 30 s: type `duration = 30`. One record is shown. Open "Upright error" (under
    Outputs) and "Motor torque u" (under Inputs).
  - The three conditions with the friction changed in a system model are not in the Lab: that friction is not a
    setting of the form, so their records are made in the running program and kept outside the pendulum's results.
    They are in the figure and in the table of the entry.
  - My fault in it: the first three predictions were drafted before the first closed-loop simulation and not said to
    you before it. The entry says so.
- **Your judgement of the result of 2027-01-01 on the terminal cost and the horizon** (`FINDINGS.md`, 2027-01-01, "the
  terminal cost and a longer prediction horizon"), with the friction of the simulated plant 10, 20 and 30 % above the
  friction in the system model, three closed-loop simulations each.
  - With the terminal weight β = 1, the default, and the horizon of 0.5 s: the pendulum is stabilized in 9 of 9 and
    the arm makes no whole turn. Predicted, and confirmed.
  - With β = 0 and a horizon of 1 s: stabilized in 3 of 9, where 9 of 9 was predicted. With 10 % above it is
    stabilized, as with β = 1. With 20 and 30 % above, IPOPT does not converge at one OCP near 0.23 s and the
    simulation ends there, before the motion could begin: for those two the question is not answered.
  - The figure is `studies/terminal-cost-and-horizon-2027-01-01/terminal-cost-and-horizon.png`.
  - In the Lab, the three pairs of settings at one friction: click "None", type
    `duration = 8 alpha0 = 0 arm_viscous > 0.00119 arm_viscous < 0.00121` in the box "Filter runs" for the friction
    20 % above, and click "All". 3 records are shown. Click "Hide all" and open "Outputs": "Arm angle θ" is open;
    click "Upright error". Open "Solver" and click "Iterations" and "Messages": the second shows the two failed checks
    of the record that ends at 0.24 s.
  - The same for 10 % above: `duration = 8 alpha0 = 0 arm_viscous > 0.00109 arm_viscous < 0.00111`, 3 records. For
    30 % above: `duration = 8 alpha0 = 0 ekf_length = false arm_viscous > 0.00129 pend_viscous > 0.00006`, 4 records:
    the one with β = 1 is there twice, made again as the control of the result below, and the two are equal.
  - A source that I named wrongly with the third prediction: the record of 2026-12-26 with 0.49 s holds another
    number. The entry names the right one, and the prediction did not rest on the number.
- **Your judgement of the result of 2027-01-01 on the length factor with β = 1** (`FINDINGS.md`, 2027-01-01, "the two
  results of 2026-12-31 on the length factor, again with the weight of the terminal cost beta = 1"): the 42
  closed-loop simulations of 2026-12-31 again, with the terminal weight β = 1, the default. Five predictions were said
  first, and the five are confirmed.
  - The pendulum is stabilized in all seven simulated plants, with "Estimate length factor" on and off: 42 of 42. With
    β = 0 the mass 30 % high was never stabilized. The arm makes no whole turn in any of the 42.
  - The EKF's estimate of the length factor ends as wrong as with β = 0: up to 13 % with the mass off, up to 7.5 %
    with the motor torque off.
  - Predicting with the estimate still costs. The pendulum stays within 2° of the unstable equilibrium later in five
    of the six plants with a parameter off, by 0.04 to 0.5 s. Its largest angle after the disturbance is a fifth
    larger with the mass 30 % low; it is 0.3° to 0.4° smaller in the two plants where the estimate ends above 1.
  - One number is not established. With the mass 30 % high and the estimate on, the pendulum stays within 2° from
    1.43 s in the three repeats, and from 2.03 s with the integration step halved. At the OCP at 0.250 s IPOPT returns
    one of two local solutions, from initial states that agree to 2e-5, and the two closed-loop simulations are then
    two different motions. In the other 13 conditions halving the integration step moves the times of the table by
    at most 0.01 s.
  - The figure is `studies/length-mismatch-beta1-2027-01-01/on-and-off-beta1.png`.
  - In the Lab, all seven plants with the estimate on: click "None", type
    `duration = 8 alpha0 = 0 ekf_length = true nmpc_terminal_weight = 1 l_pend = 0.129` in the box "Filter runs", and
    click "All". 7 records are shown. Click "Hide all" and open "Outputs": "Arm angle θ" is open; click "Upright
    error". Open "Estimation" and click "Length factor".
  - One plant under both weights, on and off: `duration = 8 alpha0 = 0 m_pend > 0.03` for the mass 30 % high. 4
    records are shown. With β = 0 the arm goes on turning (on) or the simulation ends at 1.38 s (off); with β = 1 the
    pendulum is stabilized in both.
  - One plant on and off with β = 1: `duration = 8 alpha0 = 0 m_pend < 0.02 nmpc_terminal_weight = 1` for the mass
    30 % low. 2 records are shown. Under "Compare", the rows "Settling time (±2°) [s]" and "Peak deviation [deg]" hold
    the two numbers of each record: 0.61 and 1.07 s, 3.9° and 4.7°.
- **Your judgement of the result of 2027-01-01 on the length of the pendulum wrong, with β = 1** (`FINDINGS.md`,
  2027-01-01, "what the estimated length factor gains for the NMPC when the pendulum's length is wrong, with the weight
  of the terminal cost beta = 1"): the pendulum of the simulated plant 30 % shorter and 30 % longer than in the system
  model, "Estimate length factor" on and off, three closed-loop simulations each. Six predictions were said first:
  four are confirmed, one is refuted, and one is confirmed for the shorter pendulum and undecided for the longer.
  - With the estimate on the pendulum is stabilized in 6 of 6, and the EKF's estimate of the length factor ends within
    0.001 of the true factor.
  - The pendulum 30 % longer, the estimate off: stabilized in 0 of 3, where I predicted 3 of 3. IPOPT does not converge
    at the OCP at 0.645 s and the simulation ends there, after the pendulum has come to 8.5° from the unstable
    equilibrium and fallen back. With β = 0 it was 0 of 3 too (2026-12-23; there the EKF still estimated the factor,
    and only the NMPC kept the nominal length). Whether the NMPC would stabilize that pendulum if IPOPT returned a
    solution at that OCP is not known.
  - The pendulum 30 % shorter is stabilized with the estimate and without it. With it the pendulum stays within 2° of
    the unstable equilibrium from 0.74 s in place of 1.50 s, and the arm goes 62° from its start in place of 106°. Its
    largest angle after the disturbance is 1° larger with the estimate, 4.1° for 3.2°, as on 2026-12-23. Not explained.
  - The estimation error of the angular velocity of the pendulum θ̇_2 is seven to ten times smaller with the estimate.
  - Halving the integration step changes none of it: the stop moves by one OCP, to 0.650 s, and the times of the other
    three conditions by at most 0.008 s.
  - The figure is `studies/length-wrong-beta1-2027-01-01/on-and-off-length-wrong.png`.
  - In the Lab, the pendulum 30 % longer, on and off: click "None", type `duration = 8 alpha0 = 0 l_pend > 0.13` in
    the box "Filter runs", and click "All". 2 records are shown. Click "Hide all" and open "Outputs": "Arm angle θ" is
    open; click "Upright error". Open "Estimation" and click "Length factor": it is drawn for the record with the
    estimate on. Open "Solver" and click "Iterations" and "Messages": the second shows the two failed checks of the
    record that ends at 0.645 s.
  - The pendulum 30 % shorter, on and off: `duration = 8 alpha0 = 0 l_pend < 0.12`. 2 records are shown. Under
    "Compare", the rows "Settling time (±2°) [s]" and "Peak deviation [deg]" hold the two numbers of each record: 1.504
    and 0.745 s, 3.1° and 4.1°.
  - The three lengths with the estimate on:
    `duration = 8 alpha0 = 0 ekf_length = true nmpc_terminal_weight = 1 motor = 1 m_pend = 0.024 arm_viscous = 0.001`.
    3 records are shown. "Length factor" has the three estimates, at 0.7, 1 and 1.3.
- **Your judgement of the result of 2027-01-01 on which use of the estimate carries its gain** (`FINDINGS.md`,
  2027-01-01, "which of its two uses carries the gain of the estimated length factor when the pendulum's length is
  wrong, with the weight of the terminal cost beta = 1"): the pendulum 30 % shorter and 30 % longer again, with β = 1,
  in the two cases that "Estimate length factor" cannot state. In one the EKF alone estimates the factor and the NMPC
  keeps the nominal length; in the other the NMPC alone predicts with the true factor and the EKF keeps the nominal
  length. Three closed-loop simulations each. Five predictions were said first, and the five are confirmed.
  - The NMPC's use of the factor carries the gain. The pendulum 30 % longer is stabilized in 3 of 3 with the NMPC
    alone, and in 0 of 3 with the EKF alone: IPOPT does not converge at the OCP at 0.635 s, although the estimate is
    right by then.
  - The pendulum 30 % shorter stays within 2° of the unstable equilibrium from 1.50 s with neither, 1.46 s with the
    EKF alone, 0.77 s with the NMPC alone and 0.74 s with both.
  - The EKF's estimate alone makes the estimation error of the angular velocity of the pendulum θ̇_2 ten times
    smaller, and changes little else.
  - Two results that I did not expect, neither explained. The pendulum 30 % longer stays within 2° 0.25 s earlier
    with the NMPC alone than with both, from 0.73 s for 0.98 s. The largest angle of the pendulum 30 % shorter after
    the disturbance is 1° larger with the NMPC alone than with both, 5.2° for 4.1°.
  - In all four cases the terminal cost is that of the nominal length (the pendulum's `docs/math.md`, section 10).
    Whether one of the true length would change a result is not measured.
  - Halving the integration step changes none of it: the times of the new conditions move by at most 0.003 s, and
    the stop stays at the same OCP.
  - The figure is `studies/length-which-use-2027-01-01/which-use-of-the-length-factor.png`.
  - Nothing to drive in the Lab for the two new cases: the form cannot state them, so their records are made in the
    running program and kept outside the pendulum's results. The two other cases, "Estimate length factor" off and
    on, are the records of the item above this one, with its three filters.
- **Your reading of the six clauses that section 7 of the pendulum's `docs/math.md` gained** with the test of the EKF
  against the maths page (#56, merged on your word of 2027-01-01). They are listed on
  `docs/design/03-the-ekf-against-the-maths-page.md`, under "What the maths page gains".
- **Your judgement of one measurement made on the way:** with the loop's 4 integration steps, the EKF's estimate is up
  to 0.5 % of a standard deviation from its converged value, and the cause is the smoothed Coulomb friction of its
  system model (`FINDINGS.md`, 2026-12-31, "the EKF's prediction step at 4 integration steps"). Nothing was changed
  for it.

## Working on

- Nothing. No piece of maths and no design step is chosen (you, 2027-01-01: "merge everything, clean up and wrap
  up").

## Left, in order

1. **Pieces of maths that the results of 2026-12-31 and of 2027-01-01 leave open,** none chosen yet:
   - whether the NMPC with the nominal length stabilizes the pendulum 30 % longer when IPOPT returns a solution at
     the OCP at 0.645 s: that OCP solved again from other initial guesses, and the closed loop continued from a
     solution. The same three closed-loop simulations with β = 0 would tell whether the stop is the one of issue #37.
     With the EKF alone estimating the factor it stops as well, at 0.635 s;
   - why the pendulum 30 % longer stays within 2° 0.25 s earlier when the NMPC has the true factor from the first
     OCP than when it is handed the EKF's estimate: a fifth case would set the two differences apart, the EKF
     estimating the factor and the NMPC handed the true factor as a constant;
   - why the largest angle of the pendulum 30 % shorter after the disturbance is 1° larger when the NMPC alone has
     the factor than when the EKF has it too: the NMPC with the true factor, given the state of the simulated plant
     in place of the estimate, would tell whether the estimation error does it;
   - whether a terminal cost of the true length changes a result with the length factor: it is that of the nominal
     length now (the pendulum's `docs/math.md`, section 10);
   - from which length on the NMPC with the nominal length stops: it goes through with the pendulum 15 % longer
     (2026-12-26, another task) and stops with 30 % longer;
   - whether the estimated length alone moves the largest angle after the disturbance: the plant with no parameter
     off, and the length in the NMPC's system model set by hand;
   - how often each of the two motions comes with the mass 30 % high and the estimate on: the same condition from
     starts further apart than 1e-6 rad;
   - whether a horizon of 1 s removes the motion with the friction 20 and 30 % above the model's: the OCP at which
     IPOPT does not converge, solved again from another initial guess, and the closed loop continued from there (it
     is a new case of issue #20);
   - which part of the terminal cost removes the motion: β = 0 with a weight on the angular velocity of the arm
     θ̇_1 in the stage cost, 0 by default, would tell;
   - whether that motion needs the wrong friction to go on: the closed loop with a right system model, started from a
     state of the motion;
   - why the pendulum stops short in it: the NMPC's solution of every OCP of the motion, held beside what the
     simulated plant then does;
   - whether more integration steps in the EKF alone change any result of a closed-loop simulation.
2. **The other issues on code that is not modular,** each with its design page first, in the order that the task list
   gave them: the estimate passed by position (#40), the bench asking which controller it has (#39), a builder for
   each signal (#42).
3. **The older rules, a job of its own** (you, 2026-12-27: "i can see some overlap and mental overload building up
   there"). Two parts. The repeats: what must happen before code is written is stated in four places and three
   wordings (your global `CLAUDE.md`, `how-we-work.md` twice, the pendulum's `CLAUDE.md`). The adjectives: the rules
   ask for "modular" and "minimal" code and nothing checks it.

With no place in the order:

- **Not decided, yours:**
  - *A safety net of frozen runs before the first redesign.* For it: a change of structure is then checked by one
    command, and no number moves unseen. Against it (you, 2026-12-27): "In the absense of a design, the numbers are not
    that important"; numbers that a bad design gave are not worth keeping. The design page of issue #41 takes a
    default that does not settle it: twelve comparison simulations are made anew on main before each step.
  - *Who builds the pipeline,* and with it the formatter. Until 2026-12-27 it was yours to build, for the practice of
    CI/CD; no rule since then says.
  - *Whether the pieces are written again in C++ later,* as planned before 2026-12-27.
  - *Two of your three ideas for the design* (2026-12-28: "i dont like the current design"), each read on the map in
    the pendulum's `docs/design/01-the-map.md`, "Three ideas of the developer". The third, the OCP inside the NMPC's
    file, is done.
    - one file for each controller, in place of all of them in `control.py`;
    - the PID alone removed, so that four controllers are left: energy swing-up + PID, NMPC, imitation learning,
      reinforcement learning.
- **The plan of issue #41 is still here,** `redesign-plan.md`, although its work is merged and the pendulum's table of
  homes has a plan go then. It holds what has no other home yet: what could go from the form ("What could go"), what
  was left out on purpose, and four things about RunLab 1.31.0 that are yours to file ("To report to RunLab"). The
  pendulum's `docs/design/02-the-nmpc-settings.md` names it. Moving these to their homes and deleting the file is a
  small job of its own.
- **The pendulum's document test accepts only three file names of another repository as a path** (`status.md`, `log.md`,
  `explained.html`), so any other file of project-notes is cited in words in the pendulum's documents. Widening it is
  a small edit of the test.

Notes on the code in the root:

- **The estimate of the factor on the pendulum's length stays off by default.** With the length right and another model
  parameter of the simulated plant 30 % off, it ends up to 13 % wrong with the mass off and up to 8 % with the motor
  torque off, with β = 0 and with β = 1 alike. The NMPC that predicts with it stabilizes the pendulum in the same
  plants as with the nominal length: all seven with β = 1, all but the mass 30 % high with β = 0. With β = 1 the
  pendulum then stays within 2° of the unstable equilibrium later in five of the six plants with a parameter off, by
  0.04 to 0.5 s, and its largest angle after the disturbance is a fifth larger with the mass 30 % low
  (`FINDINGS.md`, 2027-01-01 for β = 1; 2026-12-31, two entries, for β = 0; 2026-12-23 for the energy swing-up +
  PID). Measured and not explained: that angle is larger with the estimate where the estimate ends below 1, and
  smaller where it ends above 1, in the six conditions where the difference is above the floor; the shorter rod of
  2026-12-23 leant more with the learnt length too. In all of these the length is right, so the estimate has nothing
  to gain. With the length itself 30 % wrong and β = 1 it gains (`FINDINGS.md`, 2027-01-01, the entry on the length
  wrong): the pendulum 30 % longer is stabilized in 3 of 3 with the estimate, and with the nominal length IPOPT does
  not converge at the OCP at 0.645 s in 3 of 3; the pendulum 30 % shorter stays within 2° of the unstable equilibrium
  from 0.74 s in place of 1.50 s. Of the two things that the setting switches, the NMPC's use of the factor carries
  that gain: with the EKF's estimate alone the longer pendulum is lost as without it, and the shorter one gains
  0.04 s (`FINDINGS.md`, 2027-01-01, the entry on which use). So the setting gains when the length is wrong and costs
  when another model parameter is wrong. Nothing was changed for it, and whether that moves its default is yours to
  say. The arm that turns with the friction 30 % high and β = 0 is the next note.
- **With the friction of the simulated plant above the friction in its system model, the NMPC with β = 0 turns the
  arm whole turns** before the pendulum is stabilized, and with the friction 10 to 20 % above it does not stabilize
  the pendulum at all, in 8 s and in 30 s. In that motion the pendulum comes towards the unstable equilibrium every
  0.57 to 0.58 s and stops 20° to 44° short, the arm turns 2.5 times a second, and the motor torque is at one of its
  limits nearly all the time. With 5 % above, none of it; with 25 and 30 % above, the pendulum is stabilized after 3 and 4
  turns of the arm. With the plant's friction in the NMPC's system model the arm does not turn, and the friction in
  the EKF's system model makes no difference (`FINDINGS.md`, 2026-12-31; "Estimate length factor" off, IPOPT). Not
  known: why. No issue is opened for it; a motion of the same kind with a right system model is issue #47.
- **With β = 1, the default, the NMPC does none of that:** with the friction 10, 20 and 30 % above the model's the
  pendulum is stabilized in 9 closed-loop simulations of 9, within 2° of the unstable equilibrium at 0.57, 0.85 and
  1.31 s, and the arm makes no whole turn. With β = 0 and a horizon of 1 s in place of 0.5 s it is stabilized with 10 %
  above; with 20 and 30 % above IPOPT does not converge at one OCP near 0.23 s, and the simulation ends there
  (`FINDINGS.md`, 2027-01-01; from the stable equilibrium, "Estimate length factor" off, IPOPT). With β = 1 the OCP at
  that instant converges after 1080 and 475 Newton iterations of the 3000 allowed. With β = 1 the arm makes no whole
  turn either with "Estimate length factor" on and the friction 30 % above, nor with the mass 30 % high, which β = 0
  never stabilizes (`FINDINGS.md`, 2027-01-01, the entry on the length factor).
- **The friction of the system model is not a setting of the form:** `bench.py` hands `config.EKF`'s to the NMPC and
  to the EKF alike. A closed-loop simulation with another friction in a system model is made in the running program
  and cannot be made again from its record (the study of 2026-12-31 on why the arm turns). Nor is the length factor
  of the NMPC alone a setting: "Estimate length factor" is one switch for the EKF and for the NMPC (the study of
  2027-01-01 on which use).
- **No formatter was ever set up:** ruff's, with its default settings, would rewrite 14 of the repository's 19
  Python files. Nothing was reformatted (2026-12-27).
- **The document test** (`tests/test_conventions.py`) checks only file names written with a folder: a wrong bare name, such as
  one for `config.py`, passes. None is wrong in the README, `CLAUDE.md` or `docs/` (2026-12-26).
- **The linear analysis on RunLab** waits (you, 2026-12-26): the Lab holds mostly time series, and Bode plots and the
  like need a place of their own in it, RunLab's issue #85. The plan is in `runlab-move.md`.
- **The NMPC's solver that does not converge in some OCPs:** issue #20. An observation, with no plan to fix it (you,
  2026-12-25). The measurements are in `FINDINGS.md`, 2026-12-24 and 2026-12-25, and the five options in
  `solver-proposal.md`. A new
  case, not written on the issue: β = 0 with a horizon of 1 s and the friction 20 or 30 % above the model's
  (`FINDINGS.md`, 2027-01-01). Beside it, with β = 1, where IPOPT converges at every OCP: in the plants where an
  approach of the pendulum falls back, one OCP near 0.23 s takes 158 to 815 Newton iterations. With the mass 30 %
  high and the estimate on, IPOPT returns one of two local solutions there, from initial states that agree to 2e-5,
  and the pendulum is then stabilized 0.6 s apart (`FINDINGS.md`, 2027-01-01, the entry on the length factor).
  One more case with β = 1, not written on an issue: with the pendulum 30 % longer than in the system model and
  "Estimate length factor" off, IPOPT does not converge at the OCP at 0.645 s, with the exit status that issue #37 has
  at a first OCP; whether it is the same thing is not known (`FINDINGS.md`, 2027-01-01, the entry on the length wrong).
  It stops as well when the EKF alone estimates the factor, at 0.635 s and with a right estimate (the entry on which
  use).
- **An error reported in the NMPC's warm start, not checked on today's code.** The entry of 2026-12-25 on issue #20
  (`FINDINGS.md`, "is the cause of #20 upstream?", section 2) reports it for the code at `f6cb4b1`: with a control
  horizon shorter than the prediction horizon, the shift by one sampling time gave one Lagrange multiplier of the
  input to two inputs. It was not fixed then. The NMPC's code has been restructured since, and `nmpc.py` still
  shifts the multipliers by one sampling time. Left: whether today's warm start has the same error.
- **Code that is not modular,** found by a search (2026-12-26): the bench asks which controller is in use (#39); the EKF's
  estimate reaches the controllers by position (#40); the reference, the disturbance and the open-loop input each have
  their own builder, and the form has only a step for the reference (#42); small repeats (#43). Two more places that
  the search found are done: each NMPC and EKF setting is typed once (#41), and the NMPC's OCP is written once.
- **The CPU time:** issue #26 stays open. With the real-time iteration one OCP takes 1.4 ms on average, and 1.7 to 2.6 ms
  with constraints active; in a single simulation 1 to 7 % of the OCPs take over the sampling time of 5 ms, cause not
  known. Written once, the OCP costs 7 to 8 % more CPU time per OCP. Not tried: handing the QP solver the OCP stage by
  stage, so that CasADi differentiates one stage (`FINDINGS.md`, 2026-12-26). IPOPT is the default. Faster neural networks
  come later (you, 2026-12-26).
- **The real-time iteration stops where IPOPT goes through,** in two ways (`FINDINGS.md`, 2026-12-26). HPIPM reaches its
  iteration limit at the right answer with a soft constraint on the angle of the pendulum, and its number that stands
  for "no bound" decides it: issue #45. It has no line search, and its SQP step grows until the trajectory is not finite
  with the pendulum 15 % shorter than in the system model, or after a disturbance under tight input constraints: issue #46.
- **The real-time iteration takes the terminal constraint with no rule of its own** (you, 2026-12-26), although its
  Hessian has none of the constraint's curvature. Five closed-loop simulations went through; whether one exists in which
  it fails is not known (`FINDINGS.md`, 2026-12-26).
- **With the input within ±20 mN m the NMPC with IPOPT turns the arm and never swings the pendulum up,** where the
  real-time iteration does: issue #47.
- **The NMPC fails from some starts with the terminal cost on,** its default: issue #37. It does not start with the pendulum
  at rest from 105° to 148°.
- **Limits of the simulated plant that every controller must respect,** in the "New run" form: issue #35.
- **`docs/math.md` in your terms:** the page still has words that project-notes' `terms.md` rules out
  ("a solve", "the state it sees", Δ for two quantities, θ and α for the two angles). A branch of its
  own; its plan lists the words that the Lab shows.
- **With the settings of issue #20 on `5a443ac`,** the solver converges in every OCP and the pendulum
  is 104° from the unstable equilibrium at 1.5 s (one closed-loop simulation). Why it does not swing
  up there is not known (`FINDINGS.md`, 2026-12-24).
- **The PID gains tuned automatically from the "New run" form:** issue #24.
- **The sweep that chose the EKF's Q_c = 3e-9** is described only in the text of #14, not in
  `FINDINGS.md`.
- **Similar projects to study:** issue #13.

## Ideas, in no order

Options for when an increment is picked, not a plan.

- Imitation learning: a small neural network that learns from a controller (DAgger).
- Reinforcement learning: SAC from scratch, and starting from the imitation network.
- Robustness study: mass and friction 30% off, both ways.
- Comparison videos.
- Quanser's own velocity filter, 50s/(s + 50), as a baseline for the EKF.
- EKF updates at the moment the encoder's count changes.
- A filter with two modes (IMM) for taps.
- Friction by maximum likelihood, with a better likelihood than this EKF's.
