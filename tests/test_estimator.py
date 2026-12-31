"""Two things are held here. The EKF, against the formulas of docs/math.md, section 7: the filter is worked out a second
time with numpy on one record of readings and compared at every sample, as the NMPC's OCP is in test_nmpc.py. What is
compared, the tolerance and what this does not see: docs/design/03-the-ekf-against-the-maths-page.md. And the EKF's
settings, which come as in a run, through the form (bench.settings): every one of them must be read."""

import numpy as np
import pytest

import bench
import config as c
import estimator
import model

MODEL = dict(friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"])     # the EKF's, as in a run
# The EKF's settings as typed on the form, each without its `ekf_`. No two of a kind are equal and none is its default,
# so that one taken for another shows.
TYPED = dict(q_arm=5e-9, q_pendulum=2e-9, r_arm=1.2e-6, r_pendulum=6e-7, std_angle=0.002, std_rate=0.6, push_tau=0.08,
             push_std=0.004, length_std=0.2, length_hold=35.3)
CASES = {"the four states": (False, False), "with the disturbance": (True, False),
         "with the length factor": (False, True), "with both": (True, True)}
# In each output's own scale (_apart). Measured on 20 records: the estimator is at most 2.2e-9 from the filter written
# out, which is the error of the central differences below; the mildest of 35 mistakes made on purpose in the
# estimator, one RK4 sub-step too few, is 8e-3 from it.
TOLERANCE = 1e-6
N = 12                                                                                     # update steps in the record


def _from_upright(alpha):
    """How far the pendulum's angle alpha is from upright [rad], whichever way round."""
    return abs(np.angle(np.exp(1j * (alpha - np.pi))))


def _record():
    """Encoder readings y (N + 1 of them) and the torques u held between them (N). The EKF's own model with a pendulum
    10% longer starts 37 deg short of upright, moving towards it, under random motor torques and random torques on the
    pendulum's joint, in 8 RK4 sub-steps per sample. The truth is inside the model here: the test compares two
    computations of one filter, never an estimate with the truth."""
    rng = np.random.default_rng(1)
    step = model.rk4_step(*model.dynamics(True, **MODEL, length=True), c.DT, 8, length=True)
    u, d = rng.uniform(-0.05, 0.05, N), rng.uniform(-0.01, 0.01, N)
    x = [np.array([0.1, np.deg2rad(180 - 37), 0.5, 9.0])]
    for k in range(N):
        x.append(np.asarray(step(x[-1], u[k], d[k], 1.1)[0]).ravel())
    return c.ENCODER_RESOLUTION * np.round(np.array(x)[:, :2] / c.ENCODER_RESOLUTION), u


def _filter_of_the_page(push, learn):
    """start(y) -> (z, P) and step(z, P, u, y) -> (z, P, nis, log_p, z before the update): section 7 written out, on
    the state z = (x, d if push, s if learn), with the numbers of TYPED. The model's f is evaluated numerically and
    its slopes are taken by central differences."""
    n, t = 4 + push + learn, TYPED
    f_model = model.dynamics(True, **MODEL, length=learn)[0]
    W = np.diag([t["q_arm"], t["q_pendulum"]] + [2 * t["push_std"]**2 / t["push_tau"]] * push)
    R, H = np.diag([t["r_arm"], t["r_pendulum"]]), np.eye(n)[:2]

    def f(v):                                                               # v = (x, u, d, s) -> the state's derivative
        return np.asarray(f_model(v[:4], v[4], v[5], *([v[6]] if learn else []))).ravel()

    def rates(z, P, u):
        d, s = z[4] if push else 0.0, z[n - 1] if learn else 1.0
        v = np.r_[z[:4], u, d, s]
        slopes = np.array([(f(v + 1e-6 * e) - f(v - 1e-6 * e)) / 2e-6 for e in np.eye(7)]).T    # df/d(x, u, d, s)
        g, A, G = np.zeros(n), np.zeros((n, n)), np.zeros((n, 2 + push))
        g[:4], A[:4, :4], G[:4, :2] = f(v), slopes[:, :4], slopes[:, 4:6]                       # L = [df/du, df/dd]
        if push:
            g[4], A[:4, 4], A[4, 4], G[4, 2] = -d / t["push_tau"], slopes[:, 5], -1 / t["push_tau"], 1.0
        if learn:
            A[:4, n - 1] = slopes[:, 6]                                                         # and sdot = 0
        return g, A @ P + P @ A.T + G @ W @ G.T

    def start(y):
        std = [t["std_angle"]] * 2 + [t["std_rate"]] * 2 + [t["push_std"]] * push + [t["length_std"]] * learn
        return np.r_[y, 0.0, 0.0, [0.0] * push, [1.0] * learn], np.diag(np.square(std))

    def step(z, P, u, y):
        h = c.DT / c.RK4_SUBSTEPS
        for _ in range(c.RK4_SUBSTEPS):
            k1 = rates(z, P, u)
            k2 = rates(z + h / 2 * k1[0], P + h / 2 * k1[1], u)
            k3 = rates(z + h / 2 * k2[0], P + h / 2 * k2[1], u)
            k4 = rates(z + h * k3[0], P + h * k3[1], u)
            z = z + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            P = P + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        nu, S = y - H @ z, H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        if learn and _from_upright(z[1]) < np.deg2rad(t["length_hold"]):
            K[n - 1] = 0.0
        I_KH, nis = np.eye(n) - K @ H, nu @ np.linalg.solve(S, nu)
        return z + K @ nu, I_KH @ P @ I_KH.T + K @ R @ K.T, nis, -(nis + np.log(np.linalg.det(2 * np.pi * S))) / 2, z

    return start, step


def _apart(got, z, P, nis=None, log_p=None):
    """The outputs of the estimator that are not those of the filter written out, each with how far it is: the estimate
    in its own standard deviations, the covariance against sqrt(P_ii P_jj), NIS and log p against 1 + their size. At
    the start there is no innovation, so the estimator's NIS and log p must be NaN."""
    std = np.sqrt(np.diag(P))
    far = {"estimate": np.max(np.abs(got[0] - z) / std), "covariance": np.max(np.abs(got[1] - P) / np.outer(std, std))}
    if nis is None:
        far |= {name: 0.0 if np.isnan(value) else np.inf for name, value in (("NIS", got[2]), ("log p", got[3]))}
    else:
        far |= {"NIS": abs(got[2] - nis) / (1 + abs(nis)), "log p": abs(got[3] - log_p) / (1 + abs(log_p))}
    return {name: float(value) for name, value in far.items() if not value < TOLERANCE}


@pytest.mark.parametrize("case", CASES)
def test_the_ekf_is_the_one_of_the_maths_page(case):
    push, learn = CASES[case]
    off = ("push_",) * (not push) + ("length_",) * (not learn)              # behind a switch that is off: not typed
    cfg = bench.Config(sees="EKF", ekf_push=push, ekf_length=learn,
                       **{f"ekf_{name}": value for name, value in TYPED.items() if not name.startswith(off)})
    estimate = estimator.ekf(bench.settings(cfg, "EKF"), **MODEL, dt=c.DT, substeps=c.RK4_SUBSTEPS)
    (start, step), (y, u), hold = _filter_of_the_page(push, learn), _record(), np.deg2rad(TYPED["length_hold"])
    z, P = start(y[0])
    assert not (far := _apart(estimate(y[0], 0.0), z, P)), f"at the start: {far}"
    held, told = [], []
    for k in range(1, N + 1):
        z, P, nis, log_p, predicted = step(z, P, u[k - 1], y[k])
        assert not (far := _apart(estimate(y[k], u[k - 1]), z, P, nis, log_p)), f"at update step {k} of {N}: {far}"
        held.append(_from_upright(predicted[1]) < hold)
        told.append(not held[-1] and max(_from_upright(z[1]), _from_upright(y[k, 1])) < hold)
    # The hold of 35.3 deg is chosen for this record: the pendulum passes into it, and at update step 4 the predicted
    # estimate is still outside it (35.44 deg) while the updated estimate (35.18 deg) and the reading (34.98 deg) are
    # inside, so the test tells which of the three decides. A changed model must not take that away without a word.
    assert not learn or (any(held) and any(told)), "the record no longer tells which angle decides the hold"


def test_every_setting_of_the_ekf_is_read():
    """A setting that is declared on the form and that nothing reads would be typed there and change nothing, without a
    word. The EKF is built with both of its switches on; each setting that it reads is noted."""
    read = set()

    class Noting:
        def __init__(self, held):
            self.held = held

        def __getattr__(self, name):
            read.add(name)
            return getattr(self.held, name)

    held = bench.settings(bench.Config(sees="EKF", ekf_push=True, ekf_length=True), "EKF")
    estimator.ekf(Noting(held), friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"], dt=c.DT,
                  substeps=c.RK4_SUBSTEPS)
    never = sorted(set(vars(held)) - read)
    assert not never, f"declared in the form's group EKF and never read by estimator.py: {never}"
