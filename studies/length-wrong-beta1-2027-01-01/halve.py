"""The check on the numerics: the first repeat of each of the four conditions of make.py again, with the integration
step of the simulated plant and of the EKF halved (8 RK4 steps per sampling time of 1 ms, for config.py's 4), held
beside the record that make.py made. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository>
The number of integration steps is not on the form, so it is set in the running program and no file is changed; the
records go to the folder outside the repository, named <name>-halved."""
import os
import sys

import config as c

c.RK4_SUBSTEPS = 2 * c.RK4_SUBSTEPS                 # before anything of the pendulum is imported that could keep it
out = sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gain                                                                        # noqa: E402
import make                                                                        # noqa: E402
from runlab.cli import main                                                        # noqa: E402

show = lambda v, d: "-" if v is None else f"{v:.{d}f}"
print("| set | length of the pendulum | integration steps per ms | stabilized | s at 8 s | first within 2 deg [s] | within 2 deg "
      "for good [s] | arm's furthest angle [deg] | after the disturbance [deg] | speed error, 1st s [deg/s] | ended [s] | "
      "failed checks |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for which, (prefix, pairs) in make.SETS.items():
    for plant, changed in make.PLANTS.items():
        name, factor = prefix + plant, float(plant.removeprefix("length"))
        sys.argv = ["furuta", "run", "simulation", "--name", name + "-halved", "--out-dir", out,
                    *(word for pair in make.BASE + pairs + changed + ["alpha0=0.0"] for word in ("--set", pair))]
        stdout, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            main()
        except SystemExit as stop:
            if stop.code:
                raise
        finally:
            sys.stdout = stdout
        for steps, path in ((c.RK4_SUBSTEPS // 2, f"results/simulation/{name}-alpha0-0.0.json"),
                            (c.RK4_SUBSTEPS, os.path.join(out, "simulation", name + "-halved.json"))):
            o = gain.one(path, factor, which == "on")
            print(f"| {which} | times {factor} | {steps} | {'yes' if o['ok'] else 'no'} | {show(o['s_end'], 4)} | "
                  f"{show(o['first'], 3)} | {show(o['for_good'], 3)} | {o['arm_swing']:.0f} | {show(o['tap_swing'], 2)} | "
                  f"{o['speed_rms']:.1f} | {o['ended']:.3f} | {len(o['failed'])} |", flush=True)
