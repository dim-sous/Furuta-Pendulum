"""The NMPC's OCP is written once (ocp.problem) and every solver takes it from there. Two things are held here.
The OCP, against the formulas of docs/math.md, section 10, worked out with numpy at a random point: the solvers share
it, so comparing them cannot see a mistake in it. And the real-time iteration's SQP step, against IPOPT: repeated on one
OCP it must end at IPOPT's optimum, whichever QP solver it uses, since a mistake in its QP moves its end."""

import inspect

import casadi as ca
import numpy as np
import pytest
from scipy.linalg import solve_discrete_are

import config as c
import control
import model
import ocp

N, deg, inf = 50, np.deg2rad, np.inf
START = np.array([0.1, deg(165), -0.5, 2.0])
SOFT = c.NMPC["soft"] | dict(on=True)


def settings(**changed):
    """config.NMPC's settings of the OCP, with N stages and with these changed; the others are control.nmpc's own."""
    takes = inspect.signature(ocp.problem).parameters
    return {key: value for key, value in c.NMPC.items() if key in takes} | dict(horizon=N * c.NMPC["period"]) | changed


def derivative(friction_arm, friction_pend, s=None):
    """f(x, u, d) -> the state's derivative, of the model with these friction laws and the length factor s."""
    f = model.dynamics(True, friction_arm, friction_pend, s is not None)[0]
    return lambda x, u, d: np.asarray(f(x, u, d, *([] if s is None else [s]))).ravel()


def over_a_period(f, x, u, pushes, h):
    """x one sampling time later: one RK4 step of h s for each of `pushes`, the torque on the pendulum's joint in that
    step, with the motor torque u held."""
    for d in pushes:
        k1 = f(x, u, d)
        k2 = f(x + h / 2 * k1, u, d)
        k3 = f(x + h / 2 * k2, u, d)
        k4 = f(x + h * k3, u, d)
        x = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return x


EVERYTHING = dict(control_horizon=0.1, q_arm_rate=0.2, q_pendulum_rate=0.3, u_min=-0.03, u_max=0.045,
                  rate=dict(on=True, min=-0.004, max=0.006), arm=dict(min=deg(-5), max=deg(9)),
                  pendulum=dict(min=deg(100), max=None), terminal=dict(weight=0.7, constraint=True),
                  length=True, disturbance=True, push_tau=0.05)
VARIANTS = {"soft limits": EVERYTHING | dict(soft=SOFT),
            "hard limits": EVERYTHING,
            "no weight on the arm's angle or on the input's change": EVERYTHING | dict(q_arm=0.0, r_change=0.0,
                                                                                       rate=c.NMPC["rate"])}


@pytest.mark.parametrize("variant", VARIANTS)
def test_the_ocp_is_the_one_of_the_maths_page(variant):
    s = settings(**VARIANTS[variant])
    problem, rng = ocp.problem(**s), np.random.default_rng(0)
    at, rows, period, free = problem.at, problem.rows, s["period"], round(s["control_horizon"] / s["period"])
    w = rng.normal(size=problem.w.numel())
    given = dict(state=rng.normal(size=4), previous_input=0.01, references=rng.normal(size=N + 1), length=1.1,
                 disturbance=0.004)
    p = problem.pack(**given)
    X, chosen, slack, refs = w[at["x"]], w[at["u"]][:, 0], w[at["e"]], given["references"]
    U = np.r_[chosen, X[free:N, 4]]     # u_k: chosen up to N_c; from there the stage's state carries the one before
    lowest, highest = np.array([deg(-5), deg(100)]), np.array([deg(9), inf])
    assert sorted(np.concatenate([where.ravel() for where in at.values()])) == list(range(len(w)))

    def V_f(x, ref):
        P, off = problem.P, x[0] - ref
        z = np.r_[np.sin(off), -np.sin(x[1]), x[2:]]
        return z @ P @ z + P[0, 0] * (1 - np.cos(off))**2 + P[1, 1] * (1 + np.cos(x[1]))**2

    # the cost
    stages = (s["q_pendulum"] * 2 * (1 + np.cos(X[:N, 1])) + s["q_arm"] * 2 * (1 - np.cos(X[:N, 0] - refs[:N]))
              + s["q_pendulum_rate"] * X[:N, 3]**2 + s["q_arm_rate"] * X[:N, 2]**2
              + s["r"] * U**2 + s["r_change"] * (U - X[:N, 4])**2)
    passing = s["soft"]["linear"] * slack.sum() + s["soft"]["quadratic"] * (slack**2).sum()
    ending = V_f(X[N], refs[N])
    assert problem.value(w, p) == pytest.approx(
        period * stages.sum() + s["terminal"]["weight"] * ending + period * passing, rel=1e-10)

    # the constraints: every row of g is one of these
    g = np.asarray(ca.Function("g", [problem.w, problem.p], [problem.g])(w, p)).ravel()
    low, high = problem.g_low, problem.g_high
    assert sorted(np.concatenate([where.ravel() for where in rows.values()])) == list(range(len(g)))
    f, h = derivative(s["friction_arm"], s["friction_pend"], given["length"]), period / s["substeps"]
    fading = given["disturbance"] * np.exp(-(np.arange(N * s["substeps"]) + 0.5) * h / s["push_tau"])
    reached = [np.r_[over_a_period(f, X[k, :4], U[k], pushes, h), U[k]]
               for k, pushes in enumerate(fading.reshape(N, s["substeps"]))]
    assert g[rows["dynamics"]] == pytest.approx(X[1:] - reached, abs=1e-10)
    assert not low[rows["dynamics"]].any() and not high[rows["dynamics"]].any()
    assert ("rate" in rows) == s["rate"]["on"] and ("soft" in rows) == s["soft"]["on"]
    if s["rate"]["on"]:
        assert g[rows["rate"]][:, 0] == pytest.approx(chosen - X[:free, 4], abs=1e-14)
        assert (low[rows["rate"]] == s["rate"]["min"]).all() and (high[rows["rate"]] == s["rate"]["max"]).all()
    if s["soft"]["on"]:
        assert g[rows["soft"]] == pytest.approx(np.c_[X[1:, :2] + slack, X[1:, :2] - slack], abs=1e-14)
        assert (low[rows["soft"]] == [*lowest, -inf, -inf]).all() and (high[rows["soft"]] == [inf, inf, *highest]).all()
    assert g[rows["terminal"]] == pytest.approx(ending, rel=1e-10) and low[rows["terminal"]] == -inf

    # the limits on the unknowns
    lower, upper = np.full(len(w), -inf), np.full(len(w), inf)
    lower[at["x"][0]] = upper[at["x"][0]] = [*given["state"], given["previous_input"]]
    lower[at["u"]], upper[at["u"]] = s["u_min"], s["u_max"]
    if s["soft"]["on"]:
        lower[at["e"]] = 0.0
    else:
        lower[at["x"][1:, :2]], upper[at["x"][1:, :2]] = lowest, highest
    assert all((got == expected).all() for got, expected in zip(problem.bounds(p), (lower, upper)))

    # one sampling time on: every stage takes the next one's values, and the last keeps its own
    later = problem.shifted(w, at)
    assert all((later[where[:-1]] == w[where[1:]]).all() and (later[where[-1:]] == w[where[-1:]]).all()
               for where in at.values())

    # the LQR at the upright: z = (theta - theta_ref, alpha - pi, theta_dot, alpha_dot, u_prev), viscous friction alone
    viscous = derivative(*(law | dict(coulomb=0.0, breakaway=0.0) for law in (s["friction_arm"], s["friction_pend"])))
    upright = np.array([0.0, np.pi, 0.0, 0.0])

    def stage(v):                       # (z, u) -> z one sampling time later
        return np.r_[over_a_period(viscous, upright + v[:4], v[5], np.zeros(s["substeps"]), h) - upright, v[5]]

    slopes = np.array([(stage(1e-6 * e) - stage(-1e-6 * e)) / 2e-6 for e in np.eye(6)]).T
    A, B, last = slopes[:, :5], slopes[:, 5:], np.eye(5)[4:]
    Q = period * np.diag([s["q_arm"], s["q_pendulum"], s["q_arm_rate"], s["q_pendulum_rate"], s["r_change"]])
    S, R = -period * s["r_change"] * last.T, period * np.array([[s["r"] + s["r_change"]]])
    seen = [i for i in range(5) if (s["q_arm"] or i != 0) and (s["r_change"] or i != 4)]
    P, part = np.zeros((5, 5)), np.ix_(seen, seen)
    P[part] = solve_discrete_are(A[part], B[seen], Q[part], R, s=S[seen])
    assert problem.P == pytest.approx(P, rel=1e-6, abs=1e-9)
    K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A + S.T)
    limits = [(K, min(-s["u_min"], s["u_max"]))] + [(K + last, min(-s["rate"]["min"], s["rate"]["max"]))] * s["rate"]["on"]
    level = min(b**2 / (a[0, seen] @ np.linalg.solve(P[part], a[0, seen])) for a, b in limits)
    assert high[rows["terminal"]] == pytest.approx(level, rel=1e-6)


# Together the cases switch on every setting but the terminal constraint: where that one is active, the iteration does
# not end at IPOPT's optimum, its Hessian having none of a constraint's curvature (2026-12-26, FINDINGS.md). Each
# names what its plan must meet, so that the case tests what it says: (settings, the limits met at the optimum). The
# second one's linear price of the slacks is low, so that passing a limit is traded against the rest of the cost: at
# the default, an exact penalty, a QP whose gradient was half as large ended at the same plan (2026-12-26).
CASES = {
    "rates weighed": (dict(q_arm_rate=0.2, q_pendulum_rate=0.3, u_min=-0.0003), ["an input"]),
    "control horizon, rate limits, soft limits, no terminal cost": (
        dict(control_horizon=0.1, rate=dict(on=True, min=-0.01, max=0.01), arm=dict(min=deg(-5), max=deg(9)),
             pendulum=dict(min=deg(100), max=deg(166)), soft=SOFT | dict(linear=100.0), u_min=-0.01, u_max=0.045,
             terminal=dict(weight=0.0, constraint=False)), ["an input", "a rate", "a soft limit, passed"]),
    "hard limits, the EKF's length factor and disturbance": (
        dict(arm=dict(min=deg(-5), max=deg(14)), pendulum=dict(min=deg(100), max=deg(186)), length=True,
             disturbance=True, push_tau=0.05), ["a hard limit"])}
# Tolerances tight enough to compare two plans: IPOPT's from 1e-7, HPIPM's residuals from 1e-8.
IPOPT = c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | dict(tol=1e-10, bound_relax_factor=0.0))
QP = dict(hpipm=dict(qp="hpipm", hpipm=c.NMPC["options"]["hpipm"] | dict(
              hpipm=dict(res_g_max=1e-9, res_b_max=1e-9, res_d_max=1e-9, res_m_max=1e-9))),
          qpoases=dict(qp="qpoases", qpoases=dict(printLevel="none")))       # an active-set method: the QP, exactly


@pytest.mark.parametrize("case, qp", [(case, "hpipm") for case in CASES] + [(list(CASES)[1], "qpoases")])
def test_the_sqp_step_repeated_ends_at_ipopts_optimum(case, qp):
    changed, met = CASES[case]
    s = settings(**changed)
    problem = ocp.problem(**s)
    extras = dict(length=1.1, disturbance=0.004)
    p = problem.pack(state=START, previous_input=0.0,
                     references=[0.5 - 2 * k * s["period"] for k in range(N + 1)],
                     **{name: extras[name] for name in extras if name in problem.parameters})
    best, said = ocp.ipopt(problem, IPOPT)(p)
    assert said["success"], said["status"]
    step, w = ocp.sqp_step(problem, IPOPT | QP[qp]), problem.guess(p)
    for _ in range(40 if qp == "hpipm" else 25):
        w, said = step(w, p)
        assert said["success"], said["status"]

    low, high = problem.bounds(p)
    X, u, slack = best[problem.at["x"]], best[problem.at["u"]][:, 0], best[problem.at["e"]]
    at_a_limit = np.isclose(best, low, atol=1e-7) | np.isclose(best, high, atol=1e-7)
    meets = {"an input": at_a_limit[problem.at["u"]].any() and not at_a_limit[problem.at["u"]].all(),
             "a rate": s["rate"]["on"] and np.isclose(np.abs(u - X[:len(u), 4]), s["rate"]["max"], atol=1e-7).any(),
             "a soft limit, passed": slack.size and slack.max() > 1e-3,
             "a hard limit": not s["soft"]["on"] and at_a_limit[problem.at["x"][1:, :2]].any()}
    assert all(meets[limit] for limit in met), meets
    assert np.abs(w - best).max() < 1e-5        # rad, rad/s and N m


def test_a_state_that_is_not_finite_stops_the_controller_and_is_said():
    controller = control.nmpc(**c.NMPC | dict(solver="RTI", horizon=N * c.NMPC["period"]), dt=c.DT)
    hold = round(c.NMPC["period"] / c.DT)
    assert np.isfinite([controller(k * c.DT, START) for k in range(hold)]).all()    # the first OCP, IPOPT's
    assert np.isnan(controller(c.NMPC["period"], START * np.nan))
    assert "did not converge" in controller.failures[0]
