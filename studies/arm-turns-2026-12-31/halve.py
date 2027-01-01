"""The check on the numerics: one closed-loop simulation of each condition again (the first repeat), with the
integration step of the simulated plant and of the EKF halved (8 RK4 steps per sampling time of 1 ms, for config.py's
4), held beside the record that make.py made. Run in the pendulum's repository:
    uv run --no-sync python <this file> <the folder outside the repository that make.py wrote to>
The number of integration steps is not on the form, so it is set in the running program and no file is changed; the
records go to the folder outside the repository, named <name>-halved. The friction of the two system models is given
by wrapping nmpc.controller and estimator.ekf, as make.py does for the two models apart; its control shows that this
gives the record of the other way, bit for bit."""
import os
import sys

import config as c

c.RK4_SUBSTEPS = 2 * c.RK4_SUBSTEPS                 # before anything of the pendulum is imported that could keep it
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1]
import estimator                                                                   # noqa: E402
import make                                                                        # noqa: E402
import nmpc                                                                        # noqa: E402
import table                                                                       # noqa: E402

BY_COMMAND, OUTSIDE = "results/simulation/{}.json", os.path.join(out, "simulation", "{}.json")
SHIFT, BOTH = ["alpha0=0.0"], make.friction(1.3, 1.3)
CONDITIONS = {  # the name -> (the settings, the factor on the friction in the NMPC's system model, in the EKF's, the
    # record made with config.py's integration steps)
    **{name: (make.COMMON + plant + SHIFT, 1.0, 1.0, BY_COMMAND.format(name + "-alpha0-0.0"))
       for name, plant in make.BY_COMMAND.items()},
    "armturns-matched1.3": (make.COMMON + BOTH + SHIFT, 1.3, 1.3, OUTSIDE.format("armturns-matched1.3-alpha0-0.0")),
    "armturns-nmpcmodel1.3": (make.COMMON + BOTH + SHIFT, 1.3, 1.0, OUTSIDE.format("armturns-nmpcmodel1.3-alpha0-0.0")),
    "armturns-ekfmodel1.3": (make.COMMON + BOTH + SHIFT, 1.0, 1.3, OUTSIDE.format("armturns-ekfmodel1.3-alpha0-0.0")),
    "armturns-friction1.1-30s": (make.LONG["armturns-friction1.1-30s"], 1.0, 1.0,
                                 BY_COMMAND.format("armturns-friction1.1-30s")),
}

whole = nmpc.controller, estimator.ekf
print("| condition | integration steps per ms | stabilized | first within 2 deg [s] | within 2 deg for good [s] | "
      "arm's furthest angle [deg] | arm at the end [turns] | falls back | torque at its limit, first 3 s | failed checks |")
print("|---|---|---|---|---|---|---|---|---|---|")
for name, (pairs, of_nmpc, of_ekf, made) in CONDITIONS.items():
    nmpc.controller, estimator.ekf = make.scaled(whole[0], of_nmpc, []), make.scaled(whole[1], of_ekf, [])
    make.simulate(name + "-halved", pairs, out)
    for steps, path in ((c.RK4_SUBSTEPS // 2, made), (c.RK4_SUBSTEPS, OUTSIDE.format(name + "-halved"))):
        o = table.read(path)
        show = lambda v, d: "never" if v is None else f"{v:.{d}f}"                                        # noqa: E731
        print(f"| {name.removeprefix('armturns-')} | {steps} | {'yes' if o['ok'] else 'no'} | {show(o['first'], 3)} | "
              f"{show(o['for_good'], 3)} | {o['arm_swing']:.0f} | {o['turns']:+.2f} | {o['falls']} | {o['at_limit']:.2f} | "
              f"{len(o['failed'])} |", flush=True)
