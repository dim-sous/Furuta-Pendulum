"""The check on the numerics: the first repeat of each of the four conditions of mixed.py again, with the integration
step of the simulated plant and of the EKF halved (8 RK4 steps per sampling time of 1 ms, for config.py's 4). Run in
the pendulum's repository:
    uv run --no-sync python <this file> <the folder given to mixed.py>
The number of integration steps is not on the form, so it is set in the running program and no file is changed; the
records go to the same folder outside the repository, named <name>-alpha0-0.0-halved. use.py reads them."""
import os
import sys

import config as c

c.RK4_SUBSTEPS = 2 * c.RK4_SUBSTEPS                 # before anything of the pendulum is imported that could keep it
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mixed                                                                       # noqa: E402

if __name__ == "__main__":
    print(f"integration steps per sampling time of 1 ms: {c.RK4_SUBSTEPS}")
    mixed.run(sys.argv[1], list(mixed.CASES), mixed.SHIFTS[:1], suffix="-halved")
