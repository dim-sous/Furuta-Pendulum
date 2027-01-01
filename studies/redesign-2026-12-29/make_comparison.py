"""Make the comparison simulations one after the other with the pendulum's own command line; print each one's numbers.
Run in the pendulum's repository, on the code that is to be the "before":
    uv run --no-sync python <this file> <comparison_simulations.json> <folder to save them in> [names ...]
One at a time, so the memory cap of the pendulum's CLAUDE.md holds without more."""
import json
import subprocess
import sys
import time

simulations, out = json.load(open(sys.argv[1])), sys.argv[2]
only = sys.argv[3:]
for name, pairs in simulations.items():
    if only and name not in only:
        continue
    began = time.time()
    done = subprocess.run(["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, "--out-dir", out,
                           *(word for pair in pairs for word in ("--set", pair))], capture_output=True, text=True)
    print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s")
    print(done.stdout.strip()[-1500:])
    if done.returncode:
        print(done.stderr.strip()[-2000:])
    sys.stdout.flush()
