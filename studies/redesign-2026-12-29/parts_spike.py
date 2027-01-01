"""Spike (throwaway): can a form be composed of one Settings class per block, held as parts, one controller part applying
at a time? RunLab 1.31.0, no CasADi. Prints what each surface sees."""
import json
import traceback

import param
from runlab import Settings, with_overrides
from runlab.record.config import fields_of, saved, from_saved, flat, to_dict, listed_settings


def number(default, group, label, unit="", low=None, high=None, needs=None, optional=False):
    return param.Number(default, allow_None=optional, bounds=(low, high), label=label,
                        metadata=dict(group=group, unit=unit, needs=needs))


def when(**held):
    return {name: {"in": list(values)} for name, values in held.items()}


class Nmpc(Settings):
    horizon = number(0.5, "Sampling", "Prediction horizon", "s", low=0)
    q_pendulum = number(131.312, "Weighting matrices", "Q, angle of the pendulum", "1/rad^2", low=0)
    rate = param.Boolean(False, label="Constrain the rate of change of the input", metadata=dict(group="Constraints"))
    rate_max = number(0.025, "Constraints", "Largest rate of change", "N m", low=0, needs=when(rate=[True]))
    theta_max = number(None, "Constraints", "Arm angle max", "deg", optional=True)
    disturbance = param.Boolean(False, label="Predict with the estimated disturbance", metadata=dict(group="Model"))


class SwingUp(Settings):
    k = number(50.0, "Energy control", "Gain", "N m/J", low=0)
    Kp_pendulum = number(0.673346, "PID", "Kp pendulum", "N m/rad")


class Ekf(Settings):
    q_arm = number(3e-9, "Noise", "Arm process noise", "(N m)^2 s", low=0)
    push = param.Boolean(False, label="Estimate the disturbance", metadata=dict(group="Disturbance"))
    push_tau = number(0.05, "Disturbance", "Time constant", "s", low=0, needs=when(push=[True]))


def part(cls, label, needs=None, folded=False):
    return param.ClassSelector(class_=cls, default=cls(), label=label,
                               metadata=dict(group=label, needs=needs, folded=folded))


class Config(Settings):
    controller = param.Selector(default="swing-up+PID", objects=["open-loop", "swing-up+PID", "NMPC"], label="Controller",
                                metadata=dict(group="Run"))
    sees = param.Selector(default="truth", objects=["truth", "EKF"], label="Feedback", metadata=dict(group="Run"))
    duration = number(10.0, "Run", "Duration", "s", low=0)
    swing_up = part(SwingUp, "Swing-up + PID", when(controller=["swing-up+PID"]))
    nmpc = part(Nmpc, "NMPC", when(controller=["NMPC"]))
    ekf = part(Ekf, "EKF", when(sees=["EKF"]))


def attempt(title, action):
    print(f"\n--- {title}")
    try:
        out = action()
        print("OK:", out)
    except Exception as exc:
        print(f"REFUSED ({type(exc).__name__}): {exc}")


print("=== the form's fields (name | group | needs | default)")
for f in fields_of(Config):
    print(f"  {f['name']:<22} | {f['group']:<32} | {json.dumps(f['needs'])} | {f['default']!r} | part={f['part']!r}")

attempt("default config, saved", lambda: json.dumps(saved(Config())))
attempt("set nmpc.horizon with controller=NMPC",
        lambda: with_overrides(Config(), [("controller", "NMPC"), ("nmpc.horizon", "0.4")]).nmpc.horizon)
attempt("set nmpc.horizon while the controller is swing-up+PID (closed gate)",
        lambda: with_overrides(Config(), [("nmpc.horizon", "0.4")]).nmpc.horizon)
attempt("inner gate: nmpc.rate_max without nmpc.rate",
        lambda: with_overrides(Config(), [("controller", "NMPC"), ("nmpc.rate_max", "0.01")]).nmpc.rate_max)
attempt("inner gate open: nmpc.rate=true, nmpc.rate_max=0.01",
        lambda: with_overrides(Config(), [("controller", "NMPC"), ("nmpc.rate", "true"), ("nmpc.rate_max", "0.01")]).nmpc.rate_max)
attempt("optional number set then emptied",
        lambda: with_overrides(with_overrides(Config(), [("controller", "NMPC"), ("nmpc.theta_max", "60")]),
                               [("nmpc.theta_max", "none")]).nmpc.theta_max)
attempt("a name that does not exist inside the part",
        lambda: with_overrides(Config(), [("controller", "NMPC"), ("nmpc.horizonn", "0.4")]))
attempt("a bound inside a part: nmpc.horizon=-1",
        lambda: with_overrides(Config(), [("controller", "NMPC"), ("nmpc.horizon", "-1")]))
attempt("the part alone, no form: Nmpc(horizon=1.0)", lambda: Nmpc(horizon=1.0).horizon)
attempt("the part alone, overrides", lambda: to_dict(with_overrides(Nmpc(), [("q_pendulum", "10")])))
attempt("the part alone, closed inner gate", lambda: Nmpc(rate_max=0.01))
attempt("a part is immutable", lambda: setattr(Config().nmpc, "horizon", 2.0))
attempt("two configs do not share one part object", lambda: Config().nmpc is Config().nmpc)

cfg = with_overrides(Config(), [("controller", "NMPC"), ("sees", "EKF"), ("nmpc.horizon", "0.4"), ("ekf.push", "true")])
held = saved(cfg)
print("\n=== saved:", json.dumps(held))
attempt("read back", lambda: to_dict(from_saved(Config, held)) == to_dict(cfg))
attempt("flat names of a saved run", lambda: sorted(flat(Config, held)))

old = {"controller": "NMPC", "sees": "truth", "duration": 3.0, "nmpc_horizon": 1.0, "nmpc_q_pendulum": 50.0}
attempt("an OLD run file with flat names, read back (what does nmpc.horizon become?)",
        lambda: (from_saved(Config, old).nmpc.horizon, from_saved(Config, old).duration))
attempt("an OLD run file as the Lab lists it", lambda: listed_settings(Config, old))

attempt("cross-part gate declared inside a part (needs a setting of another part)", lambda: type(
    "Bad", (Settings,), dict(x=param.Boolean(False, metadata=dict(group="g", needs=when(**{"ekf.push": [True]})))))())
