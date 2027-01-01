"""Whether the terminal cost or a longer prediction horizon removes the motion that does not end when the friction of
the simulated plant is above the friction in the NMPC's system model (the study arm-turns-2026-12-31): the closed-loop
simulations, made one after the other with the pendulum's own command. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository> [terminal1 | horizon1s | probe ...]
Every simulation is the NMPC with IPOPT under output feedback, from the stable equilibrium at rest, 8 s, a disturbance
of 5 mN m for 20 ms at t = 5 s, "Estimate length factor" off: the conditions of that study. Three repeats of each
condition, the initial angle of the pendulum shifted by 0, 1e-6 and 2e-6 rad. The friction of both joints of the plant
is 1.0, 1.1, 1.2 and 1.3 times its default; the system model keeps its own.
- terminal1: the weight of the terminal cost 1, the default; the prediction horizon 0.5 s, the default.
- horizon1s: the weight of the terminal cost 0; the prediction horizon 1 s.
  Records: results/simulation/armturns-<set>-friction<factor>-alpha0-<the shift in deg>.
- probe: one closed-loop simulation of 0.05 s with the horizon of 1 s and no disturbance, written to the folder
  outside the repository: it builds the solver for that horizon, and its peak memory is read before the set is made.
After each command the largest resident memory of any process started so far is printed."""
import resource
import subprocess
import sys
import time

import numpy as np

import config as c

COMMON = ["controller=NMPC", "sees=EKF", "duration=8", "tap_size=0.005", "tap_time=5", "tap_length=0.02",
          "ekf_length=false"]
SETS = {"terminal1": ["nmpc_terminal_weight=1", "nmpc_horizon=0.5"],
        "horizon1s": ["nmpc_terminal_weight=0", "nmpc_horizon=1.0"]}
FACTORS = (1.0, 1.1, 1.2, 1.3)
SHIFTS = [repr(float(np.rad2deg(shift))) for shift in (0.0, 1e-6, 2e-6)]                # deg, as the form takes them
TORQUES = ("viscous", "coulomb", "breakaway")


def friction(factor):
    """The friction torques of both joints of the plant times `factor`; the breakaway speeds stay."""
    return [f"{joint}_{key}={torques[key] * factor!r}" for joint, torques in
            (("arm", c.FRICTION_ARM), ("pend", c.FRICTION_PEND)) for key in TORQUES]


def command(name, pairs, *more):
    began = time.time()
    done = subprocess.run(["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, *more,
                           *(word for pair in pairs for word in ("--set", pair))], capture_output=True, text=True)
    peak = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024
    print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s; the largest resident memory of a process so "
          f"far {peak:.0f} MB")
    print(done.stdout.strip()[-500:])
    if done.returncode:
        print(done.stderr.strip()[-2500:])
    sys.stdout.flush()
    return done.returncode


if __name__ == "__main__":
    out, asked = sys.argv[1], sys.argv[2:]
    if "probe" in asked:
        command("armturns-horizon1s-probe", ["controller=NMPC", "sees=EKF", "duration=0.05", "ekf_length=false",
                                             *SETS["horizon1s"]], "--out-dir", out)
    for name, pairs in SETS.items():
        if name in asked:
            for factor in FACTORS:
                command(f"armturns-{name}-friction{factor}", COMMON + pairs + friction(factor),
                        "--sweep", f"alpha0={','.join(SHIFTS)}")
