"""Can a setting OUTSIDE the parts be gated on a setting inside a part? And can two parts be told apart by one choice?"""
import param
from runlab import Settings, with_overrides
from runlab.record.config import fields_of


class Ekf(Settings):
    push = param.Boolean(False, label="Estimate disturbance", metadata=dict(group="Disturbance"))


class Nmpc(Settings):
    horizon = param.Number(0.5, metadata=dict(group="Sampling"))


def part(cls, label, needs=None):
    return param.ClassSelector(class_=cls, default=cls(), label=label, metadata=dict(group=label, needs=needs))


def attempt(title, make):
    try:
        print(f"{title}: OK -> {make()}")
    except Exception as error:                                   # the experiment reports every refusal
        print(f"{title}: REFUSED ({type(error).__name__}) {str(error)[:230]}")


class Config(Settings):
    controller = param.Selector(default="PID", objects=["PID", "NMPC"], metadata=dict(group="Run"))
    sees = param.Selector(default="truth", objects=["truth", "EKF"], metadata=dict(group="Run"))
    ekf = part(Ekf, "EKF", needs={"sees": {"in": ["EKF"]}})
    nmpc = part(Nmpc, "NMPC", needs={"controller": {"in": ["NMPC"]}})
    feed_disturbance = param.Boolean(False, label="The NMPC predicts with the estimated disturbance",
                                     metadata=dict(group="Wiring", needs={"controller": {"in": ["NMPC"]},
                                                                          "ekf.push": {"in": [True]}}))


attempt("0. the form's fields", lambda: [(f["name"], f.get("needs")) for f in fields_of(Config)] if isinstance(fields_of(Config)[0], dict) else [getattr(f, "name", f) for f in fields_of(Config)])
attempt("1. default config", lambda: Config().feed_disturbance)
attempt("2. wiring on, both gates open", lambda: with_overrides(Config(), [("controller", "NMPC"), ("sees", "EKF"), ("ekf.push", "true"), ("feed_disturbance", "true")]).feed_disturbance)
attempt("3. wiring on, the EKF's switch off", lambda: with_overrides(Config(), [("controller", "NMPC"), ("sees", "EKF"), ("feed_disturbance", "true")]).feed_disturbance)
attempt("4. wiring on, no EKF at all", lambda: with_overrides(Config(), [("controller", "NMPC"), ("feed_disturbance", "true")]).feed_disturbance)
