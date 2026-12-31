"""The pendulum on RunLab: what `furuta run simulation` and the Lab (`uv run lab`) can set, run, keep and draw.

The module is both the project's declaration (NAMES to get_component) and its one piece, the simulation (Config, Record,
run). An NMPC or EKF setting is declared here once, with its value and the reason for it; every other default comes
from config.py. The page speaks degrees; the code, radians.
"""
import dataclasses
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import param
from runlab import TIME, Figure, Message, Number, Provenance, Quantity, Series, Settings, bound_refs, ci, stamp
from runlab import Record as _Record

import config as c
import control
import estimator
import nmpc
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
_RUBS = _when(friction=[True])
_FEEDBACK = _when(controller=["PID", "swing-up+PID", "NMPC"])


def _angle_limit(joint, label):
    return _number(None, "NMPC", label, "deg",
                   "Empty: no limit. Turns count: upright is 180, -180, 540 ..." if joint == "pendulum" else
                   "Empty: no limit. Turns count.", needs=_NMPC, optional=True)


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

    # The NMPC (nmpc.py; docs/math.md, section 10). A value is typed here and nowhere else; the comment above it is the
    # reason for it. Sources [n] are the References in docs/math.md. The solvers' own options are config.NMPC_OPTIONS.
    # "IPOPT" [14] solves every OCP to convergence, with the exact Hessian; "RTI" is the real-time iteration [36]: IPOPT
    # for the first OCP only, then one iteration for each.
    nmpc_solver = _choice("IPOPT", "NMPC", "Solver", {name: line for name, (_, line) in nmpc.SOLVERS.items()},
                          needs=_NMPC)
    # 20-40x the closed-loop bandwidth [28], the bandwidth about twice the upright pendulum's unstable pole, 12.9 rad/s
    # [29], gives 6-12 ms; 5 ms, the fast end, worked on a real Furuta pendulum, whose swing-up failed above 9 ms [27].
    # The plant and the EKF keep config.DT.
    nmpc_period = _number(0.005, "NMPC", "Sample time", "s", "Between solves; a multiple of 1 ms.", above=0,
                          needs=_NMPC)
    # RK4 steps per sample time in the prediction. Against a fine-step reference, 1.5 s predictions along the energy
    # swing-up erred by at most 0.045 deg with 3 steps (a quarter of an encoder count), 0.146 deg with 2 (83% of a
    # count: too little margin, as the error is not monotone in the step count near the Coulomb band) (2026-11-08).
    nmpc_substeps = param.Integer(3, bounds=(1, None), label="Integration steps per sample",
                                  metadata=dict(group="NMPC", needs=_NMPC))
    # Published swing-up NMPCs predict about the whole swing-up ([27]: 350 ms ahead for a 392 ms swing-up); this one
    # swings up in ~0.55 s. Experiments growing from balancing to swing-up (2026-11-08, FINDINGS.md): 0.25 s balanced
    # but left the arm unsettled, 0.5 s settled it and caught the pendulum from every start tried, hanging rest
    # included.
    nmpc_horizon = _number(0.5, "NMPC", "Prediction horizon", "s", "A multiple of the sample time.",
                           above=0, needs=_NMPC)
    # Only the torques before it are free, the later ones repeat the last of them [34]; empty: the whole horizon.
    nmpc_control_horizon = _number(None, "NMPC", "Control horizon", "s",
                                   "The torque is held after it; empty: the whole prediction horizon. A new one "
                                   "compiles the solver again.", above=0, needs=_NMPC, optional=True)
    # The cost's weights on the squared pendulum and arm errors, the squared torque and its squared change per sample,
    # each 1 / (largest acceptable value)^2 (Bryson's rule [16]) to six digits: 1 / (5 deg)^2, 1 / (30 deg)^2,
    # 1 / (0.05 N m)^2 and 1 / (0.025 N m)^2, the full range in ~10 ms. The first three are the PID tuner's
    # (config.TUNE).
    nmpc_q_pendulum = _number(131.312, "NMPC", "Weight Q_α, pendulum angle", "1/rad²",
                              "Times 2(1 + cos α): near upright, the squared error. A new weight compiles the solver "
                              "again.", low=0, needs=_NMPC)
    nmpc_q_arm = _number(3.64756, "NMPC", "Weight Q_θ, arm angle", "1/rad²",
                         "Times 2(1 − cos θ): near 0, the squared angle.", low=0, needs=_NMPC)
    # The weights on the squared rates, 0 as in the PID tuner's cost: no term; [27] weighs each rate 1/500 of the
    # pendulum's angle.
    nmpc_q_pendulum_rate = _number(0.0, "NMPC", "Weight Q_α̇, pendulum rate", "s²/rad²", "Times α̇².",
                                   low=0, needs=_NMPC)
    nmpc_q_arm_rate = _number(0.0, "NMPC", "Weight Q_θ̇, arm rate", "s²/rad²", "Times θ̇².", low=0,
                              needs=_NMPC)
    nmpc_r = _number(400.0, "NMPC", "Weight R, torque", "1/(N m)²", "Times u².", low=0, needs=_NMPC)
    nmpc_r_change = _number(1600.0, "NMPC", "Weight RΔ, torque change", "1/(N m)²",
                            "Times the squared change of u from the sample before.", low=0, needs=_NMPC)
    # Predict with the reference's future values, not with the present one held over the horizon; off, as the PID
    # cannot look ahead either.
    nmpc_preview = _switch(False, "NMPC", "Preview the reference",
                           "Predict with its future values; off: with the present one.", needs=_NMPC)
    # The input's limits, inside the cap every controller shares.
    nmpc_u_min = _number(-c.MAX_TORQUE, "NMPC", "Input min", "N m", low=-c.MAX_TORQUE, high=0, needs=_NMPC)
    nmpc_u_max = _number(c.MAX_TORQUE, "NMPC", "Input max", "N m", low=0, high=c.MAX_TORQUE, needs=_NMPC)
    # Limits on the torque's change per sample, off; their values are the change nmpc_r_change is made from, only a
    # place to start from.
    nmpc_rate = _switch(False, "NMPC", "Limit the input rate", "Switching it compiles the solver again.",
                        needs=_NMPC)
    nmpc_rate_min = _number(-0.025, "NMPC", "Input rate min", "N m/sample", high=0,
                            needs=_when(nmpc_rate=[True]))
    nmpc_rate_max = _number(0.025, "NMPC", "Input rate max", "N m/sample", low=0,
                            needs=_when(nmpc_rate=[True]))

    # The limits of the two angles, empty for none.
    nmpc_theta_min = _angle_limit("arm", "Arm angle min")
    nmpc_theta_max = _angle_limit("arm", "Arm angle max")
    nmpc_alpha_min = _angle_limit("pendulum", "Pendulum angle min")
    nmpc_alpha_max = _angle_limit("pendulum", "Pendulum angle max")
    # Whether the angles' limits may be passed, and the weights on the angle past them and on its square, the second
    # 1 / (1 deg)^2. The first is above the hard limits' largest Lagrange multiplier per sample time in swing-ups with
    # the arm within +-80, 60, 45 and 30 deg: 4.3e3, 7.4e3, 9.6e4 and 2.4e4 1/rad (2026-12-25, FINDINGS.md), so the
    # penalty is exact there [15].
    nmpc_soft = _switch(False, "NMPC", "Soften the angle limits",
                        "They may be passed, at a price. Switching it compiles the solver again.", needs=_NMPC)
    nmpc_soft_linear = _number(1e5, "NMPC", "Weight ρ1, limit passed", "1/rad",
                               "Times the angle past a limit. A new weight compiles the solver again.", low=0,
                               needs=_when(nmpc_soft=[True]))
    nmpc_soft_quadratic = _number(3282.81, "NMPC", "Weight ρ2, limit passed squared", "1/rad²",
                                  "Times its square. A new weight compiles the solver again.", low=0,
                                  needs=_when(nmpc_soft=[True]))

    # beta, times the LQR's cost to go from the last predicted state; 0 for none, as the horizon alone can do [26]. 1,
    # the LQR's own cost, against 0 settles a 45 deg step of the arm in 0.73 s, not 1.25 s, for up to 1 deg more lean
    # after a 20 mN m tap (2026-12-25, FINDINGS.md); more makes up for the finite reach of the linear model [25].
    nmpc_terminal_weight = _number(1.0, "NMPC", "Weight β, terminal cost", "",
                                   "Times the LQR's cost to go from the last predicted state; 0: none. A new weight "
                                   "compiles the solver again.", low=0, needs=_NMPC)
    # The last predicted state must lie where the LQR's law meets the torque's limits; off.
    nmpc_terminal_set = _switch(False, "NMPC", "Terminal constraint",
                                "The last predicted state must lie where the LQR law meets the torque's limits. "
                                "Switching it compiles the solver again.", needs=_NMPC)
    # Predict with the EKF's estimate of the disturbance, where it makes one, fading as in the EKF; off: the torque
    # gets noisier and some solves of the swing-up take hundreds of iterations (2026-12-25, FINDINGS.md).
    nmpc_disturbance = _switch(False, "NMPC", "Predict with the estimated disturbance",
                               "The EKF's, fading with its time constant. Switching it compiles the solver again.",
                               needs=_NMPC | _when(ekf_push=[True]))

    # The EKF (estimator.py; docs/math.md, section 7), for runs whose controller sees its estimate. A value is typed
    # here and nowhere else; the comment above it is the reason for it. The friction of its model, which the form does
    # not show, is config.EKF.
    # Process noise: white torque noise on the arm's and the pendulum's joints, entering as the motor torque and the
    # tap do, of this intensity per joint, chosen on a sweep (2026-12-23): 3e-9, the lowest value tried at which the
    # NMPC keeps the pendulum after a 40 mN m tap (1e-9 loses it); larger values shrink the swing after a tap a little
    # and add chatter.
    ekf_q_arm = _number(3e-9, "EKF", "Arm process noise Q", "(N m)² s", low=0, needs=_EKF)
    ekf_q_pendulum = _number(3e-9, "EKF", "Pendulum process noise Q", "(N m)² s", low=0, needs=_EKF)
    # Measurement: an angle plus white noise of this variance, the rounding error's resolution^2 / 12 [19, sec. 4.2].
    ekf_r_arm = _number(c.ENCODER_RESOLUTION**2 / 12, "EKF", "Arm measurement noise R", "rad²", above=0, needs=_EKF)
    ekf_r_pendulum = _number(c.ENCODER_RESOLUTION**2 / 12, "EKF", "Pendulum measurement noise R", "rad²", above=0,
                             needs=_EKF)
    # The filter starts from the first reading with zero velocities, uncertain by these (the angles: the same rounding
    # error).
    ekf_std_angle = _number(c.ENCODER_RESOLUTION / 12**0.5, "EKF", "Initial std, angles", "rad", above=0, needs=_EKF)
    ekf_std_rate = _number(1.0, "EKF", "Initial std, rates", "rad/s", above=0, needs=_EKF)
    # An unknown push on the pendulum's joint as a fifth state, fading as a first-order Gauss-Markov process [31, 25]
    # (estimator.ekf) with this time constant, and of this stationary standard deviation. Off: with it the NMPC keeps
    # the pendulum, but the rates' estimates and the torque get noisier (2026-12-25, FINDINGS.md); with an earlier
    # update no push size worked for both controllers.
    ekf_push = _switch(False, "EKF", "Estimate disturbance", needs=_EKF)
    ekf_push_tau = _number(0.05, "EKF", "Disturbance time constant", "s", above=0, needs=_when(ekf_push=[True]))
    ekf_push_std = _number(0.005, "EKF", "Disturbance std", "N m", above=0, needs=_when(ekf_push=[True]))
    # The pendulum's length as a further state, a factor of config.PLANT's at the same mass, constant and starting at 1
    # with this standard deviation, not updated within the hold angle of upright (estimator.ekf); off: the length is
    # taken as known. The NMPC then predicts with the learnt length too; the PID and the swing-up law do not use it.
    # Tried 2026-12-23 with rods 30% shorter and longer: learnt within 5% in 25 ms of swing-up, and the NMPC then
    # balances the longer one, which it loses otherwise. Without the hold the length drifts while balancing (3.5% in
    # 40 s, mostly from the encoders' rounding).
    ekf_length = _switch(False, "EKF", "Estimate length factor",
                         "The NMPC then predicts with the learnt length.", needs=_EKF)
    ekf_length_std = _number(0.3, "EKF", "Initial std, length factor", "", above=0, needs=_when(ekf_length=[True]))
    ekf_length_hold = _number(20.0, "EKF", "Length factor held within", "deg", "Of upright.",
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


_TO_SI = {"deg": np.deg2rad, "deg/s": np.deg2rad}


def settings(cfg, group):
    """The settings of one group of the form as a block takes them: one object with an attribute per setting, named as
    on the form. A setting declared in deg or deg/s arrives in rad or rad/s; an empty one is None."""
    held = {}
    for name, p in type(cfg).param.objects(instance=False).items():
        if (p.metadata or {}).get("group") == group:
            value, to_si = getattr(cfg, name), _TO_SI.get(p.metadata.get("unit"))
            held[name] = value if value is None or to_si is None else float(to_si(value))
    if not held:
        raise ValueError(f"the form has no group {group!r}")
    return SimpleNamespace(**held)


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


def _controller(cfg):
    gains = {name: getattr(cfg, name) for name in control.GAINS}
    if cfg.controller == "open-loop":
        return control.open_loop(_torque(cfg))
    if cfg.controller == "PID":
        return control.pid(**gains, dt=c.DT, reference=_reference(cfg))
    if cfg.controller == "swing-up+PID":
        return control.swing_up(gains, cfg.swing_k, np.deg2rad(cfg.swing_enter), np.deg2rad(cfg.swing_leave), c.DT,
                                _reference(cfg))
    pushes = cfg.sees == "EKF" and cfg.ekf_push                     # the EKF estimates a disturbance
    return nmpc.controller(                                         # it predicts with the EKF's model of the friction
        settings(cfg, "NMPC"), dt=c.DT, friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"],
        reference=_reference(cfg), length=cfg.sees == "EKF" and cfg.ekf_length,
        push_tau=cfg.ekf_push_tau if pushes else None)


def _estimator(cfg):
    if cfg.sees == "truth":
        return None
    return estimator.ekf(settings(cfg, "EKF"), friction_arm=c.EKF["friction_arm"],
                         friction_pend=c.EKF["friction_pend"], dt=c.DT, substeps=c.RK4_SUBSTEPS)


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
        limits = nmpc.limits(settings(cfg, "NMPC"))                 # rad; NaN: none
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
    solve_at: np.ndarray | None = None          # (S,) with the NMPC, per OCP: when, its solver's iterations, the cost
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
            arm, pendulum = np.rad2deg(nmpc.limits(settings(self.config, "NMPC")))      # NaN: none
            limits = dict(arm=bound_refs(arm, THETA), pendulum=bound_refs(pendulum, ALPHA))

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
