"""Controllers, chosen per run (bench.py). Each returns controller(t, x) -> motor torque [N m],
called once per sample period. x holds the four states; estimated by the EKF, they are followed by its extra
states, if any (estimator.py), which only the NMPC reads. `reference(t)` is the arm angle to hold [rad]."""
import fcntl
import hashlib
import subprocess
import tempfile
import time
from pathlib import Path

import casadi as ca
import numpy as np
from scipy.linalg import solve_discrete_are

import config as c
import model

GAINS = ("Kp_pendulum", "Ki_pendulum", "Kd_pendulum", "Kp_arm", "Ki_arm", "Kd_arm")   # order of the gain vector


def _wrap(a):
    """a wrapped to [-pi, pi), computed as NumPy's (a + pi) % (2 pi) - pi does, so results match to the bit."""
    r = ca.fmod(a + np.pi, 2 * np.pi)
    return ca.if_else(r < 0, r + 2 * np.pi, r) - np.pi


# One sample of the two summed PIDs, written once as a CasADi function so that the simulation (pid below) and the
# tuner (tune.py) use the same law:
#   v = Kp_pendulum e - Kd_pendulum alpha_dot + Kp_arm e_arm - Kd_arm theta_dot + I,    u = sat(v) to +-MAX_TORQUE,
# with e = pi - alpha and e_arm = theta_ref - theta, both wrapped to [-pi, pi) (the shortest way to the target, so a
# whole turn of the arm counts as none). I is the integral term of both loops in one state, in N m: the
# forward-Euler sum of dt (Ki_pendulum e + Ki_arm e_arm) (Astrom & Murray 2021, sec. 11.5), with conditional
# integration against windup (Astrom & Hagglund 2006, sec. 3.5): a sample's increment is dropped when the torque is capped and the
# increment would push it further into the cap. The D terms act on the measured rates rather than on de/dt, so
# the 2 pi jumps of the wraps never kick them.
# pid_step(x, theta_ref, integral, gains, dt, cap) -> (u, integral after the sample, errors [e, e_arm]); cap is
# MAX_TORQUE in the simulation (inf disables it).
_x, _integral, _gains = ca.SX.sym("x", 4), ca.SX.sym("integral"), ca.SX.sym("gains", 6)
_ref, _dt, _cap = ca.SX.sym("theta_ref"), ca.SX.sym("dt"), ca.SX.sym("cap")
_errors = ca.vertcat(_wrap(np.pi - _x[1]), _wrap(_ref - _x[0]))
_v = (_gains[0] * _errors[0] - _gains[2] * _x[3] + _gains[3] * _errors[1] - _gains[5] * _x[2] + _integral)
_u = ca.fmin(ca.fmax(_v, -_cap), _cap)
_increment = _dt * (_gains[1] * _errors[0] + _gains[4] * _errors[1])
_winding_up = ca.logic_or(ca.logic_and(_v > _cap, _increment > 0), ca.logic_and(_v < -_cap, _increment < 0))
pid_step = ca.Function("pid_step", [_x, _ref, _integral, _gains, _dt, _cap],
                       [_u, _integral + ca.if_else(_winding_up, 0, _increment), _errors])


def open_loop(torque):
    """Applies the prescribed signal torque(t) [N m] and ignores the state."""
    return lambda t, x: torque(t)


def pid(Kp_pendulum, Ki_pendulum, Kd_pendulum, Kp_arm, Ki_arm, Kd_arm, dt, reference=lambda t: 0.0):
    """The two summed PIDs of pid_step, holding the pendulum upright and the arm at reference(t); the controller keeps
    its integral between samples. With the arm gains at 0 this is the pendulum-only PID."""
    gains = [Kp_pendulum, Ki_pendulum, Kd_pendulum, Kp_arm, Ki_arm, Kd_arm]
    integral = 0.0

    def controller(t, x):
        nonlocal integral
        u, integral, _ = pid_step(x[:4], reference(t), integral, gains, dt, c.MAX_TORQUE)
        return float(u)

    return controller


def swing_up(gains, k, enter, leave, dt, reference=lambda t: 0.0):
    """Energy-control swing-up (Astrom & Furuta 2000) that hands over to the PID near upright.

    The PID with `gains` takes over when the pendulum comes within `enter` [rad] of upright, and hands back only
    when it falls beyond `leave` [rad] (hysteresis); its integral restarts from 0 at each hand-over. The arm follows
    reference(t) under the PID only. Swinging up,
    u = -sat(k (E_up - E) sign(alpha_dot cos alpha)), saturated at config.MAX_TORQUE, where
    E = J_pivot alpha_dot^2 / 2 + m_p g d_p (1 - cos alpha) is the pendulum's energy about its pivot (0 hanging,
    E_up = 2 m_p g d_p upright) and k [N m/J] the gain. Since dE/dt = -m_p L_a d_p cos(alpha) alpha_dot theta_ddot
    plus arm-speed terms, this torque pumps energy in below E_up and out above it. At exact rest sign(0) is taken
    as +1, so the swing-up starts by itself.
    """
    d_pend, j_pend = model.rod(c.PLANT["m_pend"], c.PLANT["l_pend"])
    j_pivot = j_pend + c.PLANT["m_pend"] * d_pend**2
    mgd = c.PLANT["m_pend"] * c.G * d_pend
    e_up = 2 * mgd
    balance = None

    def controller(t, x):
        nonlocal balance
        error = abs((np.pi - x[1] + np.pi) % (2 * np.pi) - np.pi)
        if error < enter or (balance is not None and error < leave):
            if balance is None:
                balance = pid(**gains, dt=dt, reference=reference)
            return balance(t, x)
        balance = None
        energy = 0.5 * j_pivot * x[3] ** 2 + mgd * (1 - np.cos(x[1]))
        direction = np.sign(x[3] * np.cos(x[1])) or 1.0
        return float(np.clip(-k * (e_up - energy) * direction, -c.MAX_TORQUE, c.MAX_TORQUE))

    return controller


def nmpc(solver, period, substeps, horizon, control_horizon, q_pendulum, q_arm, q_pendulum_rate, q_arm_rate, r,
         r_change, u_min, u_max, rate, arm, pendulum, soft, terminal, disturbance, friction_arm, friction_pend, preview,
         ipopt, ipopt_warm, dt, length=False, push_tau=None, reference=lambda t: 0.0):
    """Nonlinear model predictive control: one law swings the pendulum up and balances it, with no switching.

    It samples every `period` s, a multiple of the loop's sample period dt, and holds its torque in between.
    Each of its samples it solves, from the state x it sees and the torque u_prev it applied the sample before,
        minimize over u_0 .. u_{N-1}:   period sum_{k=0}^{N-1} l(x_k, u_k, u_k - u_{k-1}),    u_{-1} = u_prev,
        l = q_pendulum 2 (1 + cos alpha) + q_arm 2 (1 - cos(theta - theta_ref,k)) + q_pendulum_rate alpha_dot^2
            + q_arm_rate theta_dot^2 + r u^2 + r_change (u_k - u_{k-1})^2,
        subject to x_0 = x,  x_{k+1} = F(x_k, u_k),  u_min <= u_k <= u_max,
                   u_k = u_{Nc-1} for k >= Nc,
                   rate["min"] <= u_k - u_{k-1} <= rate["max"] for k < Nc, with rate["on"] only,
                   arm["min"] <= theta_k <= arm["max"],  pendulum["min"] <= alpha_k <= pendulum["max"] for k >= 1,
    and applies u_0 until its next sample. A limit of None is none; the angles count their turns from the start. These
    output limits can leave a problem without a solution. With soft["on"] each may be passed by a slack e_k >= 0, one
    per limited output and k, at the cost period sum_{k=1}^{N} (soft["linear"] e_k + soft["quadratic"] e_k^2) [25, sec.
    1.2]: a linear weight above the hard limits' largest Lagrange multiplier per period gives the hard limits' solution
    wherever there is one [15, Theorem 17.3]. terminal["weight"] > 0 adds that many times V_f(x_N, u_{N-1}) to the cost,
    V_f the LQR's cost to go at the upright; terminal["constraint"] asks for V_f(x_N, u_{N-1}) <= c (_terminal). The
    constraint too can leave a problem without a solution. N = horizon / period; Nc = control_horizon / period, or N
    where control_horizon is None. The limits must hold 0 between them: repeating u_prev then meets both, so they never
    leave a problem without a solution. F is `substeps` RK4 steps over one period with u held, of the model with the
    friction laws friction_arm and friction_pend. Near upright
    2 (1 + cos alpha) ~ (alpha - pi)^2 and 2 (1 - cos(theta - theta_ref)) ~ (theta - theta_ref)^2, so q_pendulum and
    q_arm [1/rad^2] weigh squared errors, while the terms stay periodic: a whole turn of either angle counts as none,
    and no wrap is needed. theta_ref,k is reference(t), the present one, all over the horizon, or with `preview`
    reference(t + k period). The weights on the rates are in s^2/rad^2, r and r_change in 1/(N m)^2; a weight of 0
    leaves its term out.

    With `length`, F also takes the pendulum's length factor s (model.dynamics), which the EKF learns and appends to x
    as its last state (estimator.ekf): each solve predicts with the latest s, held over the horizon. With `disturbance`,
    F also takes the torque on the pendulum's joint, whose estimate d the EKF appends to x as its fifth state: each solve
    predicts it to fade as the EKF does, d exp(-t / push_tau) at t s after the sample, held over each RK4 step at its
    value halfway through. Without it the prediction has no disturbance, estimated or not.

    Multiple shooting: the states x_1 .. x_N are unknowns too, tied by the continuity constraints. F is built once
    and mapped over the N intervals, so the problem's graph grows linearly with N. IPOPT solves it to convergence
    with the exact Hessian, its functions compiled to C (_compiled); with the `solver` "RTI" it does so for the first
    OCP only, and each later one gets a single SQP iteration (_one_iteration). The first solve (options `ipopt`) starts from
    the states on a straight line from x to the nearest upright at rest, the arm at its reference, both inside their
    limits where a turn more or less allows it, torque 0: it picks the swing direction, as at
    hanging rest the cost is flat by symmetry. Each later solve starts from the previous solution shifted by one
    sample, its multipliers included, and IPOPT warm-starts from them (options `ipopt` and `ipopt_warm`: a small
    initial barrier parameter, so it does not first move away from the previous solution). A solve that does not
    converge is recorded in controller.failures, with its time and IPOPT's status, and from then on the controller
    returns NaN: the run blows up there, and bench.py reports both and keeps the run up to that moment.
    controller.solves holds, for every solve, (time t [s], wall-clock time [s], IPOPT's iterations, optimal cost).
    """
    n, hold = round(horizon / period), round(period / dt)
    if not (np.isclose(n * period, horizon, rtol=1e-12, atol=0) and np.isclose(hold * dt, period, rtol=1e-12, atol=0)):
        raise ValueError(f"NMPC: horizon = {horizon} s must be a multiple of period = {period} s, and period a "
                         f"multiple of dt = {dt} s")
    free = n if control_horizon is None else round(control_horizon / period)        # Nc, the torques it chooses
    if control_horizon is not None and not (1 <= free <= n and np.isclose(free * period, control_horizon, rtol=1e-12,
                                                                          atol=0)):
        raise ValueError(f"NMPC: control_horizon = {control_horizon} s must be a multiple of period = {period} s, from "
                         f"one period to horizon = {horizon} s")
    if not -c.MAX_TORQUE <= u_min <= 0 <= u_max <= c.MAX_TORQUE:
        raise ValueError(f"NMPC: u_min = {u_min} N m and u_max = {u_max} N m must hold 0 between them, inside "
                         f"+-{c.MAX_TORQUE} N m, the cap of every controller")
    if rate["on"] and not rate["min"] <= 0 <= rate["max"]:
        raise ValueError(f"NMPC: the rate limits {rate['min']} and {rate['max']} N m must hold 0 between them")
    F_one = _over_a_period(period, substeps, friction_arm, friction_pend, length, disturbance)
    F = F_one.map(n)

    # Unknowns: the states x_0 .. x_N, the free torques and any slacks; parameters: x, u_prev, theta_ref,0 ..
    # theta_ref,N, with `length` s, with a terminal cost or constraint its weight and P, with `disturbance` its value
    # in each RK4 step, and the two weights of any slacks.
    bounds = np.array([[arm["min"], arm["max"]], [pendulum["min"], pendulum["max"]]], dtype=float)      # None: nan
    lowest, highest = np.where(np.isnan(bounds), [-np.inf, np.inf], bounds).T       # of theta and alpha
    if not np.all(lowest < highest):
        raise ValueError(f"NMPC: an output's lower limit must be below its upper one, not {bounds.tolist()} rad")
    if solver == "RTI" and (free < n or rate["on"] or np.isfinite(bounds).any() or terminal["constraint"] or length
                            or disturbance):
        raise ValueError("NMPC: the real-time iteration has no control horizon, no limits on the torque's change or on "
                         "the angles, no terminal constraint, and does not predict with the EKF's length factor or "
                         "disturbance yet; the solver IPOPT has them all")
    loose = [i for i in range(2) if soft["on"] and np.any(np.isfinite(bounds[i]))]  # the outputs with slacks
    price = [soft["linear"], soft["quadratic"]] if loose else []
    ending, level = [], np.inf
    if terminal["weight"] or terminal["constraint"]:
        P, level = _terminal(period, substeps, friction_arm, friction_pend, (q_arm, q_pendulum, q_arm_rate,
                             q_pendulum_rate), r, r_change, u_min, u_max, rate, terminal["constraint"])
        ending = [terminal["weight"], *P.ravel()]
    X, chosen = ca.MX.sym("X", 4, n + 1), ca.MX.sym("U", 1, free)
    pushed = substeps * n * disturbance
    p = ca.MX.sym("p", 5 + n + 1 + length + len(ending) + pushed + len(price))
    U = chosen if free == n else ca.horzcat(chosen, ca.repmat(chosen[:, -1], 1, n - free))      # u_0 .. u_{N-1}
    refs, s = p[5:n + 6].T, [ca.repmat(p[n + 6], 1, n)] if length else []
    before = n + 6 + length + len(ending)
    d = [ca.reshape(p[before:before + pushed], substeps, n)] if disturbance else []     # a column per interval
    du = U - ca.horzcat(p[4], U[:, :-1])
    cost = period * ca.sum2(q_pendulum * 2 * (1 + ca.cos(X[1, :-1])) + q_arm * 2 * (1 - ca.cos(X[0, :-1] - refs[:-1]))
                            + q_pendulum_rate * X[3, :-1]**2 + q_arm_rate * X[2, :-1]**2 + r * U**2 + r_change * du**2)
    limited = [ca.vec(du[:, :free])] if rate["on"] else []
    slack = ca.MX.sym("e", len(loose), n)                                           # e_1 .. e_N of each
    if loose:
        cost += period * ca.sum1(ca.sum2(p[-2] * slack + p[-1] * slack**2))
        limited.append(ca.vec(ca.vertcat(X[loose, 1:] + slack, X[loose, 1:] - slack)))
    if ending:
        beta, P = p[n + 6 + length], ca.reshape(p[n + 7 + length:n + 32 + length], 5, 5)
        V_f = _cost_to_go(P, X[:, -1], U[:, -1], refs[:, -1])
        cost += beta * V_f
        limited += [V_f] * terminal["constraint"]
    nlp = {"x": ca.vertcat(ca.vec(X), ca.vec(chosen), *([ca.vec(slack)] if loose else [])), "p": p, "f": cost,
           "g": ca.vertcat(X[:, 0] - p[:4], ca.vec(X[:, 1:] - F(X[:, :-1], U, *d, *s)), *limited)}
    ipopt_nlp = ca.nlpsol("nlp", "ipopt", nlp)
    library = _compiled([ipopt_nlp.oracle(),            # the problem itself, (x, p) -> (f, g), looked up by its name
                         *(ipopt_nlp.get_function(name) for name in ipopt_nlp.get_function())])
    cold = ca.nlpsol("cold", "ipopt", library, {"print_time": False, "ipopt": ipopt})
    warm = ca.nlpsol("warm", "ipopt", library, {"print_time": False, "ipopt": ipopt | ipopt_warm})
    if solver == "RTI":
        iterate = _one_iteration(F_one, n, period, (q_arm, q_pendulum, q_arm_rate, q_pendulum_rate), r, r_change, u_min,
                                 u_max, bool(ending))
        objective = ca.external("nlp", library)
    m = 4 * (n + 1)                     # state unknowns, and as many equalities; the torques and their rates follow
    low, high = np.full((n + 1, 4), -np.inf), np.full((n + 1, 4), np.inf)
    if not loose:                       # hard limits bound the states themselves; x_0 is given, so it has none
        low[1:, :2], high[1:, :2] = lowest, highest
    slacks, rates = len(loose) * n, free if rate["on"] else 0
    lbx = np.r_[low.ravel(), np.full(free, u_min), np.zeros(slacks)]
    ubx = np.r_[high.ravel(), np.full(free, u_max), np.full(slacks, np.inf)]
    none = np.full(len(loose), np.inf)
    ends = int(terminal["constraint"])
    lbg = np.r_[np.zeros(m), np.full(rates, rate["min"]), np.tile(np.r_[lowest[loose], -none], n),
                np.full(ends, -np.inf)]
    ubg = np.r_[np.zeros(m), np.full(rates, rate["max"]), np.tile(np.r_[none, highest[loose]], n),
                np.full(ends, level)]

    if disturbance:                     # what is left of it halfway through each RK4 step
        fading = np.exp(-(np.arange(pushed) + 0.5) * period / substeps / push_tau)

    start = None                        # what the next solve starts from: unknowns and multipliers
    u_last = 0.0                        # the torque applied the sample before; the motor is off before the start
    calls = 0                           # loop samples so far
    failures = []                       # messages of solves that did not converge
    solves = []                         # (t, wall-clock time, iterations, cost) of every solve

    def controller(t, x):
        nonlocal start, u_last, calls
        calls += 1
        if (calls - 1) % hold or failures:  # between the NMPC's samples, or after a failed solve: hold
            return u_last
        refs = [reference(t + k * period * preview) for k in range(n + 1)]
        p = np.r_[x[:4], u_last, refs, x[-1:] if length else [], ending, x[4] * fading if disturbance else [], price]
        x = x[:4]
        if start is None:
            aims = [_aim(*of) for of in zip(x[:2], (refs[-1], np.pi), lowest, highest, strict=True)]
            line = np.linspace(x, [*aims, 0.0, 0.0], n + 1)
            passed = np.maximum(0, np.maximum(lowest - line[1:, :2], line[1:, :2] - highest))[:, loose]
            optimizer, guess = cold, dict(x0=np.r_[line.ravel(), np.zeros(free), passed.ravel()])
        else:
            optimizer, guess = warm, start
        began = time.perf_counter()
        if solver == "RTI" and start is not None:
            w, stats = iterate(start["x0"], p)
            took, name = time.perf_counter() - began, "HPIPM"
            solves.append((t, took, 1, float(objective(w, p)[0])))
        else:
            solution = optimizer(**guess, p=p, lbx=lbx, ubx=ubx, lbg=lbg, ubg=ubg)
            took, stats, name = time.perf_counter() - began, optimizer.stats(), "IPOPT"
            solves.append((t, took, stats["iter_count"], float(solution["f"])))
        if not stats["success"]:
            failures.append(f"the NMPC's solve at t = {t:.3f} s did not converge ({name}: "
                            f"{stats['return_status']}); the controller gives NaN from there")
            u_last = np.nan
            return u_last
        if name == "HPIPM":             # the next iteration starts from the plan alone, without multipliers
            start, u_last = dict(x0=_shifted(w, (4, m), (1, free))), float(w[m])
            return u_last
        w, lam_g, lam_x = (np.asarray(solution[key]).ravel() for key in ("x", "lam_g", "lam_x"))
        start = dict(x0=_shifted(w, (4, m), (1, free), (len(loose), slacks)),      # the new x_0 is the old x_1
                     lam_g0=_shifted(lam_g, (4, m), (1, rates), (2 * len(loose), 2 * slacks), (1, ends)),
                     lam_x0=_shifted(lam_x, (4, m), (1, free), (len(loose), slacks)))
        u_last = float(w[m])
        return u_last

    controller.failures, controller.solves = failures, solves
    return controller


def _one_iteration(F, n, period, weights, r, r_change, u_min, u_max, terminal):
    """The real-time iteration [36]: iterate(w, p) -> (w after one full SQP step on nmpc's OCP, HPIPM's statistics), for
    w = (x_0 .. x_N, u_0 .. u_{N-1}) and nmpc's parameters p; `terminal` says whether p holds the terminal cost.

    The step dz solves the QP of the OCP at w: the dynamics linearized, and the Gauss-Newton Hessian [36, section 2.2], as
    the cost is a sum of squares, half of y' W y per stage: 2 (1 - cos a) = sin(a)^2 + (1 - cos a)^2, and V_f
    (_cost_to_go) is one already. Its stages are z_k = (x_k, u_{k-1}, u_k): with the torque before as a fifth state the
    cost couples no two stages, which is the form HPIPM [37] solves in a time that grows linearly with N.
    """
    z, ref = ca.SX.sym("z", 6), ca.SX.sym("theta_ref")
    y = ca.vertcat(ca.sin(z[0] - ref), 1 - ca.cos(z[0] - ref), ca.sin(z[1]), 1 + ca.cos(z[1]), z[2], z[3], z[5], z[5] - z[4])
    W = 2 * period * np.diag([weights[0], weights[0], weights[1], weights[1], *weights[2:], r, r_change])
    J = ca.jacobian(y, z)
    stage = ca.Function("stage", [z, ref], [ca.densify(J.T @ W @ J), J.T @ W @ y])
    beta, P = ca.SX.sym("beta"), ca.SX.sym("P", 5, 5)
    y = ca.vertcat(ca.sin(z[0] - ref), -ca.sin(z[1]), z[2:5], 1 - ca.cos(z[0] - ref), 1 + ca.cos(z[1]))
    W, J = 2 * beta * ca.diagcat(P, P[0, 0], P[1, 1]), ca.jacobian(y, z[:5])
    last = ca.Function("last", [z[:5], ref, beta, P], [ca.densify(J.T @ W @ J), J.T @ W @ y])
    v = ca.MX.sym("z", 6)
    after = ca.vertcat(F(v[:4], v[5]), v[5])
    model = ca.Function("model", [v], [after, ca.densify(ca.jacobian(after, v))])

    m = 4 * (n + 1)
    w, p = ca.MX.sym("w", m + n), ca.MX.sym("p", n + 6 + 26 * terminal)
    U, refs = w[m:].T, p[5:n + 6].T
    states = ca.vertcat(ca.reshape(w[:m], 4, n + 1), ca.horzcat(p[4], U))
    Z = ca.vertcat(states[:, :-1], U)
    H, g = stage.map(n)(Z, refs[:-1])
    H_N, g_N = (last(states[:, -1], refs[-1], p[n + 6], ca.reshape(p[n + 7:], 5, 5)) if terminal else
                (ca.MX(ca.DM.zeros(5, 5)), ca.MX(ca.DM.zeros(5))))
    reached, slopes = model.map(n)(Z)
    following = ca.diagcat(*[ca.horzcat(ca.DM(5, 1), ca.DM.eye(5))] * n)            # picks dx_{k+1}, u_k from dz
    A = (ca.horzcat(ca.diagcat(*ca.horzsplit(slopes, 6)), ca.MX(5 * n, 5))
         - ca.horzcat(ca.DM(5 * n, 5), following))
    qp = ca.Function("qp", [w, p], [ca.diagcat(*ca.horzsplit(H, 6), H_N), ca.vertcat(ca.vec(g), g_N), A,
                                    ca.vec(states[:, 1:] - reached)])
    linearized = ca.external("qp", _compiled([qp]))
    # inf: what stands for "no limit". At CasADi's 1e8, times the smallest multiplier HPIPM keeps, 1e-16, the
    # complementarity cannot fall below its tolerance 1e-8: 6 of 599 QPs of a swing-up then ran to the iteration limit at
    # the right answer, and none with 1e6, while no state moved by more than 3 in a step (2026-12-26, FINDINGS.md).
    hpipm = ca.conic("rti", "hpipm", {"h": qp.sparsity_out(0), "a": qp.sparsity_out(2)},
                     dict(N=n, nx=[5] * (n + 1), nu=[1] * n + [0], ng=[0] * (n + 1), inf=1e6, error_on_fail=False))
    low, high = np.full(6 * n + 5, -np.inf), np.full(6 * n + 5, np.inf)

    def iterate(w, p):
        h, g, a, b = linearized(w, p)
        if not np.isfinite(np.r_[p, np.asarray(b).ravel()]).all():      # the run or the plan has diverged: there is no QP
            return w, dict(success=False, return_status="the state or the prediction is not finite")
        low[:5] = high[:5] = np.r_[p[:4] - w[:4], 0.0]          # x_0 moves to the state seen; u_{-1} is given
        low[5::6], high[5::6] = u_min - w[m:], u_max - w[m:]
        dz = np.asarray(hpipm(h=h, g=g, a=a, lba=b, uba=b, lbx=low, ubx=high)["x"]).ravel()
        step = np.r_[dz, 0.0].reshape(n + 1, 6)
        stats = hpipm.stats()
        said = {0: "solved", 1: "iteration limit", 2: "its step became too small", 3: "NaN in the solution"}
        return (w + np.r_[step[:, :4].ravel(), step[:-1, 5]],
                dict(success=stats["success"], return_status=said.get(int(stats["return_status"]), "other")))

    return iterate


def _over_a_period(period, substeps, friction_arm, friction_pend, length=False, disturbance=False):
    """CasADi function F(x, u) -> x one period later, u held: `substeps` RK4 steps of the model with these friction
    laws. With `disturbance` it takes d too, the torque on the pendulum's joint in each of these steps; with `length`, s
    last.

    It calls one RK4 step `substeps` times rather than unrolling them into one expression: the same arithmetic, but
    the compiled derivatives stay small (unrolled, the exact Hessian's C code exhausted the compiler's memory).
    """
    f, P = model.dynamics(True, friction_arm, friction_pend, length)
    step = model.rk4_step(f, P, period / substeps, 1, length)
    xs, us, ss = ca.SX.sym("x", 4), ca.SX.sym("u"), [ca.SX.sym("s")] * length   # [] without `length`
    ds = [ca.SX.sym("d")] * disturbance                                         # [] without `disturbance`
    rk4 = ca.Function("rk4", [xs, us, *ds, *ss], [step(xs, us, *(ds or [0]), *ss)[0]])
    xm, um, sm = ca.MX.sym("x", 4), ca.MX.sym("u"), [ca.MX.sym("s")] * length
    dm = [ca.MX.sym("d", substeps)] * disturbance
    x_end = xm
    for j in range(substeps):
        x_end = rk4(x_end, um, *(d[j] for d in dm), *sm)
    return ca.Function("F", [xm, um, *dm, *sm], [x_end])


def _terminal(period, substeps, friction_arm, friction_pend, weights, r, r_change, u_min, u_max, rate, constraint):
    """P of the terminal cost and, with `constraint`, the level c of the terminal set {V_f <= c} [25, sec. 2.5.5].

    The LQR at the upright, on z = (theta - theta_ref, alpha - pi, theta_dot, alpha_dot, u_prev), as the NMPC's cost
    weighs the torque's change:
        z+ = A z + B u,  cost sum_k (z' Q z + 2 z' S u + R u^2), the NMPC's stage cost to second order,
    A and B the derivatives of F, with the friction laws' viscous parts only: the smoothed Coulomb torque has its steep
    slope only within about 0.01 rad/s. z' P z is its cost to go and u = -K z its law. theta - theta_ref or u_prev with
    a weight of 0 enters neither the model nor the cost: it is left out of z, and P is 0 there. c is the largest level
    on which that law meets the torque's limits, and with rate["on"] its change's: |a z| <= b on {z' P z <= c} if and
    only if c <= b^2 / (a P^-1 a').
    """
    viscous = [law | dict(coulomb=0.0, breakaway=0.0) for law in (friction_arm, friction_pend)]
    F = _over_a_period(period, substeps, *viscous)
    x, u = ca.MX.sym("x", 4), ca.MX.sym("u")
    slopes = ca.Function("slopes", [x, u], [ca.jacobian(F(x, u), x), ca.jacobian(F(x, u), u)])
    A, B = (np.asarray(slope) for slope in slopes([0.0, np.pi, 0.0, 0.0], 0.0))
    A, B = np.block([[A, np.zeros((4, 1))], [np.zeros((1, 5))]]), np.vstack([B, 1.0])
    last = np.eye(5)[4:]                                        # picks u_prev
    Q, S, R = period * np.diag([*weights, r_change]), -period * r_change * last.T, period * np.array([[r + r_change]])
    seen = [i for i, weight in enumerate((weights[0], 1, 1, 1, r_change)) if weight]
    P, part = np.zeros((5, 5)), np.ix_(seen, seen)
    P[part] = solve_discrete_are(A[part], B[seen], Q[part], R, s=S[seen])
    if not constraint:
        return P, np.inf
    K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A + S.T)
    limits = [(K, min(-u_min, u_max))] + [(K + last, min(-rate["min"], rate["max"]))] * rate["on"]
    if not all(b > 0 for _, b in limits):
        raise ValueError("NMPC: the terminal constraint needs limits of the torque, and of its rate where they are on, "
                         f"on both sides of 0, not u_min = {u_min}, u_max = {u_max} N m, rate = {rate}")
    if rate["on"] and not r_change:
        raise ValueError("NMPC: the terminal constraint with rate limits needs r_change > 0: without it V_f does not "
                         "bound the torque applied before, so no level of it keeps the rate limits")
    root = np.linalg.cholesky(P[part])                          # a P^-1 a' = |root^-1 a'|^2
    return P, min((b / np.linalg.norm(np.linalg.solve(root, a[0, seen])))**2 for a, b in limits)


def _cost_to_go(P, x, u_prev, theta_ref):
    """V_f = s' P s + P_11 (1 - cos(theta - theta_ref))^2 + P_22 (1 + cos(alpha))^2, with s = (sin(theta - theta_ref),
    -sin(alpha), theta_dot, alpha_dot, u_prev): z' P z (_terminal) to second order, periodic in both angles, and
    without the sines' second zero half a turn away (docs/math.md, section 10)."""
    off = x[0] - theta_ref
    s = ca.vertcat(ca.sin(off), -ca.sin(x[1]), x[2], x[3], u_prev)
    return ca.bilin(P, s, s) + P[0, 0] * (1 - ca.cos(off))**2 + P[1, 1] * (1 + ca.cos(x[1]))**2


def _aim(angle, target, lowest, highest):
    """`target`, give or take whole turns: the one nearest to `angle` inside the limits, or the nearest if none is."""
    nearest = angle + ((target - angle + np.pi) % (2 * np.pi) - np.pi)
    turns = sorted((nearest + 2 * np.pi * k for k in (0, -1, 1, -2, 2)), key=lambda a: abs(a - angle))
    return next((a for a in turns if lowest <= a <= highest), nearest)


def _shifted(values, *blocks):
    """`values` moved on by one sample: each block (values per sample, size) in turn, its last sample repeated."""
    moved, begin = [], 0
    for width, size in blocks:
        if size:
            rows = values[begin:begin + size].reshape(-1, width)
            moved += [rows[1:].ravel(), rows[-1]]
        begin += size
    return np.concatenate(moved)


def _compiled(functions):
    """Path of a shared library with these CasADi `functions`, compiled by gcc -O2 (3 s for the
    NMPC with IPOPT). It is cached in the system's temporary folder under a hash of its C source, so a rerun with unchanged
    settings loads it instead of compiling again. Runs in parallel processes each generate their own source file,
    and compile one at a time under a lock (until 2026-12-26 one gcc took ~2 GB for the NMPC, and several at once
    once exhausted the machine's memory; now it takes less than 0.2 GB); a process that waited finds the library
    built and loads it."""
    folder = Path(tempfile.gettempdir()) / "furuta_nmpc"
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as own:
        generator = ca.CodeGenerator("nlp.c")
        for function in functions:
            generator.add(function)
        source = Path(generator.generate(own + "/"))
        library = folder / f"{hashlib.sha256(source.read_bytes()).hexdigest()[:16]}.so"
        with open(folder / "compile.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            if not library.exists():
                built = Path(own) / "nlp.so"
                subprocess.run(["gcc", "-O2", "-fPIC", "-shared", str(source), "-o", str(built)], check=True)
                built.replace(library)      # only a complete library gets the name
    return str(library)
