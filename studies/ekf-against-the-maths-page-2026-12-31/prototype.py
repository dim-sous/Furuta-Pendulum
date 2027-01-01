"""Prototype of the test that holds the EKF (estimator.ekf) to section 7 of the pendulum's docs/math.md. Four cases, the
EKF's two switches off and on; one record of measurements in which the pendulum passes into the angle of the
Schmidt-Kalman update; the filter written out with numpy from the page; and a list of mistakes made on purpose in a
copy of estimator.py's text, to see which ones such a test catches.

A difference is given in the filter's own scales: the estimate in its standard deviations, the covariance against
sqrt(P_ii P_jj), NIS and log p against 1 + their size.

Run from the pendulum's folder, with its code on the path:
    PYTHONPATH=. uv run --no-sync python S/prototype.py estimator.py <dt> <substeps> <records> <json to write>
The names of the mistakes are the working names of 2026-12-31; figure.py gives each its name in the developer's terms."""
import importlib.util
import sys
from pathlib import Path

import casadi as ca
import numpy as np

import bench
import config as c
import model

SOURCE = Path(sys.argv[1]).read_text()
DT = float(sys.argv[2]) if len(sys.argv) > 2 else c.DT
SUBSTEPS = int(sys.argv[3]) if len(sys.argv) > 3 else c.RK4_SUBSTEPS
SEEDS = int(sys.argv[4]) if len(sys.argv) > 4 else 20
FRICTION = dict(friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"])
# every pair of settings of one kind holds two different values, so that one taken for the other is seen
VALUES = dict(ekf_q_arm=5e-9, ekf_q_pendulum=2e-9, ekf_r_arm=1.2e-6, ekf_r_pendulum=6e-7, ekf_std_angle=0.002,
              ekf_std_rate=0.6, ekf_push_tau=0.08, ekf_push_std=0.004, ekf_length_std=0.2, ekf_length_hold=35.3)
N = 12
START = [0.1, np.deg2rad(180 - 37), 0.5, 9.0]       # 37 deg from upright, moving towards it: into the hold of 35 deg


def settings(push, learn):
    behind = (() if push else ("ekf_push_tau", "ekf_push_std")) + (() if learn else ("ekf_length_std", "ekf_length_hold"))
    values = {k: v for k, v in VALUES.items() if k not in behind}
    return bench.settings(bench.Config(sees="EKF", ekf_push=push, ekf_length=learn, **values), "EKF")


def module(source, name):
    spec = importlib.util.spec_from_loader(name, loader=None)
    m = importlib.util.module_from_spec(spec)
    exec(compile(source, name, "exec"), m.__dict__)
    return m


def reference(push, learn, dt, substeps, derivatives):
    """The filter of section 7 written out with numpy: start(y) -> (z, P) and step(z, P, u, y) -> (z, P, nis, log_p).
    Its numbers are the table VALUES, as typed on the form: the angle of the hold in degrees."""
    from types import SimpleNamespace
    s = SimpleNamespace(**(VALUES | dict(ekf_length_hold=np.deg2rad(VALUES["ekf_length_hold"]))))
    n = 4 + push + learn
    f_ca = model.dynamics(True, FRICTION["friction_arm"], FRICTION["friction_pend"], length=learn)[0]

    def f(v):                               # v = (x, u, d, s) -> xdot, the model of section 1 with the EKF's friction
        return np.asarray(f_ca(v[:4], v[4], v[5], *([v[6]] if learn else []))).ravel()

    if derivatives == "casadi":
        v_ = ca.SX.sym("v", 7)
        slopes_ca = ca.Function("slopes_of_f", [v_], [ca.jacobian(f_ca(v_[:4], v_[4], v_[5], *([v_[6]] if learn else [])), v_)])

        def slopes(v):
            return np.asarray(slopes_ca(v))
    else:
        def slopes(v, step=1e-6):
            return np.array([(f(v + step * e) - f(v - step * e)) / (2 * step) for e in np.eye(7)]).T

    W = np.diag([s.ekf_q_arm, s.ekf_q_pendulum] + [2 * s.ekf_push_std**2 / s.ekf_push_tau] * push)
    R = np.diag([s.ekf_r_arm, s.ekf_r_pendulum])
    H = np.eye(n)[:2]

    def rates(z, P, u):
        d, length = (z[4] if push else 0.0), (z[n - 1] if learn else 1.0)
        v = np.r_[z[:4], u, d, length]
        J = slopes(v)                                       # columns: x (4), u, d, s
        zdot, A, G = np.zeros(n), np.zeros((n, n)), np.zeros((n, 2 + push))
        zdot[:4], A[:4, :4], G[:4, :2] = f(v), J[:, :4], J[:, 4:6]      # L = [df/du, df/dd]
        if push:
            zdot[4], A[:4, 4], A[4, 4], G[4, 2] = -d / s.ekf_push_tau, J[:, 5], -1 / s.ekf_push_tau, 1.0
        if learn:
            A[:4, n - 1] = J[:, 6]                          # sdot = 0
        return zdot, A @ P + P @ A.T + G @ W @ G.T

    def step(z, P, u, y):
        h = dt / substeps
        for _ in range(substeps):
            k1 = rates(z, P, u)
            k2 = rates(z + h / 2 * k1[0], P + h / 2 * k1[1], u)
            k3 = rates(z + h / 2 * k2[0], P + h / 2 * k2[1], u)
            k4 = rates(z + h * k3[0], P + h * k3[1], u)
            z = z + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            P = P + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
        nu = y - H @ z
        S = H @ P @ H.T + R
        K = P @ H.T @ np.linalg.inv(S)
        held = learn and abs(np.angle(np.exp(1j * (z[1] - np.pi)))) < s.ekf_length_hold
        if held:
            K[n - 1] = 0.0
        I_KH = np.eye(n) - K @ H
        nis = nu @ np.linalg.solve(S, nu)
        step.predicted = z[1]
        return z + K @ nu, I_KH @ P @ I_KH.T + K @ R @ K.T, nis, -(nis + np.log(np.linalg.det(2 * np.pi * S))) / 2, held

    def start(y):
        z = np.r_[y, 0.0, 0.0, [0.0] * push, [1.0] * learn]
        std = [s.ekf_std_angle] * 2 + [s.ekf_std_rate] * 2 + [s.ekf_push_std] * push + [s.ekf_length_std] * learn
        return z, np.diag(np.square(std))

    return start, step


def record(x0, n, dt, seed):
    """Encoder readings y (n + 1, 2) and held torques u (n): the model itself from state x0, its pendulum 10 % longer,
    with random motor torques and random torques on the pendulum's joint."""
    rng = np.random.default_rng(seed)
    f_ca, power = model.dynamics(True, FRICTION["friction_arm"], FRICTION["friction_pend"], length=True)
    step = model.rk4_step(f_ca, power, dt, 8, length=True)
    u, d = rng.uniform(-0.05, 0.05, n), rng.uniform(-0.01, 0.01, n)
    x = [np.array(x0, float)]
    for k in range(n):
        x.append(np.asarray(step(x[-1], u[k], d[k], 1.1)[0]).ravel())
    x = np.array(x)
    return c.ENCODER_RESOLUTION * np.round(x[:, :2] / c.ENCODER_RESOLUTION), u, x


CASES = [(False, False), (True, False), (False, True), (True, True)]


def compare(source, derivatives, seed=1, verbose=False):
    """The largest difference between the estimator of `source` and the reference, over the four cases and all calls:
    the estimate in its standard deviations, the covariance against sqrt(P_ii P_jj), NIS and log p against 1 + their
    size."""
    est = module(source, "estimator_under_test")
    worst = dict(x_hat=0.0, P=0.0, nis=0.0, log_p=0.0)
    y, u, x = record(START, N, DT, seed)
    for push, learn in CASES:
        s = settings(push, learn)
        estimate = est.ekf(s, **FRICTION, dt=DT, substeps=SUBSTEPS)
        start, step = reference(push, learn, DT, SUBSTEPS, derivatives)
        got = estimate(y[0], 0.0)
        z, P = start(y[0])
        case = dict(x_hat=0.0, P=0.0, nis=0.0 if np.isnan(got[2]) else np.inf, log_p=0.0 if np.isnan(got[3]) else np.inf)
        holds, nis_seen, told = [], [], []
        for k in range(N + 1):
            if k:
                got = estimate(y[k], u[k - 1])
                z, P, nis, log_p, held = step(z, P, u[k - 1], y[k])
                holds.append(held)
                if learn:
                    away = [np.rad2deg(abs(np.angle(np.exp(1j * (a - np.pi))))) for a in (step.predicted, z[1], y[k, 1])]
                    told.append(away[0] > VALUES["ekf_length_hold"] > max(away[1:]))
                nis_seen.append(nis)
                case["nis"] = max(case["nis"], abs(got[2] - nis) / (1 + abs(nis)))
                case["log_p"] = max(case["log_p"], abs(got[3] - log_p) / (1 + abs(log_p)))
            std = np.sqrt(np.diag(P))
            case["x_hat"] = max(case["x_hat"], np.max(np.abs(got[0] - z) / std))
            case["P"] = max(case["P"], np.max(np.abs(got[1] - P) / np.outer(std, std)))
        if verbose and learn:
            print(f"    calls at which the predicted estimate is outside the hold and the updated estimate and the measurement inside: {[k + 1 for k, t in enumerate(told) if t]}")
        if verbose:
            away = np.rad2deg(np.abs(np.angle(np.exp(1j * (x[:, 1] - np.pi)))))
            print(f"  disturbance {push!s:5} length {learn!s:5}: x_hat {case['x_hat']:.1e}  P {case['P']:.1e}  nis {case['nis']:.1e}"
                  f"  log_p {case['log_p']:.1e}   held in {sum(holds)} of {N} calls; {away[0]:.1f} to {away[-1]:.1f} deg from "
                  f"upright; arm rate {x[:, 2].min():.2f} to {x[:, 2].max():.2f} rad/s; nis {min(nis_seen):.2g} to {max(nis_seen):.3g}")
        for key in worst:
            worst[key] = max(worst[key], case[key])
    return worst


MISTAKES = {
    "the process noise of the two joints swapped": ("ca.DM([settings.ekf_q_arm, settings.ekf_q_pendulum,", "ca.DM([settings.ekf_q_pendulum, settings.ekf_q_arm,"),
    "the measurement noise of the two angles swapped": ("ca.DM([settings.ekf_r_arm, settings.ekf_r_pendulum])", "ca.DM([settings.ekf_r_pendulum, settings.ekf_r_arm])"),
    "the initial std of angles and rates swapped": ("[settings.ekf_std_angle, settings.ekf_std_angle, settings.ekf_std_rate, settings.ekf_std_rate,", "[settings.ekf_std_rate, settings.ekf_std_rate, settings.ekf_std_angle, settings.ekf_std_angle,"),
    "the disturbance's noise intensity std^2/tau for 2 std^2/tau": ("[2 * settings.ekf_push_std**2 / settings.ekf_push_tau]", "[settings.ekf_push_std**2 / settings.ekf_push_tau]"),
    "the disturbance's noise intensity with std for std^2": ("[2 * settings.ekf_push_std**2 / settings.ekf_push_tau]", "[2 * settings.ekf_push_std / settings.ekf_push_tau]"),
    "the disturbance fades twice as slowly": ("-d / settings.ekf_push_tau + w[2]", "-d / (2 * settings.ekf_push_tau) + w[2]"),
    "the disturbance's initial std doubled": ("*([settings.ekf_push_std] if push else [])", "*([2 * settings.ekf_push_std] if push else [])"),
    "the disturbance's own noise enters the pendulum's joint too": ("f(x[:4], u + w[0], d + w[1], *s)", "f(x[:4], u + w[0], d + w[1] + (w[2] if push else 0), *s)"),
    "the length factor starts at 1.05": ("[1.0] * learn ", "[1.05] * learn "),
    "the length factor's initial std doubled": ("*([settings.ekf_length_std] if learn else [])", "*([2 * settings.ekf_length_std] if learn else [])"),
    "the hold taken in degrees for radians": ("np.cos(settings.ekf_length_hold)", "np.cos(np.rad2deg(settings.ekf_length_hold))"),
    "the hold turned round: held outside it": ("ca.cos(x[1]) < -np.cos(", "ca.cos(x[1]) > -np.cos("),
    "the hold decided by the arm's angle": ("ca.if_else(ca.cos(x[1]) <", "ca.if_else(ca.cos(x[0]) <"),
    "the hold decided by the estimate after the update": ("ca.if_else(ca.cos(x[1]) <", "ca.if_else(ca.cos((x + K @ nu)[1]) <"),
    "the hold decided by the measurement": ("ca.if_else(ca.cos(x[1]) <", "ca.if_else(ca.cos(y[1]) <"),
    "the hold zeroes the gain's row of the disturbance": ("        K[-1, :] = ca.if_else(ca.cos(x[1]) < -np.cos(settings.ekf_length_hold), 0, K[-1, :])", "        K[4, :] = ca.if_else(ca.cos(x[1]) < -np.cos(settings.ekf_length_hold), 0, K[4, :])"),
    "the hold never applied": ("    if learn:\n        K[-1, :] =", "    if False:\n        K[-1, :] ="),
    "the covariance update in the short form (I - K H) P": ("I_KH @ P @ I_KH.T + K @ R @ K.T, nis,", "I_KH @ P, nis,"),
    "K R K^T left out of the covariance update": ("I_KH @ P @ I_KH.T + K @ R @ K.T, nis,", "I_KH @ P @ I_KH.T, nis,"),
    "K S K^T for K R K^T in the covariance update": ("I_KH @ P @ I_KH.T + K @ R @ K.T, nis,", "I_KH @ P @ I_KH.T + K @ S @ K.T, nis,"),
    "A and G taken at the start of the RK4 step, not at each stage": ("        xdot, A, G = linearised(xs, u)\n", "        xdot, _, _ = linearised(xs, u)\n        _, A, G = linearised(x, u)\n"),
    "G W G^T left out: no process noise": ("A @ Ps + Ps @ A.T + G @ W @ G.T", "A @ Ps + Ps @ A.T"),
    "P A^T left out of the covariance's derivative": ("A @ Ps + Ps @ A.T + G @ W @ G.T", "A @ Ps + G @ W @ G.T"),
    "one RK4 step over the sampling time, whatever substeps says": ("    h = dt / substeps\n    xs, Ps = x, P\n    for _ in range(substeps):", "    h = dt\n    xs, Ps = x, P\n    for _ in range(1):"),
    "one RK4 sub-step too few": ("    h = dt / substeps\n    xs, Ps = x, P\n    for _ in range(substeps):", "    h = dt / (substeps - 1)\n    xs, Ps = x, P\n    for _ in range(substeps - 1):"),
    "RK4's last weight wrong: k4 counted twice": ("xs = xs + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])", "xs = xs + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + 2 * k4[0])"),
    "the innovation's sign turned": ("nu = y - H @ x", "nu = H @ x - y"),
    "S without R": ("S = H @ P @ H.T + R", "S = H @ P @ H.T"),
    "NIS without S^-1": ("nis = ca.dot(nu, ca.solve(S, nu))", "nis = ca.dot(nu, nu)"),
    "the log-density without its 2 pi": ("ca.log(ca.det(2 * ca.pi * S))", "ca.log(ca.det(S))"),
    "the first call updates with the first reading": ("            return x_hat, P_hat, np.nan, np.nan\n", "            x_new, P_new, nis, log_p = update(x_hat, P_hat, y)\n            x_hat, P_hat = np.asarray(x_new).ravel(), np.asarray(P_new)\n            return x_hat, P_hat, np.nan, np.nan\n"),
    "the model's friction of the arm for the pendulum's": ("f, _ = model.dynamics(True, friction_arm, friction_pend, length=learn)", "f, _ = model.dynamics(True, friction_pend, friction_arm, length=learn)"),
    "the model without friction": ("f, _ = model.dynamics(True, friction_arm, friction_pend, length=learn)", "f, _ = model.dynamics(False, friction_arm, friction_pend, length=learn)"),
    "the motor torque of the period before not used: u = 0": ("update(*predict(x_hat, P_hat, u_prev), y)", "update(*predict(x_hat, P_hat, 0.0), y)"),
    "the estimated disturbance not fed to the model": ("d, s = x[4] if push else 0, [x[n - 1]] if learn else []\n    xdot = ca.vertcat(f(x[:4], u + w[0], d + w[1], *s),", "d, s = x[4] if push else 0, [x[n - 1]] if learn else []\n    xdot = ca.vertcat(f(x[:4], u + w[0], w[1], *s),"),
}

if __name__ == "__main__":
    print(f"dt = {DT} s, substeps = {SUBSTEPS}; {N} calls after the start in each of {len(CASES)} cases")
    import time
    AS_IT_IS = {}
    for derivatives in ("casadi", "differences"):
        print(f"the code as it is, the model's derivatives by {derivatives}:")
        t0 = time.perf_counter()
        worst = compare(SOURCE, derivatives, verbose=True)
        print(f"  the largest difference:", {k: f"{v:.1e}" for k, v in worst.items()}, f"in {time.perf_counter() - t0:.2f} s")
        over = [max(compare(SOURCE, derivatives, seed=seed).values()) for seed in range(SEEDS)]
        print(f"  over {SEEDS} records (seeds 0 to {SEEDS - 1}): the largest difference of any output {max(over):.1e}")
        AS_IT_IS[derivatives] = dict(record_of_the_test=worst, over_records=over)
    print("each mistake made on purpose: the largest difference per output, then the largest of the four, against the "
          "reference with CasADi's derivatives | with differences")
    smallest, kept = {}, {}
    for name, (old, new) in MISTAKES.items():
        assert SOURCE.count(old) == 1, (name, SOURCE.count(old))
        broken = SOURCE.replace(old, new)
        row = []
        for derivatives in ("casadi", "differences"):
            try:
                worst = compare(broken, derivatives)
                row.append("  ".join(f"{k} {v:.1e}" for k, v in worst.items()) + f"  -> {max(worst.values()):.1e}")
                smallest[derivatives] = min(smallest.get(derivatives, np.inf), max(worst.values()))
                kept.setdefault(name, {})[derivatives] = worst
            except Exception as e:      # the prototype only: say what broke
                row.append(f"raised {type(e).__name__}: {str(e)[:60]}")
        print(f"  {name:62} | {row[0]} | {row[1]}")
    import json
    Path(sys.argv[5]).write_text(json.dumps(dict(dt=DT, substeps=SUBSTEPS, calls=N, as_it_is=AS_IT_IS, mistakes=kept), indent=1))
    print("the smallest of those largest differences:", {k: f"{v:.1e}" for k, v in smallest.items()}, "over", len(MISTAKES), "mistakes")
