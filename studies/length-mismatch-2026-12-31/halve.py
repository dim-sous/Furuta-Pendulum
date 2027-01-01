"""The check on the numerics: one closed-loop simulation per simulated plant again, with the integration step of the
simulated plant and of the EKF halved (8 RK4 steps per sampling time of 1 ms, for config.py's 4), held beside the
record that make.py made. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository> [make_off]
With `make_off` the same for the simulations of make_off.py, "Estimate length factor" off: they have no s.
The number of integration steps is not on the form, so it is set in the running program and no file is changed."""
import importlib
import os
import sys

import config as c

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import read                                                                       # noqa: E402
from runlab.cli import main                                                        # noqa: E402

out, make = sys.argv[1], importlib.import_module(sys.argv[2] if len(sys.argv) > 2 else "make")
c.RK4_SUBSTEPS = 2 * c.RK4_SUBSTEPS
print("| simulated plant | integration steps per ms | s at 8 s | after the disturbance [deg] | first within 2 deg [s] | stabilized | failed checks | "
      "within 2 deg for good [s] | arm's furthest angle [deg] |")
print("|---|---|---|---|---|---|---|---|---|")
for name, plant in make.PLANTS.items():
    sys.argv = ["furuta", "run", "simulation", "--name", name + "-halved", "--out-dir", out,
                *(word for pair in make.COMMON + ["alpha0=0.0"] + plant for word in ("--set", pair))]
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
        o = read.read(path)
        print(f"| {name.split('nmpc-')[1]} | {steps} | {o.get('s_end', float('nan')):.4f} | {o['tap']:.2f} | "
              f"{o['numbers'].get('first_upright', float('nan')):.3f} | {'yes' if o['ok'] else 'no'} | {len(o['failed'])} | "
              f"{o['numbers'].get('upright_for_good', float('nan')):.3f} | {o['numbers']['arm_swing']:.0f} |", flush=True)
