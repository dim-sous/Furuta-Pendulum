# The prototype behind the test that holds the EKF to the maths page

Made on 2026-12-31 by Claude, on the developer's answer of that day: "Yes, after step 2.3", which stood for "A pull
request of its own after step 2.3, with its specification first: what is compared, and to what tolerance." The
specification that came of it is the pendulum's `docs/design/03-the-ekf-against-the-maths-page.md`. Every number on
that page is from the files here.

**Conditions of every result here:** the pendulum's branch `ekf-settings-typed-once` at `87e847e`, this laptop. The
estimator alone, never a closed loop. No file of the pendulum's code was changed: a mistake made on purpose is made in
a copy of the text of `estimator.py`, in memory.

## What is here

| File | What it is |
|---|---|
| `prototype.py` | the test as proposed, and 35 mistakes made on purpose: the filter of section 7 written out with numpy, compared with the estimator in four cases over 13 sampling instants |
| `prototype-1ms.log`, `prototype-1ms.json` | its output at the loop's sampling time of 1 ms with 4 integration steps, over 20 records |
| `prototype-2ms.log`, `prototype-2ms.json` | the same at 2 ms with 3 integration steps |
| `which_angle_decides.py`, `which_angle_decides.log` | at each update step: how far from the unstable equilibrium the predicted estimate, the updated estimate and the measurement are. The angle of 35.3 deg was chosen from this table |
| `integration_steps.py`, `integration_steps.log` | how far the estimate is from its value with 256 integration steps, with the EKF's Coulomb friction and without it |
| `figure.py`, `mistakes.png` | the figure of the design page, drawn from `prototype-1ms.json` |
| `labels.py` | the name of each mistake in the developer's terms, for the figure and for `breaks.py` |
| `margins.py`, `margins.log` | after the build: how far the estimator as it is sits from the filter written out, by the built test's own functions |
| `breaks.py`, `breaks.log` | after the build, checks 2, 3 and 4 of the design page: each of the 35 mistakes made alone in a copy of the built code, and the built tests run there |

## How each was made

From the pendulum's folder, with S this folder:

```
PYTHONPATH=. uv run --no-sync python S/prototype.py estimator.py 0.001 4 20 S/prototype-1ms.json > S/prototype-1ms.log
PYTHONPATH=. uv run --no-sync python S/prototype.py estimator.py 0.002 3 20 S/prototype-2ms.json > S/prototype-2ms.log
PYTHONPATH=.:S uv run --no-sync python S/which_angle_decides.py estimator.py > S/which_angle_decides.log
PYTHONPATH=.:S uv run --no-sync python S/integration_steps.py estimator.py > S/integration_steps.log
PYTHONPATH=S uv run --no-sync python S/figure.py S/prototype-1ms.json S/mistakes.png
PYTHONPATH=.:tests uv run --no-sync python S/margins.py > S/margins.log              # after the build
PYTHONPATH=.:S uv run --no-sync python S/breaks.py . <a scratch folder> > S/breaks.log   # after the build
```

## What they showed

A difference is counted in the filter's own scales: the estimate in its standard deviations, the covariance against
√(P_ii P_jj), the NIS and log p against 1 + their size.

- **The estimator as it is agrees with the filter written out.** With the Jacobians of the system model by central
  differences (step 1e-6), the largest difference over 20 records is 2.2e-9. With CasADi's Jacobians it is 9.3e-13.
- **Each of the 35 mistakes is seen.** The mildest, one integration step too few per sampling time, gives a difference
  of 8.0e-3. The next two are also about RK4: 3.8e-2 and 5.9e-2.
- **At 2 ms with 3 integration steps** the estimator as it is differs by 3.5e-9 at most, and the mildest mistake by
  4.2e-2.
- **With an angle of 35.3 deg,** the fourth update step tells the predicted estimate (35.44 deg, outside) from the
  updated estimate (35.18 deg) and from the measurement (34.98 deg), both inside.
- **The estimate is not converged at 4 integration steps** while the Coulomb friction of the EKF's system model is on:
  `FINDINGS.md`, 2026-12-31, "the EKF's prediction step at 4 integration steps".

## What the build showed, on the working tree on top of `87e847e`

- **`uv run pytest`:** 34 passed; 29 before.
- **`margins.log`:** by the built test's own functions the estimator as it is differs by 1.8e-9 at most, the
  number of the prototype.
- **`breaks.log`, check 2:** the new test fails for 35 of the 35 mistakes: in all four cases for 19 of them, in two
  cases for 15, in one case for 1. The first failure is at the start for 5, at the first update step for 24, and at
  the fourth or fifth update step for 6, the ones about the Schmidt-Kalman update. The 11 tests of the bench and of
  the EKF's settings that there were before pass for 33 of the 35. The two that they see, read by hand in the copy:
  the Schmidt-Kalman update never applied (`test_every_setting_of_the_ekf_is_read`: its angle is then never read),
  and the sign of the innovation turned (`test_the_simulation_plugs_into_the_bench`: the state stops being finite
  at 0.017 s).
- **`breaks.log`, check 3:** with the refusal taken out of `bench.settings`, the second test fails: "DID NOT RAISE
  ValueError".
- **`breaks.log`, check 4:** with the angle at 35 deg, the two cases with the length factor fail: "the record no
  longer tells which angle decides the hold". The other two pass.
- **The first pass of `breaks.py` was not valid in one column:** its copy had no git folder, so the bench's tests
  failed there whatever the estimator. The copy now takes the git folder along, and the log is of the second pass.

## Not done here

Design B of the design page, a consistency test with the NEES and the NIS, was not prototyped. The numbers on the page
about it are derived from the χ² distribution, not measured.
