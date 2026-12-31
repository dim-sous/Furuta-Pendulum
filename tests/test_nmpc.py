"""The NMPC's OCP is written once (nmpc.problem) and every solver takes it from there. Two things are held here.
The OCP, against the formulas of docs/math.md, section 10, worked out with numpy at a random point: the solvers share
it, so comparing them cannot see a mistake in it. And the real-time iteration's SQP step, against IPOPT: repeated on one
OCP it must end at IPOPT's optimum, whichever QP solver it uses, since a mistake in its QP moves its end. The settings
come as in a run, through the form (bench.settings): every one of them must be read, and none may be dropped without a
word."""

import casadi as ca
import numpy as np
import pytest
from scipy.linalg import solve_discrete_are

import bench
import config as c
import model
import nmpc

N, deg, inf = 50, np.deg2rad, np.inf
START = np.array([0.1, deg(165), -0.5, 2.0])
MODEL = dict(friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"])     # the NMPC's, as in a run
FROM_THE_EKF = dict(length=True, push_tau=0.05)     # what the EKF adds: its length factor, its disturbance's fading


def settings(**changed):
    """The NMPC's settings as the bench hands them, with N stages and with these changed: each named as on the form
    without its `nmpc_`, and in the form's unit, so a limit of an angle in degrees. The EKF estimates a disturbance
    here, so that the form lets the NMPC predict with one."""
    changed = dict(horizon=N * bench.Config().nmpc_period) | changed
    cfg = bench.Config(controller="NMPC", sees="EKF", ekf_push=True,
                       **{f"nmpc_{name}": value for name, value in changed.items()})
    return bench.settings(cfg, "NMPC")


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


EVERYTHING = dict(control_horizon=0.1, q_arm_rate=0.2, q_pendulum_rate=0.3, u_min=-0.03, u_max=0.045, rate=True,
                  rate_min=-0.004, rate_max=0.006, theta_min=-5, theta_max=9, alpha_min=100, terminal_weight=0.7,
                  terminal_set=True, disturbance=True)
RATE_LIMITS = ("rate", "rate_min", "rate_max")
VARIANTS = {"soft limits": EVERYTHING | dict(soft=True),
            "hard limits": EVERYTHING,
            "no weight on the arm's angle or on the input's change":
                {name: value for name, value in EVERYTHING.items() if name not in RATE_LIMITS}
                | dict(q_arm=0.0, r_change=0.0)}


@pytest.mark.parametrize("variant", VARIANTS)
def test_the_ocp_is_the_one_of_the_maths_page(variant):
    s = settings(**VARIANTS[variant])
    problem, rng = nmpc.problem(s, **MODEL, **FROM_THE_EKF), np.random.default_rng(0)
    at, rows, period, free = problem.at, problem.rows, s.nmpc_period, round(s.nmpc_control_horizon / s.nmpc_period)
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
    stages = (s.nmpc_q_pendulum * 2 * (1 + np.cos(X[:N, 1])) + s.nmpc_q_arm * 2 * (1 - np.cos(X[:N, 0] - refs[:N]))
              + s.nmpc_q_pendulum_rate * X[:N, 3]**2 + s.nmpc_q_arm_rate * X[:N, 2]**2
              + s.nmpc_r * U**2 + s.nmpc_r_change * (U - X[:N, 4])**2)
    passing = s.nmpc_soft_linear * slack.sum() + s.nmpc_soft_quadratic * (slack**2).sum()
    ending = V_f(X[N], refs[N])
    assert problem.value(w, p) == pytest.approx(
        period * stages.sum() + s.nmpc_terminal_weight * ending + period * passing, rel=1e-10)

    # the constraints: every row of g is one of these
    g = np.asarray(ca.Function("g", [problem.w, problem.p], [problem.g])(w, p)).ravel()
    low, high = problem.g_low, problem.g_high
    assert sorted(np.concatenate([where.ravel() for where in rows.values()])) == list(range(len(g)))
    f, h = derivative(MODEL["friction_arm"], MODEL["friction_pend"], given["length"]), period / s.nmpc_substeps
    fading = given["disturbance"] * np.exp(-(np.arange(N * s.nmpc_substeps) + 0.5) * h / FROM_THE_EKF["push_tau"])
    reached = [np.r_[over_a_period(f, X[k, :4], U[k], pushes, h), U[k]]
               for k, pushes in enumerate(fading.reshape(N, s.nmpc_substeps))]
    assert g[rows["dynamics"]] == pytest.approx(X[1:] - reached, abs=1e-10)
    assert not low[rows["dynamics"]].any() and not high[rows["dynamics"]].any()
    assert ("rate" in rows) == s.nmpc_rate and ("soft" in rows) == s.nmpc_soft
    if s.nmpc_rate:
        assert g[rows["rate"]][:, 0] == pytest.approx(chosen - X[:free, 4], abs=1e-14)
        assert (low[rows["rate"]] == s.nmpc_rate_min).all() and (high[rows["rate"]] == s.nmpc_rate_max).all()
    if s.nmpc_soft:
        assert g[rows["soft"]] == pytest.approx(np.c_[X[1:, :2] + slack, X[1:, :2] - slack], abs=1e-14)
        assert (low[rows["soft"]] == [*lowest, -inf, -inf]).all() and (high[rows["soft"]] == [inf, inf, *highest]).all()
    assert g[rows["terminal"]] == pytest.approx(ending, rel=1e-10) and low[rows["terminal"]] == -inf

    # the limits on the unknowns
    lower, upper = np.full(len(w), -inf), np.full(len(w), inf)
    lower[at["x"][0]] = upper[at["x"][0]] = [*given["state"], given["previous_input"]]
    lower[at["u"]], upper[at["u"]] = s.nmpc_u_min, s.nmpc_u_max
    if s.nmpc_soft:
        lower[at["e"]] = 0.0
    else:
        lower[at["x"][1:, :2]], upper[at["x"][1:, :2]] = lowest, highest
    assert all((got == expected).all() for got, expected in zip(problem.bounds(p), (lower, upper)))

    # one sampling time on: every stage takes the next one's values, and the last keeps its own
    later = problem.shifted(w, at)
    assert all((later[where[:-1]] == w[where[1:]]).all() and (later[where[-1:]] == w[where[-1:]]).all()
               for where in at.values())

    # the LQR at the upright: z = (theta - theta_ref, alpha - pi, theta_dot, alpha_dot, u_prev), viscous friction alone
    viscous = derivative(*(law | dict(coulomb=0.0, breakaway=0.0) for law in MODEL.values()))
    upright = np.array([0.0, np.pi, 0.0, 0.0])

    def stage(v):                       # (z, u) -> z one sampling time later
        return np.r_[over_a_period(viscous, upright + v[:4], v[5], np.zeros(s.nmpc_substeps), h) - upright, v[5]]

    slopes = np.array([(stage(1e-6 * e) - stage(-1e-6 * e)) / 2e-6 for e in np.eye(6)]).T
    A, B, last = slopes[:, :5], slopes[:, 5:], np.eye(5)[4:]
    weights = [s.nmpc_q_arm, s.nmpc_q_pendulum, s.nmpc_q_arm_rate, s.nmpc_q_pendulum_rate, s.nmpc_r_change]
    Q = period * np.diag(weights)
    S, R = -period * s.nmpc_r_change * last.T, period * np.array([[s.nmpc_r + s.nmpc_r_change]])
    seen = [i for i in range(5) if (s.nmpc_q_arm or i != 0) and (s.nmpc_r_change or i != 4)]
    P, part = np.zeros((5, 5)), np.ix_(seen, seen)
    P[part] = solve_discrete_are(A[part], B[seen], Q[part], R, s=S[seen])
    assert problem.P == pytest.approx(P, rel=1e-6, abs=1e-9)
    K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A + S.T)
    limits = ([(K, min(-s.nmpc_u_min, s.nmpc_u_max))]
              + [(K + last, min(-s.nmpc_rate_min, s.nmpc_rate_max))] * s.nmpc_rate)
    level = min(b**2 / (a[0, seen] @ np.linalg.solve(P[part], a[0, seen])) for a, b in limits)
    assert high[rows["terminal"]] == pytest.approx(level, rel=1e-6)


# Together the cases switch on every setting but the terminal constraint: where that one is active, the iteration does
# not end at IPOPT's optimum, its Hessian having none of a constraint's curvature (2026-12-26, FINDINGS.md). Each
# names what its plan must meet, so that the case tests what it says: (settings, what the EKF adds, the limits met at
# the optimum). The second one's linear price of the slacks is low, so that passing a limit is traded against the rest
# of the cost: at the default, an exact penalty, a QP whose gradient was half as large ended at the same plan
# (2026-12-26).
CASES = {
    "rates weighed": (dict(q_arm_rate=0.2, q_pendulum_rate=0.3, u_min=-0.0003), {}, ["an input"]),
    "control horizon, rate limits, soft limits, no terminal cost": (
        dict(control_horizon=0.1, rate=True, rate_min=-0.01, rate_max=0.01, theta_min=-5, theta_max=9, alpha_min=100,
             alpha_max=166, soft=True, soft_linear=100.0, u_min=-0.01, u_max=0.045, terminal_weight=0.0,
             terminal_set=False), {}, ["an input", "a rate", "a soft limit, passed"]),
    "hard limits, the EKF's length factor and disturbance": (
        dict(theta_min=-5, theta_max=14, alpha_min=100, alpha_max=186, disturbance=True), FROM_THE_EKF,
        ["a hard limit"])}
# Tolerances tight enough to compare two plans: IPOPT's from 1e-7, HPIPM's residuals from 1e-8.
IPOPT = c.NMPC_OPTIONS | dict(ipopt=c.NMPC_OPTIONS["ipopt"] | dict(tol=1e-10, bound_relax_factor=0.0))
QP = dict(hpipm=dict(qp="hpipm", hpipm=c.NMPC_OPTIONS["hpipm"] | dict(
              hpipm=dict(res_g_max=1e-9, res_b_max=1e-9, res_d_max=1e-9, res_m_max=1e-9))),
          qpoases=dict(qp="qpoases", qpoases=dict(printLevel="none")))       # an active-set method: the QP, exactly


@pytest.mark.parametrize("case, qp", [(case, "hpipm") for case in CASES] + [(list(CASES)[1], "qpoases")])
def test_the_sqp_step_repeated_ends_at_ipopts_optimum(case, qp):
    changed, added, met = CASES[case]
    s = settings(**changed)
    problem = nmpc.problem(s, **MODEL, **added)
    extras = dict(length=1.1, disturbance=0.004)
    p = problem.pack(state=START, previous_input=0.0,
                     references=[0.5 - 2 * k * s.nmpc_period for k in range(N + 1)],
                     **{name: extras[name] for name in extras if name in problem.parameters})
    best, said = nmpc.ipopt(problem, IPOPT)(p)
    assert said["success"], said["status"]
    step, w = nmpc.sqp_step(problem, IPOPT | QP[qp]), problem.guess(p)
    for _ in range(40 if qp == "hpipm" else 25):
        w, said = step(w, p)
        assert said["success"], said["status"]

    low, high = problem.bounds(p)
    X, u, slack = best[problem.at["x"]], best[problem.at["u"]][:, 0], best[problem.at["e"]]
    at_a_limit = np.isclose(best, low, atol=1e-7) | np.isclose(best, high, atol=1e-7)
    meets = {"an input": at_a_limit[problem.at["u"]].any() and not at_a_limit[problem.at["u"]].all(),
             "a rate": s.nmpc_rate and np.isclose(np.abs(u - X[:len(u), 4]), s.nmpc_rate_max, atol=1e-7).any(),
             "a soft limit, passed": slack.size and slack.max() > 1e-3,
             "a hard limit": not s.nmpc_soft and at_a_limit[problem.at["x"][1:, :2]].any()}
    assert all(meets[limit] for limit in met), meets
    assert np.abs(w - best).max() < 1e-5        # rad, rad/s and N m


def test_a_state_that_is_not_finite_stops_the_controller_and_is_said():
    s = settings(solver="RTI")
    controller = nmpc.controller(s, dt=c.DT, **MODEL)
    hold = round(s.nmpc_period / c.DT)
    assert np.isfinite([controller(k * c.DT, START) for k in range(hold)]).all()    # the first OCP, IPOPT's
    assert np.isnan(controller(s.nmpc_period, START * np.nan))
    assert "did not converge" in controller.failures[0]


def test_every_setting_of_the_nmpc_is_read():
    """A setting that is declared on the form and that nothing reads would be typed there and change nothing, without a
    word. The OCP is written with every switch on, and the controller is built with the default settings; each setting
    that they read is noted."""
    read = set()

    class Noting:
        def __init__(self, held):
            self.held = held

        def __getattr__(self, name):
            read.add(name)
            return getattr(self.held, name)

    nmpc.problem(Noting(settings(**VARIANTS["soft limits"])), **MODEL, **FROM_THE_EKF)
    nmpc.controller(Noting(settings()), dt=c.DT, **MODEL)
    never = sorted(set(vars(settings())) - read)
    assert not never, f"declared in the form's group NMPC and never read by nmpc.py: {never}"


def test_a_disturbance_that_nothing_estimates_is_refused():
    """The form lets the NMPC predict with a disturbance only while the EKF estimates one. A caller that does not come
    through the form is refused where the OCP is written."""
    with pytest.raises(ValueError, match="nmpc_disturbance"):
        nmpc.problem(settings(disturbance=True), **MODEL)
