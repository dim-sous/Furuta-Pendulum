"""The stress test's cases: name -> (settings of the form, reference shape or None). Angles in deg, torques in N m."""
import numpy as np
L = 0.129          # filled in by run.py from config.PLANT["l_pend"]
T = dict(duration=10.0, theta_ref=45.0, theta_ref_time=4.0, tap_size=0.02, tap_time=7.0, tap_length=0.02)   # the task
SHAPES = ("sine 45 deg, 0.25 Hz", "sine 45 deg, 1 Hz", "square +-45 deg, 1 s", "square +-80 deg, 1 s", "ramp 180 deg/s", "random steps, 0.5 s")
T0 = 2.0           # the reference moves from here on


def reference(shape):
    """theta_ref(t) [rad]: 0 until T0, then the shape."""
    d, steps = np.deg2rad, np.deg2rad(np.random.default_rng(7).uniform(-90, 90, 64))
    def f(t):
        s = t - T0
        if s < -1e-9:
            return 0.0
        k = int(np.floor(s + 1e-9))
        return {"sine 45 deg, 0.25 Hz": d(45) * np.sin(2 * np.pi * 0.25 * s), "sine 45 deg, 1 Hz": d(45) * np.sin(2 * np.pi * s),
                "square +-45 deg, 1 s": d(45) * (1 if k % 2 == 0 else -1), "square +-80 deg, 1 s": d(80) * (1 if k % 2 == 0 else -1),
                "ramp 180 deg/s": d(180) * s, "random steps, 0.5 s": steps[int(np.floor(2 * s + 1e-9))]}[shape]
    return f


def cases(l_pend):
    C = {}
    for shape in SHAPES:
        for preview in (False, True):
            C[f"reference: {shape}{', preview' if preview else ''}"] = (dict(duration=10.0, nmpc_preview=preview), shape)
    for lo, hi in ((-.04, .04), (-.03, .03), (-.02, .02), (-.02, .05)):
        C[f"input within {1e3 * lo:.0f} and {1e3 * hi:.0f} mN m"] = (T | dict(nmpc_u_min=lo, nmpc_u_max=hi), None)
    for rate in (.010, .005, .002):
        C[f"input rate within +-{1e3 * rate:.0f} mN m per sample"] = (T | dict(nmpc_rate=True, nmpc_rate_min=-rate, nmpc_rate_max=rate), None)
    for limit in (80.0, 60.0):
        for soft in (False, True):
            C[f"arm within +-{limit:.0f} deg, {'soft' if soft else 'hard'}"] = (T | dict(nmpc_theta_min=-limit, nmpc_theta_max=limit, nmpc_soft=soft), None)
    for soft in (False, True):
        C[f"pendulum within 10 deg of upright, {'soft' if soft else 'hard'}, started upright"] = (T | dict(alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=soft), None)
    C["everything at once"] = (dict(duration=10.0, nmpc_preview=True, nmpc_u_min=-.04, nmpc_u_max=.04, nmpc_rate=True, nmpc_rate_min=-.01, nmpc_rate_max=.01,
                                    nmpc_theta_min=-80.0, nmpc_theta_max=80.0, nmpc_alpha_min=-190.0, nmpc_alpha_max=190.0, nmpc_soft=True,
                                    tap_size=0.02, tap_time=7.0, tap_length=0.02), "sine 45 deg, 0.25 Hz")
    for motor in (0.8, 1.2):
        C[f"motor {'20 % weaker' if motor < 1 else '20 % stronger'}"] = (T | dict(motor=motor), None)
    for factor in (0.85, 1.15):
        C[f"pendulum {'15 % shorter' if factor < 1 else '15 % longer'}"] = (T | dict(l_pend=factor * l_pend), None)
    for tap in (.04, .06, .08):
        C[f"tap of {1e3 * tap:.0f} mN m"] = (T | dict(tap_size=tap), None)
    rng = np.random.default_rng(11)
    for i in range(12):
        x0 = dict(theta0=float(rng.uniform(-90, 90)), alpha0=float(rng.uniform(-180, 180)), theta_rate0=float(rng.uniform(-180, 180)), alpha_rate0=float(rng.uniform(-360, 360)))
        for beta in (1.0, 0.0):
            C[f"random initial state {i + 1:2d}, beta = {beta:.0f}"] = (dict(duration=6.0, nmpc_terminal_weight=beta) | x0, None)
    return C
