# Proposal: the NMPC's solver that does not converge (issue #20)

Written 2026-12-24, on the measurements of `FINDINGS.md`, 2026-12-24 (commit `f6cb4b1`). Waiting for the
developer's choice: "lets not decide yet" (2026-12-24). This file goes when the work is merged. Its terms
are those of project-notes' `terms.md`.

## What is proposed

Change the initial guess of every OCP after the first one. The initial guess keeps the input trajectory
and the Lagrange multipliers of the warm start. Its state trajectory is replaced by an open-loop
simulation of that input trajectory from the current state. The optimization algorithm, the settings of
IPOPT and the OCP stay as they are.

- The proposed initial guess is not one of the four directions of issue #20. Issue #20 set the direction
  to work on the optimizer itself; this changes the initial guess, at every sampling instant.
- It does not make the solver converge in every OCP of simulation B. No option that was measured does.

## What was measured, and on what

All measurements are closed-loop simulations of 1.5 s on commit `f6cb4b1`, from the stable equilibrium,
with output feedback through the EKF. Each was repeated three times, with the angle of the pendulum θ_2
at the start changed by one or two millionths of a radian. The numbers are in `FINDINGS.md`, 2026-12-24.

- Simulation N: every setting at its default.
- Simulation A: the settings of issue #20.
- Simulation A2: simulation A without the constraints on the rate of change of the input.
- Simulation B: the defaults, with the pendulum of the simulated plant 30 % longer than in the system
  model.

## Why

![Which option makes the solver converge](studies/stuck-solver-2026-12-24/options-convergence.png)

- Of the four directions of issue #20, only continuation in the initial state carried a closed-loop
  simulation to its end.
- The penalty, the SQP solvers of CasADi and the settings of IPOPT were tried on two single OCPs only.
  None of the three made the solver converge on both OCPs in every variant tried.
- The proposed initial guess made the solver converge on both single OCPs, and in every OCP of
  simulations N, A and A2.
- In simulation B, the solver gets further with continuation or with the proposed initial guess than with
  the warm start, and then does not converge.

## The options compared

![Newton iterations of each option](studies/stuck-solver-2026-12-24/options-newton-iterations.png)

1. **Continuation in the initial state** (issue #20). Where the solver does not converge from the warm
   start, the initial state is moved in steps from the state that the previous OCP gave to the current
   state.
   - Cost: none in simulation N, and three new parameters (the first step, the smallest step, the limit
     of Newton iterations in one step).
   - Risk: the number of additional OCPs has no bound. In one repeat of A2, continuation needed about
     three times the Newton iterations of the other two repeats, and the pendulum ended far from the
     unstable equilibrium.
2. **Penalty on the dynamic constraints** (issue #20). The solver converged only with the larger of two
   weights, and not from every initial guess.
   - Cost: slack variables in the NLP and one new parameter, the weight.
   - Risk: with the smaller weight IPOPT stopped at an infeasible point, although that weight was above
     the largest Lagrange multiplier of the dynamic constraints.
3. **SQP** (issue #20). None of the SQP solvers of CasADi converged on either OCP.
   - Cost: the largest, a second solver beside IPOPT.
   - Risk: a production SQP solver, such as acados, was not tried on these OCPs.
4. **Settings of IPOPT** (issue #20): thirteen settings of its line search and of its update of the
   barrier parameter μ, each tried alone.
   - Cost: the smallest, one setting.
   - Risk: about half of the settings made the solver converge on the OCP of simulation A, and none on
     the OCP of simulation B.
5. **The proposed initial guess.**
   - Cost: about one half more Newton iterations than the warm start in simulation N, about 30 % more
     than continuation in simulation A, and about 20 % fewer than continuation in simulation A2. No new
     parameter.
   - Risk: the three risks below.

Solving again with IPOPT's default settings after a non-convergence is what issue #20 set aside. It did
worse than options 1 and 5: it did not carry simulation A2 to its end.

## Risks of the proposal

- **Simulation B stays unsolved.** The controller still stops at the first OCP in which the solver does
  not converge.
- **The outcome turns on very small changes.** On `5a443ac`, two entries of the weighting matrices differ
  from those of `f6cb4b1` in the seventh digit. There the solver converges in every OCP of simulations A
  and A2 with every option, and the pendulum does not reach the unstable equilibrium within 1.5 s.
  Simulation A must therefore be made with the weighting matrices of `f6cb4b1` to prove the change.
- **The measured cause is not removed.** The cause is the sensitivity of the OCP, which no option
  changes. Whether a terminal cost V_f lowers that sensitivity is not known.

## How the change would be proved

Simulations N, A, A2 and B, three repeats each, before and after the change on the same commit, compared
in the Lab. `docs/math.md` changes with the method.

## Not known

- Options 2 and 4 in closed loop.
- A production SQP solver on these OCPs.
- Options 1 and 5 used one after the other.
- Option 5 with IPOPT's default settings in closed loop.
- Any closed-loop simulation longer than 1.5 s.

## The choice, as it was asked

1. The open-loop-simulated initial guess (option 5), recommended.
2. Continuation in the initial state (option 1).
3. Both, one after the other: option 5 at every sampling instant, and option 1 where the solver still
   does not converge. The two were not measured together; the plan would begin with that measurement.
4. Measure more first: options 2 and 4 in closed loop, and a production SQP solver on the two OCPs.

(The two figures are drawn by `studies/stuck-solver-2026-12-24/proposal_figures.py`, from the numbers of
`FINDINGS.md` and of the saved closed-loop simulations, which are written in the script.)
