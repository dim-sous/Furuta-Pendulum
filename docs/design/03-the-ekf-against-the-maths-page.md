# 3. The EKF held to the maths page

Read on the branch `ekf-settings-typed-once` at `87e847e`, 2026-12-31.

Claude wrote this page on the developer's answer of 2026-12-31. Asked whether a test should compare the EKF with the
maths page, the developer chose "Yes, after step 2.3": "A pull request of its own after step 2.3, with its
specification first: what is compared, and to what tolerance." The page is Claude's proposal. **The developer agreed to
it the same day: "Agreed, build it", and it was built then.** Every number was measured on 2026-12-31 by a prototype
outside the repository. Its scripts and their output are in project-notes' study
`ekf-against-the-maths-page-2026-12-31`.

Words used on this page:

- **The filter of the maths page:** the continuous-discrete EKF of section 7 of `docs/math.md`, with its two optional
  parts, the disturbance and the length factor of the pendulum, each one more component of the augmented state.
- **Written out:** computed a second time, inside the test, with numpy alone, one line for each formula of the page.
- **Record:** the measurements and the inputs of consecutive sampling instants, kept as arrays.
- **Difference:** how far an output of the estimator is from the same output written out, each in its own scale. A
  component of the estimate x̂ is counted in its own standard deviations, the square roots of the diagonal of the
  covariance P. An entry of the covariance P is counted against √(P_ii P_jj). The NIS and the log-density of a
  measurement, log p, are counted against 1 + their size.

## Context

**What hurts.** One test holds the NMPC's OCP to the maths page: it writes the OCP out with numpy from section 10 and
compares (`test_the_ocp_is_the_one_of_the_maths_page`). Nothing holds the estimator to section 7. Step 2.3 of issue #41
showed what that leaves open. Two mistakes were made there on purpose in `estimator.py`: the spectral densities of the
process noise of the two joints swapped, and the angle of the Schmidt-Kalman update read in degrees as radians. With
either mistake all 29 tests passed. Only the comparison simulations saw them, and those are made by hand before and
after a change, not at every `uv run pytest`.

**What a mistake costs.** Under output feedback every controller computes with the estimate, and the likelihood of
section 9 is made of the estimator's innovations. A mistake in the estimator moves all of those results, and none of
them stops.

**The page is not complete.** Writing the filter out showed six things that the code does and that section 7 does not
state, most of them about the two optional parts. Until the page states them, the code cannot be held to the page.
They are listed below, under "What the maths page gains".

## Goals and non-goals

Goals:

1. A mistake in `estimator.py` against section 7 fails `uv run pytest`, and the failure names the output and the
   sampling instant that differ.
2. What the code is held to is the page: every line of the second computation is a formula that the page states.
3. No value of any closed-loop simulation moves: none of the ten Python files of the root changes.

Left alone on purpose:

- Whether the filter of the page is a good estimator. The page's own paragraphs "Is the filter consistent?" and "Known
  limitation" speak to that, and every closed-loop simulation draws the NEES and the NIS.
- The equations of motion and the friction laws of the system model, the values of the settings on the form, and the
  line of `run.py` that calls the estimator.

## The designs compared

```
Design A: the page written out

  the test's table of settings ──┬──> the form ──> the estimator ─────────────────────┐
                                 └──> the filter of section 7, written out ───────────┤
  one record of measurements and inputs ──> both                                      └──> equal at every sampling
                                                                                           instant, to a tolerance?

Design B: a consistency test

  the system model with drawn process noise and measurement noise, M simulations
        ├──> the true states ─────────────────────────────────┐
        └──> measurements and inputs ──> the estimator ───────┴──> NEES and NIS averaged over the M simulations:
                                                                   inside the bounds of their χ² distributions?
```

| | Design A: the page written out | Design B: a consistency test [20, §5.4] |
|---|---|---|
| The question it answers | Is the code the filter of the page? | Is the filter consistent when the true system is its own system model? |
| What stands beside the code | The same filter, computed a second time | Nothing: the true states of M simulations |
| Its verdict | Equal or not, at every sampling instant | A mean inside or outside a band |
| The smallest mistake it sees | Measured: the mildest of 35 mistakes moves the estimate by 0.8 % of a standard deviation, which is 8000 times the tolerance | Derived, not measured: a covariance that is 1 % too small raises the mean NEES by 1 %, and telling that from chance takes about 20 000 simulations |
| What it cannot tell | Whether the filter of the page is a good one | Whether a failure comes from the code, from the page, or from the EKF's linearization |
| Chance | None: one fixed record | Drawn noise, and bounds that are a probability |
| Prototype | Made; its result is at the end of this page | Not made |

The derivation behind the fourth row: the NEES of a consistent filter with 4 states follows a χ² distribution with 4
degrees of freedom, of mean 4 and variance 8 [20, §5.4]. Its mean over M independent simulations has the standard
deviation √(8/M). A rise of 1 % is 0.04, and that is two such standard deviations when M = 20 000.

A third design was not taken further: a filter from a library as the second computation. The test would then show that
the code is the library's filter, and that the library's filter is the page's would still have to be shown.

## The choice

**Design A,** proposed by Claude. Why:

1. It answers the question that was asked: is the code the filter of the page.
2. Its verdict is an equality. A mistake of any size above the tolerance fails, and it fails the same way every time.
3. The NMPC's test is built this way, so the two tests read alike.

What design A gives up: it says nothing about consistency. That stays where it is today, in the charts of the NEES and
of the NIS of each closed-loop simulation. Design B as a later piece is the developer's call.

**One more choice inside design A:** where the second computation takes the Jacobians of the system model from.

| | Central differences, with a step of 1e-6 | CasADi, as the code does |
|---|---|---|
| What the two computations share | The function f of the system model | f, and the tool that differentiates f |
| Largest difference of the estimator as it is, over 20 records | 2.2e-9 | 9.3e-13 |
| The tolerance that this allows | 1e-6 | 1e-9 |

Proposed: central differences. The second computation then shares nothing with the code but the function f. The NMPC's
test takes the slopes of its LQR in the same way, with the same step and the same tolerance. The 2.2e-9 is the error of
the differences themselves. The mildest of the 35 mistakes is 8000 times above 1e-6, so the three orders of magnitude
are not missed.

## The specification

### The test

One new test, `test_the_ekf_is_the_one_of_the_maths_page` in `tests/test_estimator.py`, run in four cases: the switches
"Estimate disturbance" and "Estimate length factor", each off and on.

- **The estimator** is built as in a closed-loop simulation. Its settings go through the form (`bench.settings`), its
  friction laws are those of `config.py`, and its sampling time is the loop's 1 ms with 4 integration steps.
- **The settings.** No two settings of one kind hold the same value, and none holds its default, so that one setting
  taken for another shows:

  | Settings of the form | In the test | Default |
  |---|---|---|
  | "Arm process noise Q", "Pendulum process noise Q" | 5e-9 and 2e-9 (N m)² s | 3e-9, both |
  | "Arm measurement noise R", "Pendulum measurement noise R" | 1.2e-6 and 6e-7 rad² | 7.84e-7, both |
  | "Initial std, angles", "Initial std, rates" | 0.002 rad and 0.6 rad/s | 8.86e-4 rad and 1 rad/s |
  | "Disturbance time constant", "Disturbance std" | 0.08 s and 0.004 N m | 0.05 s and 0.005 N m |
  | "Initial std, length factor", "Length factor held within" | 0.2 and 35.3° | 0.3 and 20° |

  The second computation reads these values from the test's own table, in the units of the form. The estimator gets
  them through the form. So a mistake in the form's conversion of degrees fails the test as well.
- **The record** is made inside the test. The EKF's own system model, with a pendulum 10 % longer (a length factor of
  1.1), starts at θ_1 = 0.1 rad, θ_2 = 143°, θ̇_1 = 0.5 rad/s and θ̇_2 = 9 rad/s. That is 37° from the unstable
  equilibrium θ_2 = ±π, moving towards it. The input and a disturbance are drawn once, with a fixed seed: the motor
  torque within ±0.05 N m, and a torque on the joint of the pendulum within ±0.01 N m, each constant over a sampling
  time. The measurements are quantized to counts. The record has 13 sampling instants.
- **The true system is inside the model class here,** and the test says so. It never compares an estimate with a true
  state, so it claims nothing about how well the filter estimates.
- **Why this record.** The angle of the pendulum passes into the 35.3° of the Schmidt-Kalman update: the length factor
  is corrected in the first 4 of the 12 update steps, and it is not corrected in the other 8. In the fourth update step
  the predicted estimate is still outside the 35.3°, at 35.44°, while the updated estimate, at 35.18°, and the
  measurement, at 34.98°, are inside. So the test tells which of the three decides. The test checks these two
  properties of its own record, so that a later change of a model parameter cannot take them away without a word.
- **What is compared,** at each of the 13 sampling instants: every component of the estimate x̂, every entry of the
  covariance P, the NIS, and the log-density of the measurement, log p. At the first sampling instant the last two
  must be "not a number".
- **The tolerance:** a difference of 1e-6, in the scales given under "Words used on this page".

### The filter as the test writes it out

In the notation of section 7, where α is the angle of the pendulum θ_2, and z = (x, d, s) is the augmented state: the
state vector x, then the disturbance d and the length factor s if their switches are on.

1. **The start.** ẑ(0) = (y, 0, 0, 0, 1) with the first measurement y, and
   P(0) = diag(std_angle², std_angle², std_rate², std_rate², std_d², std_s²).
2. **The prediction step,** from one sampling instant to the next with the input u constant: 4 integration steps of
   RK4 on the pair (ẑ, P), with

   ```math
   \dot{\hat z} = g(\hat z, u), \qquad \dot P = A P + P A^T + G W G^T, \qquad
   g = \begin{bmatrix} f(x, u, d, s) \\ -d/\tau \\ 0 \end{bmatrix}, \quad A = \frac{\partial g}{\partial z}, \quad
   G = \begin{bmatrix} L & 0 \\ 0 & 1 \\ 0 & 0 \end{bmatrix},
   ```

   L = [∂f/∂u, ∂f/∂d] and W = diag(q_arm, q_pend, 2 std_d²/τ). A and G are evaluated at every stage of RK4, at the
   estimate of that stage. The partial derivatives of f are taken by central differences.
3. **The update step.** ν = y − H ẑ⁻, S = H P⁻ Hᵀ + R with R = diag(r_arm, r_pend), and K = P⁻ Hᵀ S⁻¹. If the
   predicted estimate is within `hold` of the unstable equilibrium, |α̂⁻ − π| < `hold` modulo a turn, the row of K of
   the length factor is set to zero. Then ẑ = ẑ⁻ + K ν and P = (I − K H) P⁻ (I − K H)ᵀ + K R Kᵀ.
4. **The two numbers of a measurement.** NIS = νᵀ S⁻¹ ν, and log p = −(NIS + log det(2π S))/2, the term of one
   sampling instant of the sum of section 9.

### What the maths page gains

Six clauses, each stating what the code does today. None changes what the code computes.

1. **The covariance of the measurement noise has one entry for each angle:** R = diag(r_arm, r_pend), each Δ²/12. The
   page writes R = (Δ²/12) I.
2. **The prediction step with the augmented state,** written as formulas: the g, A, G and W of item 2 above. The page
   gives them for the four states and says the rest in words.
3. **A and G are evaluated at every stage of RK4.** The page says "integrated together", which implies it.
4. **The start of the disturbance:** d̂(0) = 0 and P_dd(0) = std², its stationary variance. The page gives the start of
   the length factor and not of the disturbance.
5. **The predicted estimate decides the Schmidt-Kalman update:** the row of the gain is zero when |α̂⁻ − π| < `hold`,
   modulo a turn. The page says "within `hold` of upright" and not whose angle.
6. **No update step at the first sampling instant:** its measurement is already the start. That sampling instant has
   no innovation, no NIS and no term in the likelihood of section 9. The page says only that the filter starts from
   the first measurement.

### The second test

The developer agreed to it on 2026-12-31: "Yes, with the EKF test". `bench.settings` must refuse a group that the form
does not have. `test_a_group_that_the_form_does_not_have_is_refused`, in `tests/test_bench.py`, asks for the group
"NMCP" and expects the error that names it.

### The checks

Proposed by Claude and agreed to by the developer with the page. What each showed at the build is in the pull request.

1. `uv run pytest` passes. Its 29 tests become 34: the new test counts four times, once per case, and the second test
   once. In the prototype the four cases take 0.3 s together.
2. Each of the 35 mistakes of the figure below, made one at a time in a copy of `estimator.py`, fails the new test.
   Claude shows the 35 results.
3. With the refusal taken out of `bench.settings`, the second test fails.
4. The test's check of its own record fails once: with the angle at 35° no update step tells the three angles apart,
   and the test says so.
5. None of the ten Python files of the root changes, so no closed-loop simulation is repeated. As agreed, this check
   read "no file of the root". The README and `CLAUDE.md` are files of the root, and each gained the EKF where it
   says what `uv run pytest` checks.
6. The six clauses are on the maths page, and the document tests pass.
7. A code review of the change, with its findings.

### What the test does not see

- **A mistake in the function f of the system model, or in its friction values.** Both computations call the same f.
  The test of the energies holds the equations of motion, without friction.
- **A default on the form that is not the value of the maths page.** Nothing compares the two.
- **The line of `run.py` that calls the estimator,** which must hand it the input of the sampling time that has just
  ended. The comparison simulations see that line.
- **A mistake that shows only later or elsewhere.** The record is 12 ms long and stays between 37° and 31° from the
  unstable equilibrium.
- **Whether 4 integration steps are enough.** The test holds the code to the count that the page states. See "Found on
  the way" below.

### What the prototype showed

![For the estimator as it is and for each of 35 mistakes made on purpose, the largest difference from the filter written out from the maths page](03-the-ekf-against-the-maths-page.png)

Each row is one estimator, and its mark is its largest difference from the filter written out, with the Jacobians by
central differences. The estimator as it is sits at least 450 times below the proposed tolerance, on each of 20 records.
Each of the 35 mistakes sits at least 8000 times above it, on the record of the test. The mildest three are about
RK4: one integration step too few, one integration step where there are four, and the Jacobians evaluated once per
integration step.

With a sampling time of 2 ms and 3 integration steps the picture is the same: the estimator as it is at 3.5e-9 at
most, the mildest mistake at 4e-2. The test takes the loop's own 1 ms and 4.

**Found on the way, and not acted on.** The estimate depends on the count of integration steps more than a smooth
system model would explain. Measured on the record of the test, with both switches off: with the loop's 4 integration
steps the estimate is up to 0.5 % of a standard deviation away from the estimate with 256 integration steps, which is
1.2e-3 rad/s in the angular velocity of the arm θ̇_1. It takes 16 integration steps to come within a millionth of a
standard deviation. With the Coulomb friction of the EKF's system model set to zero, 4 integration steps come within
about a billionth. So the cause is the Coulomb friction, whose sign function is smoothed over 0.01 rad/s. In this
record the estimate of θ̇_1 starts at zero, the middle of that smoothing, and stays within 0.1 rad/s of it for the
first five sampling instants. Not measured: the EKF's count alone in a closed-loop simulation, and the numerical
integration of the simulated plant, which has the same count of integration steps. One closed-loop measurement exists:
on 2026-12-31 the integration step of the simulated plant and of the EKF was halved together, in seven closed-loop
simulations with the NMPC, and the estimated length factor at 8 s moved by at most 0.001. Both measurements are in
`FINDINGS.md`, 2026-12-31.

## Decided by the developer

1. **2026-12-31, a test that compares the EKF with the maths page:** "Yes, after step 2.3". The option read: "A pull
   request of its own after step 2.3, with its specification first: what is compared, and to what tolerance."
2. **2026-12-31, a test that `bench.settings` refuses a group which the form does not have:** "Yes, with the EKF
   test". The option read: "It goes into the next pull request, the one with the test that compares the EKF with the
   maths page."
3. **2026-12-31, this specification:** "Agreed, build it". The option read: "I write the test and the six clauses in
   the working tree, show each of the 35 mistakes made on purpose failing the test, and hand off. I make no git step
   without your word." The two other options were the same test with CasADi's Jacobians, at a tolerance of a
   billionth of a standard deviation, and "Not yet".
