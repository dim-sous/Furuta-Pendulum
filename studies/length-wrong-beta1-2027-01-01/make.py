"""What the EKF's estimate of the factor on the pendulum's length gains when that length is wrong, with the weight of
the terminal cost beta = 1, the default. Run in the pendulum's repository:
    uv run --no-sync python <this file> [on | off] [names ...]
Two simulated plants: the pendulum's length 0.7 and 1.3 times config.PLANT's, at the same mass (the form's "Pendulum
length"). Two sets: "Estimate length factor" on at its defaults, so that the NMPC predicts with the EKF's estimate of
the factor (`on`), and off, so that it predicts with the nominal length (`off`). Each plant of a set is one sweep of
three closed-loop simulations, the initial angle of the pendulum shifted by 0, 1e-6 and 2e-6 rad. Every other setting
is as in the study length-mismatch-beta1-2027-01-01, which has the pendulum with the right length: the NMPC with IPOPT
under output feedback, from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m for 20 ms at 5 s.
The records go to results/simulation/, named lengthwrong-beta1-nmpc-<plant>-alpha0-<the shift in deg> (on) and
lengthwrong-beta1-lengthoff-nmpc-<plant>-alpha0-<the shift in deg> (off).
One process at a time, so the memory cap for batches of the pendulum's CLAUDE.md is not needed; after each command the
largest resident memory of any process so far is printed."""
import resource
import subprocess
import sys
import time

import numpy as np

import config as c

BASE = ["controller=NMPC", "sees=EKF", "duration=8", "tap_size=0.005", "tap_time=5", "tap_length=0.02",
        "nmpc_terminal_weight=1"]
SETS = {"on": ("lengthwrong-beta1-nmpc-", ["ekf_length=true", "ekf_length_std=0.3", "ekf_length_hold=20"]),
        "off": ("lengthwrong-beta1-lengthoff-nmpc-", ["ekf_length=false"])}
SHIFTS = ",".join(repr(float(np.rad2deg(shift))) for shift in (0.0, 1e-6, 2e-6))       # deg, as the form takes them
PLANTS = {f"length{factor}": [f"l_pend={c.PLANT['l_pend'] * factor!r}"] for factor in (0.7, 1.3)}

if __name__ == "__main__":
    asked = sys.argv[1:]
    for which, (prefix, pairs) in SETS.items():
        if any(word in SETS for word in asked) and which not in asked:
            continue
        for plant, changed in PLANTS.items():
            if any(word in PLANTS for word in asked) and plant not in asked:
                continue
            began = time.time()
            done = subprocess.run(["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", prefix + plant,
                                   "--sweep", f"alpha0={SHIFTS}",
                                   *(word for pair in BASE + pairs + changed for word in ("--set", pair))],
                                  capture_output=True, text=True)
            peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
            print(f"=== {prefix + plant}: exit {done.returncode}, {time.time() - began:.1f} s; the largest resident memory of "
                  f"a process so far {peak:.0f} MB; set: {' '.join(changed) or 'nothing'}", flush=True)
            print(done.stdout.strip()[-400:])
            if done.returncode:
                print(done.stderr.strip()[-2500:])
