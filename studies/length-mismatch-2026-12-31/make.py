"""Make the closed-loop simulations of this study with the pendulum's own command line, one after the other.
Run in the pendulum's repository:
    uv run --no-sync python <this file> [names ...]
Seven simulated plants: none of its model parameters off, or one of three 30% low or high (the factor on the motor
torque, the pendulum's mass, the friction torques of both joints). Each plant is one sweep of three closed-loop
simulations, the initial angle of the pendulum shifted by 0, 1e-6 and 2e-6 rad, as on 2026-12-23 (rob7.py of the study
rod-length-2026-12-23). The records go to results/simulation/, named <name>-alpha0-<the shift in deg>.
One process at a time, so the memory cap for batches of the pendulum's CLAUDE.md is not needed."""
import subprocess
import sys
import time

import numpy as np

import config as c

# The NMPC under output feedback, predicting with the EKF's estimate of the factor on the pendulum's length (its
# defaults written out); from the stable equilibrium at rest; 8 s; a disturbance of 5 mN m for 20 ms at t = 5 s.
# The weight of the terminal cost is 0, as it was on 2026-12-23; the default has been 1 since.
COMMON = ["controller=NMPC", "sees=EKF", "duration=8", "tap_size=0.005", "tap_time=5", "tap_length=0.02",
          "ekf_length=true", "ekf_length_std=0.3", "ekf_length_hold=20", "nmpc_terminal_weight=0"]
SHIFTS = ",".join(repr(float(np.rad2deg(shift))) for shift in (0.0, 1e-6, 2e-6))       # deg, as the form takes them


def friction(factor):
    """Every friction torque of both joints times `factor`; the breakaway speeds stay (scale_fr of plant.py)."""
    return [f"{joint}_{key}={torques[key] * factor!r}" for joint, torques in (("arm", c.FRICTION_ARM), ("pend", c.FRICTION_PEND))
            for key in ("viscous", "coulomb", "breakaway")]


PLANTS = {"mismatch-nmpc-none": []}
for factor in (0.7, 1.3):
    PLANTS[f"mismatch-nmpc-motor{factor}"] = [f"motor={c.PLANT['motor'] * factor!r}"]
    PLANTS[f"mismatch-nmpc-mass{factor}"] = [f"m_pend={c.PLANT['m_pend'] * factor!r}"]
    PLANTS[f"mismatch-nmpc-friction{factor}"] = friction(factor)

if __name__ == "__main__":
    only = sys.argv[1:]
    for name, plant in PLANTS.items():
        if only and name not in only:
            continue
        began = time.time()
        command = ["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, "--sweep", f"alpha0={SHIFTS}",
                   *(word for pair in COMMON + plant for word in ("--set", pair))]
        done = subprocess.run(command, capture_output=True, text=True)
        print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s; set: {' '.join(plant) or 'nothing'}")
        print(done.stdout.strip()[-1200:])
        if done.returncode:
            print(done.stderr.strip()[-2000:])
        sys.stdout.flush()
