"""Can a form be put together by inheritance from the blocks' own classes, under today's flat names? (RunLab 1.31.0)
The block's file would declare `nmpc_horizon = number(...)` in a class of its own, and bench.Config would inherit it."""
import param
from runlab import Settings
from runlab.record.config import fields_of


def number(default, group, label, needs=None):
    return param.Number(default, label=label, metadata=dict(group=group, needs=needs))


def switch(default, group, label, needs=None):
    return param.Boolean(default, label=label, metadata=dict(group=group, needs=needs))


NMPC, EKF = {"controller": {"in": ["NMPC"]}}, {"sees": {"in": ["EKF"]}}


class NmpcSettings(Settings):                       # as it would stand in nmpc.py
    nmpc_horizon = number(0.5, "NMPC", "Prediction horizon", needs=NMPC)
    nmpc_disturbance = switch(False, "NMPC", "Predict with the estimated disturbance", needs=NMPC | {"ekf_push": {"in": [True]}})


class EkfSettings(Settings):                        # as it would stand in estimator.py
    ekf_push = switch(False, "EKF", "Estimate disturbance", needs=EKF)


class Config(NmpcSettings, EkfSettings):            # as it would stand in bench.py
    controller = param.Selector(default="PID", objects=["PID", "NMPC"], label="Controller", metadata=dict(group="Run"))
    sees = param.Selector(default="truth", objects=["truth", "EKF"], label="Controller sees", metadata=dict(group="Run"))
    duration = number(10.0, "Run", "Duration")


def tried(what, make):
    try:
        print(f"{what}: accepted ->", make())
    except Exception as error:
        print(f"{what}: {type(error).__name__}: {error}")


print("order of the form's settings:", [f["name"] for f in fields_of(Config)])
tried("1. the form at its defaults", lambda: Config().nmpc_horizon)
tried("2. the form, an NMPC setting while the controller is the PID", lambda: Config(nmpc_horizon=1.0))
tried("3. the form, the condition between the two blocks, closed", lambda: Config(controller="NMPC", nmpc_disturbance=True))
tried("4. the form, the condition between the two blocks, open",
      lambda: Config(controller="NMPC", sees="EKF", ekf_push=True, nmpc_disturbance=True).nmpc_disturbance)
tried("5. the block's class alone, at its defaults", lambda: NmpcSettings().nmpc_horizon)
tried("6. the block's class alone, one setting changed", lambda: NmpcSettings(nmpc_horizon=1.0).nmpc_horizon)
c = Config()
tried("7. a setting of the form changed after it is built", lambda: setattr(c, "nmpc_horizon", 2.0))
