"""The pendulum on RunLab: what `furuta run simulation` and the Lab (`uv run lab`) can set, run, keep and draw.

The module is both the project's declaration (NAMES to get_component) and its one piece, the simulation (Config, Record,
run). Every default comes from config.py. The page speaks degrees; the code, radians.
"""
import dataclasses
import sys
import time
from pathlib import Path

import numpy as np
import param
from runlab import TIME, Figure, Message, Number, Provenance, Quantity, Series, Settings, bound_refs, ci, stamp
from runlab import Record as _Record

import config as c
import control
import estimator
import run as loop
import viz

NAMES = ("simulation",)
COMMAND = "furuta"
TITLE = "Furuta Pendulum"
ROOT = Path(__file__).resolve().parent
LIBRARIES = ("casadi", "numpy", "scipy")


def get_component(name):
    return {"simulation": sys.modules[__name__]}[name]


# ---- the settings

def _deg(rad):
    """rad in degrees, rounded so that np.deg2rad gives back the very number config.py holds."""
    return float(np.round(np.rad2deg(rad), 9))


def _number(default, group, label, unit="", doc="", low=None, above=None, high=None, needs=None, folded=False,
            optional=False):
    """A number on the form: at least `low` or more than `above`, at most `high`; it applies while `needs` holds. An
    `optional` one may be left empty, None."""
    return param.Number(default, allow_None=optional, bounds=(above if low is None else low, high),
                        inclusive_bounds=(above is None, True), label=label, doc=doc, metadata=dict(group=group, unit=unit, needs=needs, folded=folded))


def _switch(default, group, label, doc="", needs=None, folded=False):
    return param.Boolean(default, label=label, doc=doc, metadata=dict(group=group, needs=needs, folded=folded))


def _choice(default, group, label, lines, needs=None):
    """A choice among the keys of `lines`, each with its line of description."""
    return param.Selector(default=default, objects=list(lines), label=label,
                          doc="; ".join(f"{name}: {line}" for name, line in lines.items()),
                          metadata=dict(group=group, lines=lines, needs=needs))


def _when(**held):
    return {name: {"in": list(values)} for name, values in held.items()}


_OPEN, _PULSE, _SINE = _when(controller=["open-loop"]), _when(torque_shape=["pulse"]), _when(torque_shape=["sine"])
_SHAPED = _when(torque_shape=["pulse", "sine"])
_PID, _SWING = _when(controller=["PID", "swing-up+PID"]), _when(controller=["swing-up+PID"])
_NMPC, _EKF = _when(controller=["NMPC"]), _when(sees=["EKF"])
_IPOPT = _NMPC | _when(nmpc_solver=["IPOPT"])             # what the real-time iteration does not have yet
_RUBS = _when(friction=[True])
_FEEDBACK = _when(controller=["PID", "swing-up+PID", "NMPC"])


def _angle_limit(joint, side, label):
    limit = c.NMPC[joint][side]
    return _number(None if limit is None else _deg(limit), "NMPC", label, "deg",
                   "Empty: no limit. Turns count: upright is 180, -180, 540 ..." if joint == "pendulum" else
                   "Empty: no limit. Turns count.", needs=_IPOPT, optional=True)


class Config(Settings):
    controller = _choice(c.RUN["controller"], "Run", "Controller", {
        "open-loop": "a prescribed torque", "PID": "two summed PIDs, pendulum and arm; it cannot swing up",
        "swing-up+PID": "energy swing-up, handing over to the PID near upright",
        "NMPC": "one law swings up and balances (its first run compiles the solver: a few seconds)"})
    sees = _choice(c.RUN["sees"], "Run", "Controller sees", {
        "truth": "the true state", "EKF": "the filter's estimate from the encoder angles"})
    duration = _number(c.RUN["t_end"], "Run", "Duration", "s", "A multiple of 1 ms.", above=0)

    theta0 = _number(_deg(c.RUN["x0"][0]), "Initial state", "Initial arm angle", "deg")
    alpha0 = _number(_deg(c.RUN["x0"][1]), "Initial state", "Initial pendulum angle", "deg",
                     "0 hanging down, 180 upright.")
    theta_rate0 = _number(_deg(c.RUN["x0"][2]), "Initial state", "Initial arm rate", "deg/s")
    alpha_rate0 = _number(_deg(c.RUN["x0"][3]), "Initial state", "Initial pendulum rate", "deg/s")

    theta_ref = _number(_deg(c.REFERENCE["theta"]), "Reference", "Arm reference", "deg",
                        "The arm angle to hold from the step time on; 0 before it. Half a turn is left out: both ways "
                        "round are then equally long, and the NMPC does not move.", low=-179, high=179, needs=_FEEDBACK)
    theta_ref_time = _number(c.REFERENCE["t"], "Reference", "Step time", "s", low=0, needs=_FEEDBACK)

    torque_shape = _choice(c.TORQUE["shape"], "Open-loop input", "Torque shape", {
        "none": "no torque: the motor spins freely", "pulse": "constant from its start, for its length",
        "sine": "all through the run"}, needs=_OPEN)
    torque_size = _number(c.TORQUE["size"], "Open-loop input", "Torque amplitude", "N m", "The pulse's: its height.",
                          low=-c.MAX_TORQUE, high=c.MAX_TORQUE, needs=_SHAPED)
    torque_start = _number(c.TORQUE["start"], "Open-loop input", "Pulse start", "s", low=0, needs=_PULSE)
    torque_length = _number(c.TORQUE["length"], "Open-loop input", "Pulse duration", "s", low=0, needs=_PULSE)
    torque_frequency = _number(c.TORQUE["frequency"], "Open-loop input", "Sine frequency", "Hz", low=0, needs=_SINE)

    tap_size = _number(c.TAP["size"], "Disturbance", "Tap torque", "N m", "0: no tap.")
    tap_time = _number(c.TAP["t"], "Disturbance", "Tap start", "s", low=0)
    tap_length = _number(c.TAP["duration"], "Disturbance", "Tap duration", "s", low=0)

    Kp_pendulum = _number(c.PID_GAINS["Kp_pendulum"], "PID", "Kp pendulum", "N m/rad", needs=_PID)
    Ki_pendulum = _number(c.PID_GAINS["Ki_pendulum"], "PID", "Ki pendulum", "N m/(rad s)", needs=_PID)
    Kd_pendulum = _number(c.PID_GAINS["Kd_pendulum"], "PID", "Kd pendulum", "N m s/rad", needs=_PID)
    Kp_arm = _number(c.PID_GAINS["Kp_arm"], "PID", "Kp arm", "N m/rad", needs=_PID)
    Ki_arm = _number(c.PID_GAINS["Ki_arm"], "PID", "Ki arm", "N m/(rad s)", needs=_PID)
    Kd_arm = _number(c.PID_GAINS["Kd_arm"], "PID", "Kd arm", "N m s/rad", needs=_PID)

    swing_k = _number(c.SWING_UP["k"], "Swing-up", "Swing-up gain", "N m/J",
                      "Torque per joule of missing pendulum energy.", low=0, needs=_SWING)
    swing_enter = _number(_deg(c.SWING_UP["enter"]), "Swing-up", "PID takes over within", "deg", "From upright.",
                          low=0, high=180, needs=_SWING)
    swing_leave = _number(_deg(c.SWING_UP["leave"]), "Swing-up", "PID hands back beyond", "deg", "From upright.",
                          low=0, high=180, needs=_SWING)

    nmpc_solver = _choice(c.NMPC["solver"], "NMPC", "Solver", {
        "IPOPT": "solves every OCP to convergence",
        "RTI": "real-time iteration: after the first OCP, one iteration for each. Without some of the settings below. It "
               "never leaves a poor first plan, such as the one from 90 deg with the terminal cost on (issue #37)"},
        needs=_NMPC)
    nmpc_period = _number(c.NMPC["period"], "NMPC", "Sample time", "s", "Between solves; a multiple of 1 ms.", above=0,
                          needs=_NMPC)
    nmpc_substeps = param.Integer(c.NMPC["substeps"], bounds=(1, None), label="Integration steps per sample",
                                  metadata=dict(group="NMPC", needs=_NMPC))
    nmpc_horizon = _number(c.NMPC["horizon"], "NMPC", "Prediction horizon", "s", "A multiple of the sample time.",
                           above=0, needs=_NMPC)
    nmpc_control_horizon = _number(c.NMPC["control_horizon"], "NMPC", "Control horizon", "s",
                                   "The torque is held after it; empty: the whole prediction horizon. A new one "
                                   "compiles the solver again.", above=0, needs=_IPOPT, optional=True)
    nmpc_q_pendulum = _number(c.NMPC["q_pendulum"], "NMPC", "Weight Q_α, pendulum angle", "1/rad²",
                              "Times 2(1 + cos α): near upright, the squared error. A new weight compiles the solver "
                              "again.", low=0, needs=_NMPC)
    nmpc_q_arm = _number(c.NMPC["q_arm"], "NMPC", "Weight Q_θ, arm angle", "1/rad²",
                         "Times 2(1 − cos θ): near 0, the squared angle.", low=0, needs=_NMPC)
    nmpc_q_pendulum_rate = _number(c.NMPC["q_pendulum_rate"], "NMPC", "Weight Q_α̇, pendulum rate", "s²/rad²", "Times α̇².",
                                   low=0, needs=_NMPC)
    nmpc_q_arm_rate = _number(c.NMPC["q_arm_rate"], "NMPC", "Weight Q_θ̇, arm rate", "s²/rad²", "Times θ̇².", low=0,
                              needs=_NMPC)
    nmpc_r = _number(c.NMPC["r"], "NMPC", "Weight R, torque", "1/(N m)²", "Times u².", low=0, needs=_NMPC)
    nmpc_r_change = _number(c.NMPC["r_change"], "NMPC", "Weight RΔ, torque change", "1/(N m)²",
                            "Times the squared change of u from the sample before.", low=0, needs=_NMPC)
    nmpc_preview = _switch(c.NMPC["preview"], "NMPC", "Preview the reference",
                           "Predict with its future values; off: with the present one.", needs=_NMPC)
    nmpc_u_min = _number(c.NMPC["u_min"], "NMPC", "Input min", "N m", low=-c.MAX_TORQUE, high=0, needs=_NMPC)
    nmpc_u_max = _number(c.NMPC["u_max"], "NMPC", "Input max", "N m", low=0, high=c.MAX_TORQUE, needs=_NMPC)
    nmpc_rate = _switch(c.NMPC["rate"]["on"], "NMPC", "Limit the input rate", "Switching it compiles the solver again.",
                        needs=_IPOPT)
    nmpc_rate_min = _number(c.NMPC["rate"]["min"], "NMPC", "Input rate min", "N m/sample", high=0,
                            needs=_when(nmpc_rate=[True]))
    nmpc_rate_max = _number(c.NMPC["rate"]["max"], "NMPC", "Input rate max", "N m/sample", low=0,
                            needs=_when(nmpc_rate=[True]))

    nmpc_theta_min = _angle_limit("arm", "min", "Arm angle min")
    nmpc_theta_max = _angle_limit("arm", "max", "Arm angle max")
    nmpc_alpha_min = _angle_limit("pendulum", "min", "Pendulum angle min")
    nmpc_alpha_max = _angle_limit("pendulum", "max", "Pendulum angle max")
    nmpc_soft = _switch(c.NMPC["soft"]["on"], "NMPC", "Soften the angle limits",
                        "They may be passed, at a price. Switching it compiles the solver again.", needs=_IPOPT)
    nmpc_soft_linear = _number(c.NMPC["soft"]["linear"], "NMPC", "Weight ρ1, limit passed", "1/rad",
                               "Times the angle past a limit.", low=0, needs=_when(nmpc_soft=[True]))
    nmpc_soft_quadratic = _number(c.NMPC["soft"]["quadratic"], "NMPC", "Weight ρ2, limit passed squared", "1/rad²",
                                  "Times its square.", low=0, needs=_when(nmpc_soft=[True]))

    nmpc_terminal_weight = _number(c.NMPC["terminal"]["weight"], "NMPC", "Weight β, terminal cost", "",
                                   "Times the LQR's cost to go from the last predicted state; 0: none. Switching "
                                   "it on or off compiles the solver again.", low=0, needs=_NMPC)
    nmpc_terminal_set = _switch(c.NMPC["terminal"]["constraint"], "NMPC", "Terminal constraint",
                                "The last predicted state must lie where the LQR law meets the torque's limits. "
                                "Switching it compiles the solver again.", needs=_IPOPT)
    nmpc_disturbance = _switch(c.NMPC["disturbance"], "NMPC", "Predict with the estimated disturbance",
                               "The EKF's, fading with its time constant. Switching it compiles the solver again.",
                               needs=_IPOPT | _when(ekf_push=[True]))

    ekf_q_arm = _number(c.EKF["Q_c"][0], "EKF", "Arm process noise Q", "(N m)² s", low=0, needs=_EKF)
    ekf_q_pendulum = _number(c.EKF["Q_c"][1], "EKF", "Pendulum process noise Q", "(N m)² s", low=0, needs=_EKF)
    ekf_r_arm = _number(c.EKF["R"][0], "EKF", "Arm measurement noise R", "rad²", above=0, needs=_EKF)
    ekf_r_pendulum = _number(c.EKF["R"][1], "EKF", "Pendulum measurement noise R", "rad²", above=0, needs=_EKF)
    ekf_std_angle = _number(c.EKF["P0_std"][0], "EKF", "Initial std, angles", "rad", above=0, needs=_EKF)
    ekf_std_rate = _number(c.EKF["P0_std"][2], "EKF", "Initial std, rates", "rad/s", above=0, needs=_EKF)
    ekf_push = _switch(c.EKF["disturbance"]["on"], "EKF", "Estimate disturbance", needs=_EKF)
    ekf_push_tau = _number(c.EKF["disturbance"]["tau"], "EKF", "Disturbance time constant", "s", above=0,
                           needs=_when(ekf_push=[True]))
    ekf_push_std = _number(c.EKF["disturbance"]["std"], "EKF", "Disturbance std", "N m", above=0,
                           needs=_when(ekf_push=[True]))
    ekf_length = _switch(c.EKF["length"]["on"], "EKF", "Estimate length factor",
                         "The NMPC then predicts with the learnt length; its solver RTI cannot yet.",
                         needs=_EKF | _when(nmpc_solver=["IPOPT"]))
    ekf_length_std = _number(c.EKF["length"]["std"], "EKF", "Initial std, length factor", "", above=0,
                             needs=_when(ekf_length=[True]))
    ekf_length_hold = _number(_deg(c.EKF["length"]["hold"]), "EKF", "Length factor held within", "deg", "Of upright.",
                              low=0, high=180, needs=_when(ekf_length=[True]))

    # Only the simulated pendulum: the controllers and the EKF keep config.py's values.
    motor = _number(c.PLANT["motor"], "Plant", "Motor strength", "", "Torque given over torque asked; the model has 1.",
                    low=0, folded=True)
    m_arm = _number(c.PLANT["m_arm"], "Plant", "Arm mass", "kg", above=0, folded=True)
    l_arm = _number(c.PLANT["l_arm"], "Plant", "Arm length", "m", above=0, folded=True)
    j_rotor = _number(c.PLANT["j_rotor"], "Plant", "Rotor inertia", "kg m²", low=0, folded=True)
    m_pend = _number(c.PLANT["m_pend"], "Plant", "Pendulum mass", "kg", above=0, folded=True)
    l_pend = _number(c.PLANT["l_pend"], "Plant", "Pendulum length", "m", above=0, folded=True)
    friction = _switch(True, "Plant", "Friction", folded=True)
    arm_viscous = _number(c.FRICTION_ARM["viscous"], "Plant", "Arm: viscous friction", "N m s/rad", low=0, needs=_RUBS,
                          folded=True)
    arm_coulomb = _number(c.FRICTION_ARM["coulomb"], "Plant", "Arm: Coulomb friction", "N m", low=0, needs=_RUBS,
                          folded=True)
    arm_breakaway = _number(c.FRICTION_ARM["breakaway"], "Plant", "Arm: breakaway friction", "N m", low=0, needs=_RUBS,
                            folded=True)
    arm_w_breakaway = _number(c.FRICTION_ARM["w_breakaway"], "Plant", "Arm: breakaway speed", "rad/s", above=0,
                              needs=_RUBS, folded=True)
    pend_viscous = _number(c.FRICTION_PEND["viscous"], "Plant", "Pendulum: viscous friction", "N m s/rad", low=0,
                           needs=_RUBS, folded=True)
    pend_coulomb = _number(c.FRICTION_PEND["coulomb"], "Plant", "Pendulum: Coulomb friction", "N m", low=0, needs=_RUBS,
                           folded=True)
    pend_breakaway = _number(c.FRICTION_PEND["breakaway"], "Plant", "Pendulum: breakaway friction", "N m", low=0,
                             needs=_RUBS, folded=True)
    pend_w_breakaway = _number(c.FRICTION_PEND["w_breakaway"], "Plant", "Pendulum: breakaway speed", "rad/s", above=0,
                               needs=_RUBS, folded=True)

    def plant(self):
        return {key: getattr(self, key) for key in c.PLANT}

    def friction_of(self, joint):
        """The friction law of the plant's `joint`, "arm" or "pend", as model.friction takes it."""
        return {key: getattr(self, f"{joint}_{key}") for key in c.FRICTION_ARM}


# ---- the run

def _samples(seconds):
    """A time as a count of samples; a torque is held over whole samples, so a time between two is refused."""
    n = round(seconds / c.DT)
    if not np.isclose(n * c.DT, seconds, rtol=1e-12, atol=0):
        raise ValueError(f"{seconds} s is not a multiple of the sample period, {c.DT} s")
    return n


def _pulse(size, start, length):
    """A torque [N m], as a function of time: `size` from `start`, for `length` [s]. Counted in samples: comparing times
    would add a sample wherever start + length rounds up."""
    first, count = _samples(start), _samples(length)
    return lambda t: size if first <= round(t / c.DT) < first + count else 0.0


def _reference(cfg):
    """The arm angle to hold [rad] as a function of time: a step from 0."""
    step, theta = _samples(cfg.theta_ref_time), np.deg2rad(cfg.theta_ref)
    return lambda t: theta if round(t / c.DT) >= step else 0.0


def _torque(cfg):
    """The open-loop torque [N m] as a function of time."""
    if cfg.torque_shape == "pulse":
        return _pulse(cfg.torque_size, cfg.torque_start, cfg.torque_length)
    if cfg.torque_shape == "sine":
        return lambda t: cfg.torque_size * np.sin(2 * np.pi * cfg.torque_frequency * t)
    return lambda t: 0.0


def _output_limits(cfg):
    """The NMPC's limits [rad] on the two angles, None for none."""
    rad = lambda limit: None if limit is None else np.deg2rad(limit)
    return dict(arm=dict(min=rad(cfg.nmpc_theta_min), max=rad(cfg.nmpc_theta_max)),
                pendulum=dict(min=rad(cfg.nmpc_alpha_min), max=rad(cfg.nmpc_alpha_max)))


def _controller(cfg):
    gains = {name: getattr(cfg, name) for name in control.GAINS}
    if cfg.controller == "open-loop":
        return control.open_loop(_torque(cfg))
    if cfg.controller == "PID":
        return control.pid(**gains, dt=c.DT, reference=_reference(cfg))
    if cfg.controller == "swing-up+PID":
        return control.swing_up(gains, cfg.swing_k, np.deg2rad(cfg.swing_enter), np.deg2rad(cfg.swing_leave), c.DT,
                                _reference(cfg))
    return control.nmpc(**c.NMPC | dict(
        solver=cfg.nmpc_solver, period=cfg.nmpc_period, substeps=cfg.nmpc_substeps, horizon=cfg.nmpc_horizon,
        control_horizon=cfg.nmpc_control_horizon, q_pendulum=cfg.nmpc_q_pendulum, q_arm=cfg.nmpc_q_arm,
        q_pendulum_rate=cfg.nmpc_q_pendulum_rate, q_arm_rate=cfg.nmpc_q_arm_rate, r=cfg.nmpc_r,
        r_change=cfg.nmpc_r_change, u_min=cfg.nmpc_u_min, u_max=cfg.nmpc_u_max,
        rate=dict(on=cfg.nmpc_rate, min=cfg.nmpc_rate_min, max=cfg.nmpc_rate_max), **_output_limits(cfg),
        soft=dict(on=cfg.nmpc_soft, linear=cfg.nmpc_soft_linear, quadratic=cfg.nmpc_soft_quadratic),
        terminal=dict(weight=cfg.nmpc_terminal_weight, constraint=cfg.nmpc_terminal_set),
        disturbance=cfg.nmpc_disturbance and cfg.sees == "EKF" and cfg.ekf_push,
        preview=cfg.nmpc_preview),
        dt=c.DT, length=cfg.sees == "EKF" and cfg.ekf_length, push_tau=cfg.ekf_push_tau,
        reference=_reference(cfg))


def _estimator(cfg):
    if cfg.sees == "truth":
        return None
    return estimator.ekf(
        c.EKF["friction_arm"], c.EKF["friction_pend"], [cfg.ekf_q_arm, cfg.ekf_q_pendulum],
        [cfg.ekf_r_arm, cfg.ekf_r_pendulum], [cfg.ekf_std_angle] * 2 + [cfg.ekf_std_rate] * 2, c.DT, c.RK4_SUBSTEPS,
        dict(tau=cfg.ekf_push_tau, std=cfg.ekf_push_std) if cfg.ekf_push else None,
        dict(std=cfg.ekf_length_std, hold=np.deg2rad(cfg.ekf_length_hold)) if cfg.ekf_length else None)


def run(cfg):
    """Simulates the run `cfg` describes, checks it and measures its key numbers. A failed check stops nothing: a run
    that went wrong can still be looked at, up to the moment its state blew up if it did."""
    started = time.perf_counter()
    controller = _controller(cfg)
    tap = _pulse(cfg.tap_size, cfg.tap_time, cfg.tap_length)
    t, x, u, motor_work, friction_loss, d, tap_work, estimates = loop.simulate(
        np.deg2rad([cfg.theta0, cfg.alpha0, cfg.theta_rate0, cfg.alpha_rate0]), cfg.duration, controller, cfg.friction,
        c.DT, c.RK4_SUBSTEPS, tap, _estimator(cfg), cfg.friction_of("arm"), cfg.friction_of("pend"), cfg.plant())
    failed_checks = list(getattr(controller, "failures", []))       # the NMPC's own: solves that did not converge
    finite = np.all(np.isfinite(x), axis=1)
    if not finite.all():                                            # keep what came before the blow-up
        k = np.argmin(finite)
        failed_checks.append(f"the state blew up at t = {t[k]:.3f} s; the results end there")
        t, x, u, motor_work, friction_loss = t[:k], x[:k], u[:k - 1], motor_work[:k], friction_loss[:k]
        d, tap_work = d[:k - 1], tap_work[:k]
        if estimates:
            estimates = {key: value[:k - 1] for key, value in estimates.items()}
    energy, residual, energy_failed = loop.energy_checks(x, motor_work, tap_work, friction_loss, cfg.plant())
    if finite.all():        # after a blow-up the last samples are too large for these checks to mean anything
        failed_checks += energy_failed

    kept = dict(t=t, x=x, u=u, d=d, energy=energy, motor_work=motor_work, tap_work=tap_work, friction_loss=friction_loss,
                failed_checks=failed_checks)
    numbers = dict(failed_checks=len(failed_checks), residual=residual, motor_work=motor_work[-1],
                   friction_loss=friction_loss[-1], **_balance_numbers(cfg, t, x, u, d, finite.all()))
    if cfg.controller == "NMPC":
        limits = np.array([list(joint.values()) for joint in _output_limits(cfg).values()], dtype=float)   # None: nan
        if np.isfinite(limits).any():
            passed = np.fmax(limits[:, 0] - x[:, :2], x[:, :2] - limits[:, 1])
            numbers |= dict(limit_passed=np.rad2deg(max(0, np.nanmax(passed))))
    if estimates:
        estimates = loop.consistency(x[:len(u)], estimates)
        kept |= dict(x_hat=estimates["x_hat"][:, :4], nees=estimates["nees"], nis=estimates["nis"],
                     nees_bounds=estimates["nees_bounds"], nis_bounds=estimates["nis_bounds"])
        rms = np.rad2deg(np.sqrt(np.mean(estimates["error"]**2, axis=0)))
        numbers |= dict(zip(("rms_theta", "rms_alpha", "rms_theta_rate", "rms_alpha_rate"), rms),
                        nees_inside=estimates["nees_inside"], nis_inside=estimates["nis_inside"])
        if cfg.ekf_push:
            kept |= dict(d_hat=estimates["x_hat"][:, 4])
        if cfg.ekf_length:
            kept |= dict(length=estimates["x_hat"][:, -1], length_std=np.sqrt(estimates["P"][:, -1, -1]))
            if len(u):                                              # a blow-up in the first sample leaves no estimate
                numbers |= dict(length=kept["length"][-1], length_std=kept["length_std"][-1])
    if solves := getattr(controller, "solves", None):
        at, took, iterations, cost = np.array(solves).T
        kept |= dict(solve_at=at, solve_time=took, solve_iterations=iterations, solve_cost=cost)
        numbers |= dict(solve_time_mean=1e3 * took.mean(), solve_time_max=1e3 * took.max())
    # RunLab refuses to save a number that is not finite: a run that went wrong keeps its series and lacks the number.
    numbers = {key: float(value) for key, value in numbers.items() if np.isfinite(value)}
    return Record(name="default", config=cfg, provenance=stamp(time.perf_counter() - started), numbers=numbers, **kept)


def _from_upright(alpha):
    """The pendulum's distance from upright [deg], 0 to 180, whichever way round."""
    return np.rad2deg(np.abs(alpha % (2 * np.pi) - np.pi))


def _balance_numbers(cfg, t, x, u, d, finished):
    """How the pendulum gets up and stays up, "upright" being within c.UPRIGHT:
    - first upright, and upright for good: from when it stays so to the end, or to the tap or the step of the arm's
      reference if there is one, whichever comes first;
    - the furthest the arm turns from its start;
    - balancing chatter, only without a tap or a step and once upright for good: the RMS motor torque from
      c.BALANCED_FROM on;
    - after a tap on the balanced pendulum: how far it swings out, the time from the start of the tap until it is upright
      for good (0 if it never leaves), and how far the arm swings from where it was; up to a step that follows the tap.
    A number that a run does not reach is left out. A run that blew up (not `finished`) has only the time it was first
    upright and the arm's furthest: it was upright for good at no time, wherever it ended."""
    away, arm, limit = _from_upright(x[:, 1]), np.rad2deg(x[:, 0]), _deg(c.UPRIGHT)
    numbers = dict(arm_swing=np.max(np.abs(arm - arm[0])))
    tapped = bool(np.any(d))
    k = np.flatnonzero(d)[0] if tapped else len(t)                  # the tap's first sample
    step = _samples(cfg.theta_ref_time) if cfg.theta_ref and cfg.controller != "open-loop" else 0
    step = min(step or len(t), len(t))                              # the step's; a reference from the start on is none
    first = min(k, step)

    def settled(part):
        """The first sample of `part` from which it stays upright, or None."""
        out = np.flatnonzero(part > limit)
        since = out[-1] + 1 if len(out) else 0
        return since if since < len(part) else None

    if np.any(away[:first] <= limit):
        numbers["first_upright"] = t[np.argmax(away[:first] <= limit)]
    up = settled(away[:first]) if finished else None
    if up is None:
        return numbers
    numbers["upright_for_good"] = t[up]
    if not tapped:
        if cfg.controller != "open-loop" and step == len(t) and t[up] <= c.BALANCED_FROM < t[-1]:
            numbers["chatter"] = np.sqrt(np.mean(u[t[:-1] >= c.BALANCED_FROM]**2))
        return numbers
    after = slice(k, step if step > k else len(t))
    numbers |= dict(tap_swing=np.max(away[after]), tap_arm_swing=np.max(np.abs(arm[after] - arm[k])))
    back = settled(away[after])
    if back is not None:
        numbers["tap_recovery"] = t[k + back] - t[k]
    return numbers


# ---- the record

THETA = Quantity("theta", "Arm angle", "θ", "deg")
ALPHA = Quantity("alpha", "Pendulum angle", "α", "deg")
THETA_RATE = Quantity("theta-rate", "Arm rate", "θ̇", "deg/s")
ALPHA_RATE = Quantity("alpha-rate", "Pendulum rate", "α̇", "deg/s")
TORQUE = Quantity("torque", "Motor torque", "u", "N m")
TAP = Quantity("tap", "Tap torque", "d", "N m")
LENGTH = Quantity("length", "Length factor")
# Charts and numbers are grouped by what the signal is to the control loop.
_CHECKS, _OUTPUTS, _STATES, _INPUTS = "Checks", "Outputs", "States", "Inputs"
_DISTURBANCE, _ENERGY, _ESTIMATION, _SOLVER = "Disturbance", "Energy", "Estimation", "Solver"


@dataclasses.dataclass(frozen=True)
class Record(_Record):
    """One run, in SI units and radians: n + 1 samples of the state, n of what is held between them."""
    name: str
    config: Config
    provenance: Provenance | None
    t: np.ndarray                               # (n+1,) s
    x: np.ndarray                               # (n+1, 4) the true states: theta, alpha and their rates
    u: np.ndarray                               # (n,) the torque asked of the motor
    d: np.ndarray                               # (n,) the tap's torque on the pendulum's joint
    energy: np.ndarray                          # (n+1,) E(t)
    motor_work: np.ndarray                      # (n+1,) each work since the start
    tap_work: np.ndarray
    friction_loss: np.ndarray
    failed_checks: list
    numbers: dict
    x_hat: np.ndarray | None = None             # (n, 4) with the EKF: its estimate of x, its NEES and NIS
    nees: np.ndarray | None = None
    nis: np.ndarray | None = None
    nees_bounds: np.ndarray | None = None       # (2,) the two-sided 95% bounds of each
    nis_bounds: np.ndarray | None = None
    d_hat: np.ndarray | None = None             # (n,) with the estimated disturbance: the EKF's estimate of d
    length: np.ndarray | None = None            # (n,) with the learnt length: the factor on it, and its std
    length_std: np.ndarray | None = None
    solve_at: np.ndarray | None = None          # (S,) with the NMPC, per solve: when, IPOPT's iterations, the cost
    solve_iterations: np.ndarray | None = None
    solve_cost: np.ndarray | None = None
    solve_time: np.ndarray | None = dataclasses.field(default=None, metadata={"clock": True})    # s, wall-clock

    component = "simulation"
    label = "Simulation"
    produced_by = "uv run furuta run simulation"

    def series(self):
        t, x, held = self.t, np.rad2deg(self.x), self.t[:-1]        # held: when each held value starts
        tapped = bool(np.any(self.d))
        upright = 180 + 360 * np.round((x[-1, 1] - 180) / 360)      # the upright nearest to where the run ends

        reference = []
        if self.config.theta_ref and self.config.controller != "open-loop":
            target = np.rad2deg([_reference(self.config)(s) for s in t])
            turns = 360 * np.round((x[-1, 0] - target[-1]) / 360)   # drawn on the turn of the arm where the run ends
            reference = [("Arm reference", target + turns)]

        limits = dict(arm=(), pendulum=())
        if self.config.controller == "NMPC":
            sides = {joint: np.rad2deg(np.array(list(limit.values()), dtype=float))     # None: nan
                     for joint, limit in _output_limits(self.config).items()}
            limits = dict(arm=bound_refs(sides["arm"], THETA), pendulum=bound_refs(sides["pendulum"], ALPHA))

        def line(name, title, y, quantity, group, at=t, also=(), **more):
            return Series(name=name, title=title, x=at, x_quantity=TIME, quantity=quantity,
                          traces=((quantity, y), *also), group=group, **more)

        charts = [
            line("arm-angle", "Arm angle θ", x[:, 0], THETA, _OUTPUTS, also=reference, refs=limits["arm"]),
            line("pendulum-angle", "Pendulum angle α", x[:, 1], ALPHA, _OUTPUTS, refs=limits["pendulum"]),
            Series("from-upright", t, y_label="Upright error [deg]", x_quantity=TIME, group=_OUTPUTS,
                   title="Upright error", traces=(("Upright error", _from_upright(self.x[:, 1])),)),
            line("arm-rate", "Arm rate", x[:, 2], THETA_RATE, _STATES),
            line("pendulum-rate", "Pendulum rate", x[:, 3], ALPHA_RATE, _STATES),
            Series("phase", x[:, 1] - upright, "α from upright [deg]", "α̇ [deg/s]",
                   ((ALPHA_RATE, x[:, 3]),), title="Phase portrait", group=_STATES),
            *([line("torque", "Motor torque u", self.u, TORQUE, _INPUTS, at=held,
                    refs=bound_refs([self.config.nmpc_u_min, self.config.nmpc_u_max]
                                    if self.config.controller == "NMPC" else [-c.MAX_TORQUE, c.MAX_TORQUE], TORQUE))]
              if len(held) else []),                    # a run that blew up in its first sample holds nothing
            *([line("tap", "Tap torque d", self.d, TAP, _DISTURBANCE, at=held)] if tapped else []),
            Series("energy", t, y_label="Energy [J]", x_quantity=TIME, group=_ENERGY, title="Energy balance",
                   traces=(("Energy since the start", self.energy - self.energy[0]), ("Motor work", self.motor_work),
                           *([("Tap work", self.tap_work)] if tapped else []), ("Friction loss", self.friction_loss))),
            line("motor-work", "Motor work", self.motor_work, Quantity("motor-work", "Motor work", "", "J"), _ENERGY)]
        if self.x_hat is not None and len(held):
            error = np.rad2deg(self.x_hat - self.x[:-1])
            charts += [
                Series("angle-errors", held, y_label="Angle estimation error [deg]", x_quantity=TIME, group=_ESTIMATION,
                       title="Angle errors", traces=((THETA, error[:, 0]), (ALPHA, error[:, 1]))),
                Series("rate-errors", held, y_label="Rate estimation error [deg/s]", x_quantity=TIME, group=_ESTIMATION,
                       title="Rate errors", traces=((THETA_RATE, error[:, 2]), (ALPHA_RATE, error[:, 3])))]
            for name, title, values, bounds in (("nees", "NEES", self.nees, self.nees_bounds),
                                                ("nis", "NIS", self.nis, self.nis_bounds)):
                charts.append(line(name, title, values[1:], Quantity(name, title), _ESTIMATION, at=held[1:], y_log=True,
                                   refs=tuple((f"{side} 95% bound of {title} [-]", float(value))
                                              for side, value in zip(("Lower", "Upper"), bounds, strict=True))))
        if self.d_hat is not None and len(held):
            charts.append(Series("disturbance", held, y_label="Disturbance d [N m]", x_quantity=TIME, group=_DISTURBANCE,
                                 title="Estimated disturbance", traces=(("Estimate", self.d_hat), ("True", self.d))))
        if self.length is not None and len(held):
            charts.append(line("learnt-length", "Length factor", self.length, LENGTH, _ESTIMATION, at=held,
                               refs=(("True length factor [-]",
                                      self.config.l_pend / c.PLANT["l_pend"]),),
                               bands=((ci(LENGTH), self.length - 1.96 * self.length_std,
                                       self.length + 1.96 * self.length_std),)))
        if self.solve_at is not None:
            charts += [line(name, title, values, Quantity(name, title, "", unit), _SOLVER, at=self.solve_at)
                       for name, title, values, unit in (
                           ("solve-time", "Solve time", 1e3 * self.solve_time, "ms"),
                           ("iterations", "Iterations", self.solve_iterations, ""),
                           ("cost", "Cost", self.solve_cost, ""))]
        return tuple(charts)

    def figures(self):
        return (Figure("scene", viz.scene(self.t, self.x, self.config.plant()), group="Animation", title="3D scene",
                       script=viz.PLAY),)

    def messages(self):
        return tuple(Message("Failed check", text) for text in self.failed_checks)

    def number_specs(self):
        specs = (
            Number("failed_checks", "Failed checks", headline=True, group=_CHECKS),
            Number("residual", "Energy residual", "J", group=_CHECKS),
            Number("upright_for_good", "Settling time (±2°)", "s", headline=True, group=_OUTPUTS),
            Number("first_upright", "Time to upright", "s", group=_OUTPUTS),
            Number("arm_swing", "Peak arm angle", "deg", headline=True, group=_OUTPUTS),
            Number("limit_passed", "Peak limit violation", "deg", group=_OUTPUTS),
            Number("chatter", "RMS torque (balancing)", "N m", headline=True, group=_INPUTS),
            Number("tap_swing", "Peak deviation", "deg", headline=True, group=_DISTURBANCE),
            Number("tap_recovery", "Recovery time (±2°)", "s", headline=True, group=_DISTURBANCE),
            Number("tap_arm_swing", "Peak arm deviation", "deg", group=_DISTURBANCE),
            Number("motor_work", "Motor work", "J", group=_ENERGY),
            Number("friction_loss", "Friction loss", "J", group=_ENERGY),
            *(Number(f"rms_{q.key.replace('-', '_')}", quantity=q, statistic="rmse", group=_ESTIMATION)
              for q in (THETA, ALPHA, THETA_RATE, ALPHA_RATE)),
            Number("nees_inside", "NEES inside 95%", group=_ESTIMATION),
            Number("nis_inside", "NIS inside 95%", group=_ESTIMATION),
            Number("length", quantity=LENGTH, statistic="final", group=_ESTIMATION),
            Number("length_std", "Final length factor std", group=_ESTIMATION),
            Number("solve_time_mean", "Mean solve time", "ms", group=_SOLVER),
            Number("solve_time_max", "Max solve time", "ms", group=_SOLVER))
        return tuple(spec for spec in specs if spec.name in self.numbers)
