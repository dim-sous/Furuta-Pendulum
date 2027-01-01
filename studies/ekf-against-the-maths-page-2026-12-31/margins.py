"""How far the estimator as it is sits from the filter written out, by the built test's own functions: the largest
difference of each output over the 13 samples, per case. Run from the pendulum's folder:
    PYTHONPATH=.:tests uv run --no-sync python S/margins.py > S/margins.log"""
import numpy as np

import bench
import config as c
import estimator
import test_estimator as t

t.TOLERANCE = 0.0                       # _apart then returns every output with its difference
for case, (push, learn) in t.CASES.items():
    off = ("push_",) * (not push) + ("length_",) * (not learn)
    cfg = bench.Config(sees="EKF", ekf_push=push, ekf_length=learn,
                       **{f"ekf_{name}": value for name, value in t.TYPED.items() if not name.startswith(off)})
    estimate = estimator.ekf(bench.settings(cfg, "EKF"), **t.MODEL, dt=c.DT, substeps=c.RK4_SUBSTEPS)
    (start, step), (y, u) = t._filter_of_the_page(push, learn), t._record()
    z, P = start(y[0])
    worst = dict(t._apart(estimate(y[0], 0.0), z, P))
    for k in range(1, t.N + 1):
        z, P, nis, log_p, predicted = step(z, P, u[k - 1], y[k])
        for name, value in t._apart(estimate(y[k], u[k - 1]), z, P, nis, log_p).items():
            worst[name] = max(worst.get(name, 0.0), value)
    print(f"{case:24}", {name: f"{value:.1e}" for name, value in worst.items()})
