"""The closed-loop simulations of make.py again with "Estimate length factor" off, so that the NMPC predicts with the
nominal length of the pendulum: the same seven simulated plants, the same three repeats each. Run in the pendulum's
repository:
    uv run --no-sync python <this file> [names ...]
The records go to results/simulation/, named mismatch-lengthoff-nmpc-<plant>-alpha0-<the shift in deg>.
One process at a time, as make.py."""
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make                                                                       # noqa: E402

# make.COMMON without the length factor: its switch off, and its two settings not typed (the form refuses a value
# typed for a setting behind a switch that is off).
COMMON = [pair for pair in make.COMMON if not pair.startswith("ekf_length")] + ["ekf_length=false"]
PLANTS = {name.replace("mismatch-nmpc-", "mismatch-lengthoff-nmpc-"): plant for name, plant in make.PLANTS.items()}

if __name__ == "__main__":
    only = sys.argv[1:]
    for name, plant in PLANTS.items():
        if only and name not in only:
            continue
        began = time.time()
        command = ["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, "--sweep", f"alpha0={make.SHIFTS}",
                   *(word for pair in COMMON + plant for word in ("--set", pair))]
        done = subprocess.run(command, capture_output=True, text=True)
        print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s; set: {' '.join(plant) or 'nothing'}")
        print(done.stdout.strip()[-1200:])
        if done.returncode:
            print(done.stderr.strip()[-2000:])
        sys.stdout.flush()
