"""The check on the numerics: the first repeat of each condition of this study again, with the integration step of the
simulated plant and of the EKF halved (8 RK4 steps per sampling time of 1 ms, for config.py's 4), held beside the
record that make.py made. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository> [terminal1 | horizon1s ...]
The number of integration steps is not on the form, so it is set in the running program and no file is changed; the
records go to the folder outside the repository, named <name>-halved."""
import os
import sys

import config as c

c.RK4_SUBSTEPS = 2 * c.RK4_SUBSTEPS                 # before anything of the pendulum is imported that could keep it
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
out, asked = sys.argv[1], sys.argv[2:]
import make                                                                        # noqa: E402
import table                                                                       # noqa: E402
from runlab.cli import main                                                        # noqa: E402

show = lambda v, d: "never" if v is None else f"{v:.{d}f}"                                                # noqa: E731
print("| condition | integration steps per ms | stabilized | first within 2 deg [s] | within 2 deg for good [s] | "
      "arm's furthest angle [deg] | arm at the end [turns] | falls back | torque at a limit, first 3 s | after the "
      "disturbance [deg] | failed checks |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for name, pairs in make.SETS.items():
    if asked and name not in asked:
        continue
    for factor in make.FACTORS:
        record = f"armturns-{name}-friction{factor}"
        sys.argv = ["furuta", "run", "simulation", "--name", record + "-halved", "--out-dir", out,
                    *(word for pair in make.COMMON + pairs + make.friction(factor) + ["alpha0=0.0"]
                      for word in ("--set", pair))]
        stdout, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            main()
        except SystemExit as stop:
            if stop.code:
                raise
        finally:
            sys.stdout = stdout
        for steps, path in ((c.RK4_SUBSTEPS // 2, f"results/simulation/{record}-alpha0-0.0.json"),
                            (c.RK4_SUBSTEPS, os.path.join(out, "simulation", record + "-halved.json"))):
            o = table.read(path)
            print(f"| {name}, friction times {factor} | {steps} | {'yes' if o['ok'] else 'no'} | {show(o['first'], 3)} | "
                  f"{show(o['for_good'], 3)} | {o['arm_swing']:.0f} | {o['turns']:+.2f} | {o['falls']} | "
                  f"{o['at_limit']:.2f} | {show(o['tap_swing'], 2)} | {len(o['failed'])} |", flush=True)
