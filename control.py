"""Controllers, chosen per run (bench.py). Each returns controller(t, x) -> motor torque [N m],
called once per sample period. x holds the four states; estimated by the EKF, they are followed by its extra
states, if any (estimator.py), which only the NMPC reads. `reference(t)` is the arm angle to hold [rad]."""
import time

import casadi as ca
import numpy as np

import config as c
import model
import ocp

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


def nmpc(solver, options, preview, dt, reference=lambda t: 0.0, **settings):
    """Nonlinear model predictive control: one law swings the pendulum up and balances it, with no switching.

    Every `period` s, a multiple of the loop's sample period dt, it solves the OCP that ocp.problem writes from
    `settings` (config.NMPC's, and what the EKF adds), with the solver named `solver` (ocp.SOLVERS) and its `options`,
    applies the plan's first torque u_0 and holds it until its next sampling instant. The OCP's parameters are the state
    x it sees, the torque it applied before, and the arm's reference over the horizon: reference(t), the present one,
    all over it, or with `preview` reference(t + k period). Estimated by the EKF, x may be followed by the disturbance on
    the pendulum's joint, its fifth entry, and by the pendulum's length factor, its last (estimator.ekf); the OCP takes
    each where its settings ask for it.

    An OCP that is not solved is recorded in controller.failures, with its time and the solver's status, and from then
    on the controller returns NaN: the run blows up there, and bench.py reports both and keeps the run up to that
    moment. controller.solves holds, for every OCP, (time t [s], wall-clock time of the solver [s], the solver's
    iterations, the cost of the plan).
    """
    problem = ocp.problem(**settings)
    solve = ocp.SOLVERS[solver][0](problem, options)
    period, n = problem.period, problem.n
    hold = round(period / dt)
    if not np.isclose(hold * dt, period, rtol=1e-12, atol=0):
        raise ValueError(f"NMPC: period = {period} s must be a multiple of dt = {dt} s")

    u_last = 0.0                        # the torque applied the sample before; the motor is off before the start
    calls = 0                           # loop samples so far
    failures = []                       # messages of OCPs that were not solved
    solves = []                         # (t, wall-clock time, iterations, cost) of every OCP

    def controller(t, x):
        nonlocal u_last, calls
        calls += 1
        if (calls - 1) % hold or failures:  # between the NMPC's samples, or after a failed solve: hold
            return u_last
        values = dict(state=x[:4], previous_input=u_last,
                      references=[reference(t + k * period * preview) for k in range(n + 1)])
        if "disturbance" in problem.parameters:
            values["disturbance"] = x[4]
        if "length" in problem.parameters:
            values["length"] = x[-1]
        p = problem.pack(**values)
        began = time.perf_counter()
        w, statistics = solve(p)
        solves.append((t, time.perf_counter() - began, statistics["iterations"], problem.value(w, p)))
        if not statistics["success"]:
            failures.append(f"the NMPC's solve at t = {t:.3f} s did not converge ({statistics['status']}); the "
                            "controller gives NaN from there")
            u_last = np.nan
            return u_last
        u_last = float(w[problem.at["u"][0, 0]])
        return u_last

    controller.failures, controller.solves = failures, solves
    return controller
