"""The nonlinear model predictive controller (NMPC): its optimal control problem (OCP), written once, and the controller
that solves it at each of its sampling instants (docs/math.md, section 10).

    settings --> problem --the OCP--> a solver of SOLVERS --solve(p)--> controller

`problem` knows no solver, and a solver knows the pendulum only through what `problem` returns. Sources [n] are the
References in docs/math.md.
"""
import fcntl
import hashlib
import subprocess
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

import casadi as ca
import numpy as np
from scipy.linalg import block_diag, solve_discrete_are

import config as c
import model


def limits(s):
    """The limits that the settings `s` put on the two angles [rad], (2, 2): a row for theta and one for alpha, each
    (min, max); NaN for none."""
    return np.array([[s.nmpc_theta_min, s.nmpc_theta_max], [s.nmpc_alpha_min, s.nmpc_alpha_max]], dtype=float)


def problem(s, *, friction_arm, friction_pend, length=False, push_tau=None):
    """The OCP that the NMPC solves at each of its sampling instants, from the state x it is given and the torque u_prev
    applied over the sampling time before. `s` holds the settings of the form's group "NMPC" (bench.settings), in SI
    units and radians; a name below that is not an argument is one of them, written without its `nmpc_`:

        minimize over u_0 .. u_{N-1}:   period sum_{k=0}^{N-1} l(x_k, u_k, u_k - u_{k-1}) + beta V_f(x_N, u_{N-1}),
        l = q_pendulum 2 (1 + cos alpha) + q_arm 2 (1 - cos(theta - theta_ref,k)) + q_pendulum_rate alpha_dot^2
            + q_arm_rate theta_dot^2 + r u^2 + r_change (u_k - u_{k-1})^2,
        subject to x_0 = x,  u_{-1} = u_prev,  x_{k+1} = F(x_k, u_k),  u_min <= u_k <= u_max,
                   u_k = u_{Nc-1} for k >= Nc,
                   rate_min <= u_k - u_{k-1} <= rate_max for k < Nc, with `rate` only,
                   theta_min <= theta_k <= theta_max,  alpha_min <= alpha_k <= alpha_max for k >= 1,
                   V_f(x_N, u_{N-1}) <= c, with `terminal_set` only.

    N = horizon / period; Nc = control_horizon / period, or N where control_horizon is None. F is `substeps` RK4 steps
    over one period with u held, of the model with the friction laws friction_arm and friction_pend. The weights on the
    angles are in 1/rad^2, on the rates in s^2/rad^2, r and r_change in 1/(N m)^2; a weight of 0 leaves its term out. Near
    upright 2 (1 + cos alpha) ~ (alpha - pi)^2 and 2 (1 - cos(theta - theta_ref)) ~ (theta - theta_ref)^2, while the
    terms stay periodic: a whole turn of either angle counts as none. A limit of None is none; the angles count their
    turns from the start. The limits of the torque and of its rate must hold 0 between them: repeating u_prev then meets
    both, so they never leave the OCP without a solution; the limits of the angles and the terminal constraint can.
    With `soft` each limited angle may pass its limits by a slack e_k >= 0, at the cost
    period sum_{k=1}^{N} (soft_linear e_k + soft_quadratic e_k^2) [25, sec. 1.2]. beta = terminal_weight; V_f is
    the LQR's cost to go at the upright and c the level on which its law meets the limits (_terminal).
    With `length`, F takes the pendulum's length factor (model.dynamics), a parameter held over the horizon. With
    `disturbance`, F takes a torque on the pendulum's joint that fades from the parameter d as the EKF expects it to
    (estimator.ekf), d exp(-t / push_tau) at t s after the sampling instant, held over each RK4 step at its value
    halfway through; push_tau [s] is the EKF's time constant, and `disturbance` without it is refused.

    Multiple shooting [24], written stage after stage: the state of stage k is (theta, alpha, theta_dot, alpha_dot,
    u_{k-1}), so that the torque's change stays inside one stage, the form a structured QP solver takes [37]. Returns
    the OCP, with nothing of a solver in it:
      w, p              the unknowns and the parameters (CasADi MX); w holds each stage's x_k, u_k (k < Nc), e_k (k >= 1);
      at, rows          where each kind of unknown, and of constraint, sits: {kind: indices, a row per stage with it};
      parameters, pack  where each parameter sits in p, {name: slice}; pack(name=value, ...) -> p;
      y, W, q           the cost as a sum of squares, y' W y / 2 + q' w [36, sec. 2.2]; value(w, p) -> the cost;
      g, g_low, g_high  the constraints g_low <= g(w, p) <= g_high, each stage's dynamics, then its limits;
      bounds(p)         -> (low, high), the limits low <= w <= high, x_0 and u_{-1} given by p;
      guess(p)          -> the first initial guess of w; shifted(v, places) -> v one sampling time on;
      stages            the sizes of every stage, for a solver that uses them: N, nx, nu, ng;
      period, n         the sampling time [s] and N; P, the matrix of V_f (5, 5), or None without one.
    """
    period, substeps, horizon, control_horizon = s.nmpc_period, s.nmpc_substeps, s.nmpc_horizon, s.nmpc_control_horizon
    u_min, u_max, disturbance = s.nmpc_u_min, s.nmpc_u_max, s.nmpc_disturbance
    n = round(horizon / period)
    if not np.isclose(n * period, horizon, rtol=1e-12, atol=0):
        raise ValueError(f"NMPC: horizon = {horizon} s must be a multiple of period = {period} s")
    free = n if control_horizon is None else round(control_horizon / period)        # Nc, the torques it chooses
    if control_horizon is not None and not (1 <= free <= n and np.isclose(free * period, control_horizon, rtol=1e-12,
                                                                          atol=0)):
        raise ValueError(f"NMPC: control_horizon = {control_horizon} s must be a multiple of period = {period} s, from "
                         f"one period to horizon = {horizon} s")
    if not -c.MAX_TORQUE <= u_min <= 0 <= u_max <= c.MAX_TORQUE:
        raise ValueError(f"NMPC: u_min = {u_min} N m and u_max = {u_max} N m must hold 0 between them, inside "
                         f"+-{c.MAX_TORQUE} N m, the cap of every controller")
    if s.nmpc_rate and not s.nmpc_rate_min <= 0 <= s.nmpc_rate_max:
        raise ValueError(f"NMPC: the rate limits {s.nmpc_rate_min} and {s.nmpc_rate_max} N m must hold 0 between them")
    if disturbance and push_tau is None:
        raise ValueError("NMPC: nmpc_disturbance is on, and no disturbance is estimated: push_tau, the time constant "
                         "of the EKF's, was not given")
    held = limits(s)
    lowest, highest = np.where(np.isnan(held), [-np.inf, np.inf], held).T           # of theta and alpha
    if not np.all(lowest < highest):
        raise ValueError(f"NMPC: an output's lower limit must be below its upper one, not {held.tolist()} rad")
    loose = [i for i in range(2) if s.nmpc_soft and np.any(np.isfinite(held[i]))]   # the outputs with slacks

    stage = np.arange(n + 1)
    unknowns = dict(x=np.full(n + 1, 5), u=1 * (stage < free), e=len(loose) * (stage > 0))
    at, size = _places(unknowns)
    names = dict(state=4, previous_input=1, references=n + 1) | {
        name: 1 for name, there in (("length", length), ("disturbance", disturbance)) if there}
    ends = np.cumsum(list(names.values()))
    parameters = {name: slice(int(end) - count, int(end)) for (name, count), end in zip(names.items(), ends)}
    w, p = ca.MX.sym("w", size), ca.MX.sym("p", int(ends[-1]))
    given = {name: p[where] for name, where in parameters.items()}
    X, chosen, slack = (_picked(w, at[kind]) for kind in unknowns)                   # a column per stage
    U = ca.horzcat(chosen, X[4, free:n])                                            # u_0 .. u_{N-1}, held from Nc on
    refs = given["references"].T

    F, more = _over_a_period(period, substeps, friction_arm, friction_pend, length, disturbance), []
    if disturbance:                 # what is left of it halfway through each RK4 step, a column per stage
        fading = np.exp(-(np.arange(substeps * n) + 0.5) * period / substeps / push_tau)
        more.append(given["disturbance"] * ca.DM(fading.reshape(n, substeps).T))
    if length:
        more.append(ca.repmat(given["length"], 1, n))
    reached = ca.vertcat(F.map(n)(X[:4, :n], U, *more), U)                           # x_1 .. x_N as the model gives them

    # The cost, once: every solver and the LQR behind V_f take it from here.
    y_stage, W_stage = _stage_cost(s)
    y, W, q = [ca.vec(y_stage.map(n)(X[:, :n], U, refs[:n]))], [ca.diag(ca.DM(np.tile(W_stage, n)))], np.zeros(size)
    P, level = None, np.inf
    if s.nmpc_terminal_weight or s.nmpc_terminal_set:
        P, level = _terminal(s, friction_arm, friction_pend, y_stage, W_stage)
        s_end, V = _cost_to_go(P)
        ending = s_end(X[:, n], refs[n])                                            # V_f = ending' V ending
        if s.nmpc_terminal_weight:
            y.append(ending)
            W.append(ca.DM(2 * s.nmpc_terminal_weight * V))
    if loose:
        y.append(ca.vec(slack))
        W.append(ca.diag(ca.DM(np.full(slack.numel(), 2 * period * s.nmpc_soft_quadratic))))
        q[at["e"]] = period * s.nmpc_soft_linear
    y, W = ca.vertcat(*y), ca.diagcat(*W)
    cost = ca.bilin(W, y, y) / 2 + ca.dot(ca.sparsify(ca.DM(q)), w)

    # The constraints, each once with its limits: kind: (the stages with it, a column for each of them, low, high).
    constraints = dict(dynamics=(stage < n, X[:, 1:] - reached, 0.0, 0.0))
    if s.nmpc_rate:
        constraints["rate"] = (stage < free, chosen - X[4, :free], s.nmpc_rate_min, s.nmpc_rate_max)
    if loose:
        none = np.full(len(loose), np.inf)
        constraints["soft"] = (stage > 0, ca.vertcat(X[loose, 1:] + slack, X[loose, 1:] - slack),
                               np.r_[lowest[loose], -none], np.r_[none, highest[loose]])
    if s.nmpc_terminal_set:
        constraints["terminal"] = (stage == n, ca.bilin(ca.DM(V), ending, ending), -np.inf, level)
    counts = {kind: there * expression.shape[0] for kind, (there, expression, _, _) in constraints.items()}
    rows, m = _places(counts)
    written = np.concatenate([rows[kind].ravel() for kind in constraints])          # where each row written here goes
    g = ca.vertcat(*(ca.vec(expression) for _, expression, _, _ in constraints.values()))[np.argsort(written).tolist()]
    g_low, g_high = np.empty(m), np.empty(m)
    for kind, (_, _, low, high) in constraints.items():
        g_low[rows[kind]], g_high[rows[kind]] = low, high

    low, high = np.full(size, -np.inf), np.full(size, np.inf)
    low[at["u"]], high[at["u"]] = u_min, u_max
    low[at["e"]] = 0.0
    if not loose:                       # hard limits bound the states themselves; x_0 is given, so it has none
        low[at["x"][1:, :2]], high[at["x"][1:, :2]] = lowest, highest

    def pack(**values):
        if set(values) != set(parameters):
            raise ValueError(f"NMPC: the OCP's parameters are {sorted(parameters)}, not {sorted(values)}")
        packed = np.empty(p.numel())
        for name, where in parameters.items():
            packed[where] = np.reshape(values[name], where.stop - where.start)
        return packed

    def bounds(p):
        lower, upper = low.copy(), high.copy()
        lower[at["x"][0]] = upper[at["x"][0]] = np.r_[p[parameters["state"]], p[parameters["previous_input"]]]
        return lower, upper

    def guess(p):
        """The states on a straight line from x to the nearest upright at rest, the arm at its last reference, both
        inside their limits where a turn more or less allows it; the torques 0 [30]. It picks the swing's direction: at
        the stable equilibrium the cost is flat by symmetry."""
        x, last = p[parameters["state"]], p[parameters["references"]][-1]
        aims = [_aim(*of) for of in zip(x[:2], (last, np.pi), lowest, highest, strict=True)]
        line, first = np.linspace(x, [*aims, 0.0, 0.0], n + 1), np.zeros(size)
        first[at["x"][:, :4]], first[at["x"][0, 4]] = line, p[parameters["previous_input"]][0]
        if loose:                           # the slacks: how far the line passes the limits
            first[at["e"]] = np.maximum(0, np.maximum(lowest - line[1:, :2], line[1:, :2] - highest))[:, loose]
        return first

    def shifted(v, places):
        moved = np.array(v, dtype=float)
        for where in places.values():       # each kind's entries take the next stage's; the last stage's stay
            moved[where[:-1]] = v[where[1:]]
        return moved

    value = ca.Function("value", [w, p], [cost])
    limited = sum(count for kind, count in counts.items() if kind != "dynamics")
    return SimpleNamespace(
        w=w, p=p, at=at, rows=rows, parameters=parameters, pack=pack, y=y, W=W, q=ca.DM(q), cost=cost,
        value=lambda w, p: float(value(w, p)), g=g, g_low=g_low, g_high=g_high, bounds=bounds, guess=guess,
        shifted=shifted, period=period, n=n, P=P,
        stages=dict(N=n, nx=unknowns["x"].tolist(), nu=(unknowns["u"] + unknowns["e"]).tolist(),
                    ng=np.broadcast_to(limited, n + 1).tolist()))


def _places(sizes):
    """Where each kind of entry sits in a vector written stage after stage, the kinds in this order within a stage:
    {kind: indices, a row per stage that has it} and the vector's length, from {kind: its size in each stage}. A kind
    has one size in every stage that has it."""
    table = np.array(list(sizes.values()))                                          # (kinds, stages)
    starts = (np.cumsum(table.T) - table.T.ravel()).reshape(table.T.shape).T
    return {kind: np.array([start + np.arange(count) for start, count in zip(starts[i], table[i]) if count],
                           dtype=int).reshape(np.count_nonzero(table[i]), table[i].max())
            for i, kind in enumerate(sizes)}, int(table.sum())


def _picked(w, where):
    """The entries of w at `where` (stages, size), a column per stage."""
    stages, count = where.shape
    return ca.reshape(w[where.ravel().tolist()], count, stages) if where.size else ca.MX(count, stages)


def _stage_cost(s):
    """The stage's cost period l as half a weighted sum of squares, y' diag(W) y / 2, from the settings `s`: the CasADi
    function y(x, u, theta_ref) of the stage's state x = (theta, alpha, theta_dot, alpha_dot, u_prev) and torque u, and
    W. 2 (1 - cos a) = sin(a)^2 + (1 - cos a)^2, so each periodic term is two squares. One line per term (weight,
    what is squared); a weight of 0 leaves its term out."""
    x, u, ref = ca.SX.sym("x", 5), ca.SX.sym("u"), ca.SX.sym("theta_ref")
    off = x[0] - ref
    terms = [(s.nmpc_q_arm, ca.sin(off)), (s.nmpc_q_arm, 1 - ca.cos(off)),
             (s.nmpc_q_pendulum, ca.sin(x[1])), (s.nmpc_q_pendulum, 1 + ca.cos(x[1])),
             (s.nmpc_q_arm_rate, x[2]),
             (s.nmpc_q_pendulum_rate, x[3]),
             (s.nmpc_r, u),
             (s.nmpc_r_change, u - x[4])]
    kept = [term for term in terms if term[0]]
    return (ca.Function("y", [x, u, ref], [ca.vertcat(*(squared for _, squared in kept))]),
            2 * s.nmpc_period * np.array([weight for weight, _ in kept]))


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


def _terminal(s, friction_arm, friction_pend, y, W):
    """P of the terminal cost and, with the setting terminal_set of `s`, the level c of the terminal set {V_f <= c}
    [25, sec. 2.5.5].

    The LQR at the upright, on z = (theta - theta_ref, alpha - pi, theta_dot, alpha_dot, u_prev), the stage's state:
        z+ = A z + B u,  cost sum_k (z' Q z + 2 z' S u + R u^2).
    A and B are the derivatives of the stage's model, with the friction laws' viscous parts only: the smoothed Coulomb
    torque has its steep slope only within about 0.01 rad/s. Q, S and R are half the second derivatives of the stage's
    cost (_stage_cost's y and W), so they follow it term by term. z' P z is the cost to go and u = -K z the law. An entry
    of z that the cost does not weigh and that moves no other entry is left out of z, and P is 0 there: theta -
    theta_ref without q_arm, u_prev without r_change. c is the largest level on which that law meets the torque's limits,
    and with the setting `rate` its change's: |a z| <= b on {z' P z <= c} if and only if c <= b^2 / (a P^-1 a').
    """
    viscous = [law | dict(coulomb=0.0, breakaway=0.0) for law in (friction_arm, friction_pend)]
    F = _over_a_period(s.nmpc_period, s.nmpc_substeps, *viscous)
    x, u = ca.MX.sym("x", 5), ca.MX.sym("u")
    both, squared = ca.vertcat(x, u), y(x, u, 0.0)
    at_upright = ca.Function("at_upright", [x, u], [ca.jacobian(ca.vertcat(F(x[:4], u), u), both),
                                                    ca.hessian(ca.dot(squared, ca.DM(W) * squared) / 2, both)[0]])
    slopes, curvature = (np.asarray(out) for out in at_upright([0.0, np.pi, 0.0, 0.0, 0.0], 0.0))
    A, B = slopes[:, :5], slopes[:, 5:]
    Q, S, R = curvature[:5, :5] / 2, curvature[:5, 5:] / 2, curvature[5:, 5:] / 2
    seen = [i for i in range(5) if Q[i].any() or S[i].any() or np.delete(A[:, i], i).any()]
    P, part = np.zeros((5, 5)), np.ix_(seen, seen)
    P[part] = solve_discrete_are(A[part], B[seen], Q[part], R, s=S[seen])
    if not s.nmpc_terminal_set:
        return P, np.inf
    last = np.eye(5)[4:]                                        # picks u_prev
    K = np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A + S.T)
    met = [(K, min(-s.nmpc_u_min, s.nmpc_u_max))] + [(K + last, min(-s.nmpc_rate_min, s.nmpc_rate_max))] * s.nmpc_rate
    if not all(b > 0 for _, b in met):
        raise ValueError("NMPC: the terminal constraint needs limits of the torque, and of its rate where they are on, "
                         f"on both sides of 0, not u_min = {s.nmpc_u_min}, u_max = {s.nmpc_u_max} N m, rate_min = "
                         f"{s.nmpc_rate_min}, rate_max = {s.nmpc_rate_max} N m per sample")
    if s.nmpc_rate and 4 not in seen:
        raise ValueError("NMPC: the terminal constraint with rate limits needs r_change > 0: without it V_f does not "
                         "bound the torque applied before, so no level of it keeps the rate limits")
    root = np.linalg.cholesky(P[part])                          # a P^-1 a' = |root^-1 a'|^2
    return P, min((b / np.linalg.norm(np.linalg.solve(root, a[0, seen])))**2 for a, b in met)


def _cost_to_go(P):
    """V_f = s' V s as a sum of squares: the CasADi function s(x, theta_ref) of the last stage's state x = (theta,
    alpha, theta_dot, alpha_dot, u_prev), and V (7, 7). s = (sin(theta - theta_ref), -sin(alpha), theta_dot, alpha_dot,
    u_prev, 1 - cos(theta - theta_ref), 1 + cos(alpha)) and V = diag(P, P_11, P_22): z' P z (_terminal) to second
    order, periodic in both angles, and without the sines' second zero half a turn away (docs/math.md, section 10)."""
    x, ref = ca.SX.sym("x", 5), ca.SX.sym("theta_ref")
    off = x[0] - ref
    s = ca.vertcat(ca.sin(off), -ca.sin(x[1]), x[2:], 1 - ca.cos(off), 1 + ca.cos(x[1]))
    return ca.Function("s", [x, ref], [s]), block_diag(P, P[0, 0], P[1, 1])


def _aim(angle, target, lowest, highest):
    """`target`, give or take whole turns: the one nearest to `angle` inside the limits, or the nearest if none is."""
    nearest = angle + ((target - angle + np.pi) % (2 * np.pi) - np.pi)
    turns = sorted((nearest + 2 * np.pi * k for k in (0, -1, 1, -2, 2)), key=lambda a: abs(a - angle))
    return next((a for a in turns if lowest <= a <= highest), nearest)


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


# ---- the solvers: each takes the OCP and the solvers' options (config.NMPC_OPTIONS) and gives solve(p) ->
# (w, statistics), statistics = dict(success, status, iterations, ...). It keeps what its next call starts from.

def ipopt(ocp, options):
    """IPOPT [14] solves every OCP to convergence, with the exact Hessian, its functions compiled to C (_compiled).

    The first one starts from ocp.guess (options["ipopt"]). Each later one starts from the solution before, shifted by
    one sampling time, its multipliers too, with options["ipopt_warm"] added: a small initial barrier parameter, so that
    IPOPT does not first move away from that solution."""
    nlp = ca.nlpsol("nlp", "ipopt", dict(x=ocp.w, p=ocp.p, f=ocp.cost, g=ocp.g))
    library = _compiled([nlp.oracle(),                  # the problem itself, (x, p) -> (f, g), looked up by its name
                         *(nlp.get_function(name) for name in nlp.get_function())])
    cold = ca.nlpsol("cold", "ipopt", library, {"print_time": False, "ipopt": options["ipopt"]})
    warm = ca.nlpsol("warm", "ipopt", library, {"print_time": False,
                                                "ipopt": options["ipopt"] | options["ipopt_warm"]})
    start = None

    def solve(p):
        nonlocal start
        solver, begin = (cold, dict(x0=ocp.guess(p))) if start is None else (warm, start)
        low, high = ocp.bounds(p)
        solution = solver(**begin, p=p, lbx=low, ubx=high, lbg=ocp.g_low, ubg=ocp.g_high)
        w, lam_g, lam_x = (np.asarray(solution[key]).ravel() for key in ("x", "lam_g", "lam_x"))
        start = dict(x0=ocp.shifted(w, ocp.at), lam_g0=ocp.shifted(lam_g, ocp.rows), lam_x0=ocp.shifted(lam_x, ocp.at))
        stats = solver.stats()
        return w, dict(success=stats["success"], status="IPOPT: " + stats["return_status"],
                       iterations=stats["iter_count"])

    return solve


def sqp_step(ocp, options):
    """step(w, p) -> (w after one full step of sequential quadratic programming on the OCP [36, sec. 3], statistics).

    The step dw solves the QP of the OCP at w: its constraints linearized, the cost's gradient exact, and for the
    Hessian the Gauss-Newton one, J' W J with J = dy/dw [36, sec. 2.2], which the cost allows as a sum of squares. CasADi
    derives all of it from the OCP. The QP's solver is the one of CasADi's that options["qp"] names, with the options
    under its name, if any; `qp_iterations` are its own. HPIPM [37] also takes the stages' sizes: it solves in a time
    that grows linearly with N.

    J' W J has none of a constraint's curvature. The terminal constraint, the one inequality that is nonlinear in w,
    is taken as any other all the same, with no rule of its own (the developer, 2026-12-26): where it was active, its
    multiplier 1.4 to 1.6 times the terminal weight, the step repeated on one OCP moved away from IPOPT's plan, at a
    contraction rate of 1.3 to 1.6, and of 0.4 to 0.7 with that curvature added (2026-12-26, FINDINGS.md)."""
    name, J = options["qp"], ca.jacobian(ocp.y, ocp.w)
    qp = ca.Function("qp", [ocp.w, ocp.p], [J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y + ocp.q, ca.jacobian(ocp.g, ocp.w),
                                             ocp.g])
    linearized = ca.external("qp", _compiled([qp]))
    more, said = {}, {}
    if name == "hpipm":
        more = ocp.stages
        if more["nu"][-1]:      # CasADi gives HPIPM no inputs in its last stage, where the last slacks are: an empty
            more = dict(N=more["N"] + 1, **{key: more[key] + [0] for key in ("nx", "nu", "ng")})    # stage follows it
        said = {0: "solved", 1: "iteration limit", 2: "its step became too small", 3: "NaN in the solution"}
    solver = ca.conic("step", name, dict(h=qp.sparsity_out(0), a=qp.sparsity_out(2)),
                      options.get(name, {}) | more | dict(error_on_fail=False))

    def step(w, p):
        h, gradient, a, g = linearized(w, p)
        g = np.asarray(g).ravel()
        if not np.isfinite(np.r_[p, g]).all():          # the simulation or the plan has diverged: there is no QP
            return w, dict(success=False, status="the state or the prediction is not finite", iterations=1,
                           qp_iterations=0)
        low, high = ocp.bounds(p)
        dw = solver(h=h, g=gradient, a=a, lba=ocp.g_low - g, uba=ocp.g_high - g, lbx=low - w, ubx=high - w)["x"]
        stats = solver.stats()
        status = stats["return_status"]
        return w + np.asarray(dw).ravel(), dict(
            success=stats["success"], iterations=1, qp_iterations=stats["iter_count"],
            status=f"{name.upper()}: {said.get(int(status), status) if said else status}")

    return step


def rti(ocp, options):
    """The real-time iteration [36]: IPOPT solves the first OCP only (ipopt). At each later sampling instant the plan
    takes one SQP step (sqp_step) from the plan before, shifted by one sampling time [38, Algorithm 3]. So it follows
    one local optimum: a single step does not leave a poor plan that the first OCP found."""
    step, first = sqp_step(ocp, options), ipopt(ocp, options)
    plan = None

    def solve(p):
        nonlocal plan
        w, statistics = first(p) if plan is None else step(plan, p)
        plan = ocp.shifted(w, ocp.at)
        return w, statistics

    return solve


# The solvers a run can choose: name -> (solver, what it does, in a line).
SOLVERS = {"IPOPT": (ipopt, "solves every OCP to convergence"),
           "RTI": (rti, "real-time iteration: after the first OCP, one iteration for each. Not with the terminal "
                        "constraint. It never leaves a poor first plan, such as the one from 90 deg with the terminal "
                        "cost on (issue #37)")}


def controller(s, *, dt, friction_arm, friction_pend, reference=lambda t: 0.0, options=c.NMPC_OPTIONS, length=False,
               push_tau=None):
    """Nonlinear model predictive control: one law swings the pendulum up and balances it, with no switching.

    `s` holds the settings of the form's group "NMPC" (bench.settings); a setting is named below without its `nmpc_`.
    Every `period` s, a multiple of the loop's sample period dt, it solves the OCP that `problem` writes from `s`, the
    friction laws of the model and what the EKF adds (`length`, `push_tau`), with the solver named `solver` (SOLVERS)
    and the solvers' `options`, applies the plan's first torque u_0 and holds it until its next sampling instant. The
    OCP's parameters are the state x it sees, the torque it applied before, and the arm's reference over the horizon:
    reference(t), the present one, all over it, or with `preview` reference(t + k period). Estimated by the EKF, x may
    be followed by the disturbance on the pendulum's joint, its fifth entry, and by the pendulum's length factor, its
    last (estimator.ekf); the OCP takes each where its settings ask for it.

    An OCP that is not solved is recorded in controller.failures, with its time and the solver's status, and from then
    on the controller returns NaN: the run blows up there, and bench.py reports both and keeps the run up to that
    moment. controller.solves holds, for every OCP, (time t [s], wall-clock time of the solver [s], the solver's
    iterations, the cost of the plan).
    """
    ocp = problem(s, friction_arm=friction_arm, friction_pend=friction_pend, length=length, push_tau=push_tau)
    solve = SOLVERS[s.nmpc_solver][0](ocp, options)
    period, n, preview = ocp.period, ocp.n, s.nmpc_preview
    hold = round(period / dt)
    if not np.isclose(hold * dt, period, rtol=1e-12, atol=0):
        raise ValueError(f"NMPC: period = {period} s must be a multiple of dt = {dt} s")

    u_last = 0.0                        # the torque applied the sample before; the motor is off before the start
    calls = 0                           # loop samples so far
    failures = []                       # messages of OCPs that were not solved
    solves = []                         # (t, wall-clock time, iterations, cost) of every OCP

    def law(t, x):
        nonlocal u_last, calls
        calls += 1
        if (calls - 1) % hold or failures:  # between the NMPC's samples, or after a failed solve: hold
            return u_last
        values = dict(state=x[:4], previous_input=u_last,
                      references=[reference(t + k * period * preview) for k in range(n + 1)])
        if "disturbance" in ocp.parameters:
            values["disturbance"] = x[4]
        if "length" in ocp.parameters:
            values["length"] = x[-1]
        p = ocp.pack(**values)
        began = time.perf_counter()
        w, statistics = solve(p)
        solves.append((t, time.perf_counter() - began, statistics["iterations"], ocp.value(w, p)))
        if not statistics["success"]:
            failures.append(f"the NMPC's solve at t = {t:.3f} s did not converge ({statistics['status']}); the "
                            "controller gives NaN from there")
            u_last = np.nan
            return u_last
        u_last = float(w[ocp.at["u"][0, 0]])
        return u_last

    law.failures, law.solves = failures, solves
    return law
