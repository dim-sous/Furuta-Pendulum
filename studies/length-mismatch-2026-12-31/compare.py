"""Hold the closed-loop simulations of make_off.py ("Estimate length factor" off: the NMPC predicts with the nominal
length) beside those of make.py (on: it predicts with the EKF's estimate), plant by plant. Run in the pendulum's
repository:    uv run --no-sync python <this file> [<a json file to write the numbers to>]
For each number of a plant: its range over the three repeats in each set, the difference of the two means, and the
floor, which is the larger of the two ranges. A difference is marked only when it is above the floor.
The numbers are the record's own (bench.py): the time from which the pendulum stays within 2 deg of the unstable
equilibrium, the time at which it is first within 2 deg, the arm's furthest angle from its start, the pendulum's
largest angle from the unstable equilibrium after the disturbance, the time to come back within 2 deg after it; and
read.py's: stabilized or not, the RMS estimation error of the pendulum's angular velocity in the first second."""
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make                                                                       # noqa: E402
import read                                                                       # noqa: E402

NUMBERS = {"upright_for_good": ("within 2 deg for good [s]", 3), "first_upright": ("first within 2 deg [s]", 3),
           "arm_swing": ("arm's furthest angle [deg]", 0), "tap_swing": ("largest angle after the disturbance [deg]", 2),
           "tap_recovery": ("back within 2 deg after the disturbance [s]", 3),
           "speed_rms": ("RMS estimation error of the pendulum's angular velocity, first second [deg/s]", 1),
           "iterations": ("solver iterations per OCP", 1)}


def records(prefix, plant):
    out = [read.read(path) for path in sorted(glob.glob(f"results/simulation/{prefix}-{plant}-alpha0-*.json"))]
    for o in out:
        o["numbers"] |= dict(speed_rms=o["speed_rms"], iterations=o["iterations"])
    return out


def span(values, digits):
    if not values:
        return "never"
    low, high = min(values), max(values)
    return f"{low:.{digits}f}" if round(low, digits) == round(high, digits) else f"{low:.{digits}f} to {high:.{digits}f}"


if __name__ == "__main__":
    table = {}
    for name in make.PLANTS:
        plant = name.removeprefix("mismatch-nmpc-")
        on, off = records("mismatch-nmpc", plant), records("mismatch-lengthoff-nmpc", plant)
        print(f"\n=== {plant}: stabilized {sum(o['ok'] for o in on)} of {len(on)} with the estimate on, "
              f"{sum(o['ok'] for o in off)} of {len(off)} with it off; failed checks {[len(o['failed']) for o in on]} and "
              f"{[len(o['failed']) for o in off]}; commits {sorted({o['sha'] for o in on})} and {sorted({o['sha'] for o in off})}")
        table[plant] = dict(stabilized_on=sum(o["ok"] for o in on), stabilized_off=sum(o["ok"] for o in off), n=len(off),
                            ended=dict(on=[o["ended"] for o in on], off=[o["ended"] for o in off]))
        for which, runs in (("on", on), ("off", off)):
            for o in runs:
                if o["failed"]:
                    print(f"  {which}, {o['name']}: ended at {o['ended']:.3f} s; {o['failed'][0]}")
        print("| number | estimate on | estimate off | off minus on | floor | above the floor |")
        print("|---|---|---|---|---|---|")
        for key, (label, digits) in NUMBERS.items():
            a, b = ([o["numbers"][key] for o in runs if key in o["numbers"]] for runs in (on, off))
            table[plant][key] = dict(on=a, off=b)
            if len(a) == len(on) and len(b) == len(off) and a and b:
                difference, floor = float(np.mean(b) - np.mean(a)), max(max(a) - min(a), max(b) - min(b))
                table[plant][key] |= dict(difference=difference, floor=floor)
                rest = f"{difference:+.{digits + 1}f} | {floor:.{digits + 1}f} | {'yes' if abs(difference) > floor else 'no'}"
            else:
                rest = f"- | - | in {len(a)} of {len(on)} and {len(b)} of {len(off)} records"
            print(f"| {label} | {span(a, digits)} | {span(b, digits)} | {rest} |")
    if len(sys.argv) > 1:
        json.dump(table, open(sys.argv[1], "w"), indent=1)
