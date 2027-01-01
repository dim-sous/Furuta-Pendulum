"""Hold the 42 closed-loop simulations of make.py (the weight of the terminal cost beta = 1) beside the 42 of the study
length-mismatch-2026-12-31 (beta = 0), plant by plant: "Estimate length factor" on and off under each beta. Run in the
pendulum's repository:
    uv run --no-sync python <this file> [<a json file to write the numbers to>]
The numbers of a record are read by the two studies before this one, so that they are the same numbers: read.py of
length-mismatch-2026-12-31 (stabilized or not, the EKF's estimate s of the factor on the pendulum's length, the RMS
estimation error of the pendulum's angular velocity in the first second) and table.py of
terminal-cost-and-horizon-2027-01-01 (the approaches that fall back, the arm at the end in turns, the share of the
first 3 s with the motor torque at a limit, IPOPT's iterations). Added here: the time from which s no longer changes.
For each number of a plant: its range over the three repeats in each of the four sets; then, under each beta, the mean
with the estimate off minus the mean with it on, beside the floor, which is the larger of the two ranges. A difference
is marked only when it is above the floor.
Last, the control: the six records of make.py whose settings are those of a record made for the study
terminal-cost-and-horizon-2027-01-01 are held against it, state by state."""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "length-mismatch-2026-12-31"),
                os.path.join(HERE, "..", "terminal-cost-and-horizon-2027-01-01")]
import read                                                                        # noqa: E402
import table                                                                       # noqa: E402

PLANTS = ["none", "motor0.7", "motor1.3", "mass0.7", "mass1.3", "friction0.7", "friction1.3"]
SETS = {  # the label -> (the prefix of its records, beta, "Estimate length factor")
    "beta = 0, estimate on": ("mismatch-nmpc-", 0.0, True),
    "beta = 0, estimate off": ("mismatch-lengthoff-nmpc-", 0.0, False),
    "beta = 1, estimate on": ("mismatch-beta1-nmpc-", 1.0, True),
    "beta = 1, estimate off": ("mismatch-beta1-lengthoff-nmpc-", 1.0, False),
}
NUMBERS = {"for_good": ("within 2 deg for good [s]", 3), "first": ("first within 2 deg [s]", 3),
           "arm_swing": ("arm's furthest angle [deg]", 0), "turns": ("arm at the end [turns]", 2),
           "falls": ("approaches that fall back", 0), "tap_swing": ("largest angle after the disturbance [deg]", 2),
           "tap_recovery": ("back within 2 deg after the disturbance [s]", 3),
           "speed_rms": ("RMS estimation error of the pendulum's angular velocity, first second [deg/s]", 1),
           "at_limit": ("share of the first 3 s with the motor torque at a limit", 2),
           "iterations": ("IPOPT's Newton iterations per OCP, mean", 1), "most": ("the largest", 0),
           "s_end": ("s at 8 s", 4), "s_low": ("s, lowest at the times read", 3),
           "s_high": ("s, highest at the times read", 3), "s_still": ("s no longer changes from [s]", 3)}
CONTROLS = {"mismatch-beta1-lengthoff-nmpc-none": "armturns-terminal1-friction1.0",
            "mismatch-beta1-lengthoff-nmpc-friction1.3": "armturns-terminal1-friction1.3"}


def one(path):
    """The numbers of one record, of both readers, and the time from which s no longer changes (None: it changes in
    the last second of the record, or there is no s)."""
    a, b = read.read(path), table.read(path)
    assert a["ok"] == b["ok"], path                                   # the two readers agree on "stabilized"
    o = {key: b[key] for key in ("name", "ok", "ended", "failed", "first", "for_good", "arm_swing", "turns", "falls",
                                 "tap_swing", "at_limit", "iterations", "most", "sha", "dirty", "beta", "horizon",
                                 "length", "residual")}
    o |= dict(speed_rms=a["speed_rms"], tap_recovery=a["numbers"].get("tap_recovery"), s_end=a.get("s_end"),
              s_low=a.get("s_low"), s_high=a.get("s_high"), s_std=a.get("s_std_end"), s_still=None)
    r = json.load(open(path))
    if isinstance(r["length"], list):
        s, t = np.array(r["length"], dtype=float), np.array(r["t"], dtype=float)
        changes = np.flatnonzero(np.diff(s) != 0)
        last = float(t[changes[-1] + 1]) if len(changes) else 0.0
        o["s_still"] = last if last < o["ended"] - 1 else None
    return o


def span(values, digits):
    values = [v for v in values if v is not None and not (isinstance(v, float) and np.isnan(v))]
    if not values:
        return "-"
    low, high = min(values), max(values)
    return f"{low:.{digits}f}" if round(low, digits) == round(high, digits) else f"{low:.{digits}f} to {high:.{digits}f}"


if __name__ == "__main__":
    out, every = {}, []
    for plant in PLANTS:
        runs = {label: [one(path) for path in sorted(glob.glob(f"results/simulation/{prefix}{plant}-alpha0-*.json"))]
                for label, (prefix, _, _) in SETS.items()}
        for label, (_, beta, length) in SETS.items():
            for o in runs[label]:
                assert (o["beta"], o["length"], o["horizon"]) == (beta, length, 0.5), o["name"]
        every += [o for label in SETS for o in runs[label]]
        print(f"\n=== {plant}: stabilized " + "; ".join(f"{sum(o['ok'] for o in runs[label])} of {len(runs[label])} ({label})"
                                                         for label in SETS))
        for label in SETS:
            for o in runs[label]:
                for line in o["failed"]:
                    print(f"  {label}, {o['name']}: ended at {o['ended']:.3f} s; {line}")
        print("| number | " + " | ".join(SETS) + " | beta = 0: off minus on (floor) | beta = 1: off minus on (floor) |")
        print("|---|" + "---|" * (len(SETS) + 2))
        out[plant] = dict(stabilized={label: sum(o["ok"] for o in runs[label]) for label in SETS},
                          n={label: len(runs[label]) for label in SETS},
                          ended={label: [o["ended"] for o in runs[label]] for label in SETS},
                          failed={label: [len(o["failed"]) for o in runs[label]] for label in SETS},
                          commits={label: sorted({o["sha"] + (" dirty" if o["dirty"] else "") for o in runs[label]})
                                   for label in SETS})
        for key, (name, digits) in NUMBERS.items():
            cells, values = [], {}
            for label in SETS:
                values[label] = [o[key] for o in runs[label]]
                cells.append(span(values[label], digits))
            out[plant][key] = values
            for beta in ("beta = 0", "beta = 1"):
                on, off = values[f"{beta}, estimate on"], values[f"{beta}, estimate off"]
                whole = [v for v in on + off if v is not None and not (isinstance(v, float) and np.isnan(v))]
                if len(whole) == len(on) + len(off) and on and off:
                    difference, floor = float(np.mean(off) - np.mean(on)), max(max(on) - min(on), max(off) - min(off))
                    out[plant].setdefault("difference", {}).setdefault(key, {})[beta] = dict(difference=difference, floor=floor)
                    cells.append(f"{difference:+.{digits + 1}f} ({floor:.{digits + 1}f})"
                                 + (" above" if abs(difference) > floor else ""))
                else:
                    cells.append("-")
            print(f"| {name} | " + " | ".join(cells) + " |")
    print(f"\nin the {len(every)} records: failed checks {sum(len(o['failed']) for o in every)}; commits "
          f"{sorted({o['sha'] + (' dirty' if o['dirty'] else '') for o in every})}")
    mine = [o for o in every if o["beta"] == 1.0]
    print(f"in the {len(mine)} records with beta = 1: failed checks {sum(len(o['failed']) for o in mine)}; commits "
          f"{sorted({o['sha'] + (' dirty' if o['dirty'] else '') for o in mine})}; the largest residual of the energy "
          f"balance {max(abs(o['residual']) for o in mine):.1e} J; the largest count of IPOPT's Newton iterations for one "
          f"OCP {max(o['most'] for o in mine):.0f}")
    print("\nthe control, a record made twice from the same settings:")
    for mine, theirs in CONTROLS.items():
        for path in sorted(glob.glob(f"results/simulation/{mine}-alpha0-*.json")):
            a, b = json.load(open(path)), json.load(open(path.replace(mine, theirs)))
            same = all(np.array_equal(np.array(a[key], dtype=float), np.array(b[key], dtype=float))
                       for key in ("t", "x", "u", "x_hat"))
            print(f"  {a['name']} against {b['name']}: states, inputs and estimates "
                  + ("equal, bit for bit" if same else "NOT equal"))
    if len(sys.argv) > 1:
        json.dump(out, open(sys.argv[1], "w"), indent=1)
