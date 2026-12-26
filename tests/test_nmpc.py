"""The NMPC's real-time iteration (docs/math.md, section 10) solves a QP that control.py assembles by hand. Repeated on one
OCP it must end at the optimum that IPOPT finds: a mistake in a gradient or a constraint of the QP moves its end."""

import numpy as np
import pytest

import config as c
import control

N, WEIGHTS = 50, dict(q_arm=c.NMPC["q_arm"], q_pendulum=c.NMPC["q_pendulum"], q_arm_rate=0.2, q_pendulum_rate=0.3)
OCP = c.NMPC | WEIGHTS | dict(horizon=N * c.NMPC["period"], u_min=-0.0003, dt=c.DT,
                              preview=True, reference=lambda t: 0.5 - 2 * t)


@pytest.mark.parametrize("beta", [0.0, 1.0])
def test_the_real_time_iteration_repeated_ends_at_the_optimum(beta):
    x = np.array([0.1, np.deg2rad(165), -0.5, 2.0])         # the first input is free, later ones meet u_min
    converged = control.nmpc(**OCP | dict(terminal=dict(weight=beta, constraint=False)))
    u = converged(0.0, x)
    model = c.NMPC["period"], c.NMPC["substeps"], c.NMPC["friction_arm"], c.NMPC["friction_pend"]
    cost = tuple(WEIGHTS.values()), c.NMPC["r"], c.NMPC["r_change"], OCP["u_min"], OCP["u_max"]
    P, _ = control._terminal(*model, *cost, c.NMPC["rate"], False)
    refs = [OCP["reference"](k * c.NMPC["period"]) for k in range(N + 1)]
    p = np.r_[x, 0.0, refs, np.r_[beta, P.ravel()] if beta else []]
    iterate = control._one_iteration(control._over_a_period(*model), N, c.NMPC["period"], *cost, bool(beta))
    w = np.r_[np.linspace(x, [refs[-1], np.pi, 0, 0], N + 1).ravel(), np.zeros(N)]
    for _ in range(30):
        w, stats = iterate(w, p)
        assert stats["success"]
    u_all = w[4 * (N + 1):]
    assert 0 < u < 0.045 and u_all.min() == pytest.approx(OCP["u_min"], abs=1e-6)
    # 5e-7 N m apart, the tolerances of the two solvers: with stricter ones it falls to 1e-9 (2026-12-26)
    assert u_all[0] == pytest.approx(u, abs=1e-6)


def test_a_state_that_is_not_finite_stops_the_controller_and_is_said():
    controller = control.nmpc(**OCP | dict(solver="RTI"))
    x, hold = np.array([0.1, np.deg2rad(165), -0.5, 2.0]), round(c.NMPC["period"] / c.DT)
    assert np.isfinite([controller(k * c.DT, x) for k in range(hold)]).all()       # the first OCP, IPOPT's
    assert np.isnan(controller(c.NMPC["period"], x * np.nan))
    assert "did not converge" in controller.failures[0]
