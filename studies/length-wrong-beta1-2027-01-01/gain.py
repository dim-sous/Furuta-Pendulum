"""The 12 closed-loop simulations of make.py (the pendulum's length 0.7 and 1.3 times the system model's) beside the 6
of the study length-mismatch-beta1-2027-01-01 with the right length: "Estimate length factor" on and off, the weight
of the terminal cost 1. Run in the pendulum's repository:
    uv run --no-sync python <this file> [<a json file to write the numbers to>]
The numbers of a record are read by compare.py of that study, so that they are the same numbers as there. Added here:
the error of the EKF's estimate s of the length factor at 8 s against the true factor, which each record's settings
give; and the RMS estimation error of the pendulum's angular velocity over the time that all six records of a length
cover, at most the first second, since a record that ends early has a shorter "first second". Each record is first
held to its settings: the pendulum's length of the simulated plant, the weight of the terminal cost, and "Estimate
length factor".
For each number of a length: its range over the three repeats with the estimate on and with it off; then the mean with
the estimate off minus the mean with it on, beside the floor, which is the larger of the two ranges. A difference is
marked only when it is above the floor."""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make                           # noqa: E402  this study's, before compare puts other studies' folders first
sys.path.insert(1, os.path.join(HERE, "..", "length-mismatch-beta1-2027-01-01"))
import compare                                                                     # noqa: E402
import config as c                                                                 # noqa: E402

assert make.__file__.startswith(HERE), make.__file__
LENGTHS = {0.7: "length0.7", 1.0: "none", 1.3: "length1.3"}                 # the factor on the length -> the plant's name
SETS = {"estimate on": {0.7: "lengthwrong-beta1-nmpc-", 1.0: "mismatch-beta1-nmpc-", 1.3: "lengthwrong-beta1-nmpc-"},
        "estimate off": {0.7: "lengthwrong-beta1-lengthoff-nmpc-", 1.0: "mismatch-beta1-lengthoff-nmpc-",
                         1.3: "lengthwrong-beta1-lengthoff-nmpc-"}}
NUMBERS = {"for_good": ("within 2 deg for good [s]", 3), "first": ("first within 2 deg [s]", 3),
           "arm_swing": ("arm's furthest angle [deg]", 0), "turns": ("arm at the end [turns]", 2),
           "falls": ("approaches that fall back", 0), "tap_swing": ("largest angle after the disturbance [deg]", 2),
           "tap_recovery": ("back within 2 deg after the disturbance [s]", 3),
           "speed_rms": ("RMS estimation error of the pendulum's angular velocity, first second [deg/s]", 1),
           "speed_rms_common": ("the same over the time that all six records cover [deg/s]", 1),
           "at_limit": ("share of the first 3 s with the motor torque at a limit", 2),
           "iterations": ("IPOPT's Newton iterations per OCP, mean", 1), "most": ("the largest", 0),
           "ended": ("the record ends at [s]", 3), "s_end": ("s at 8 s", 4),
           "s_error": ("s at 8 s minus the true factor", 4), "s_still": ("s no longer changes from [s]", 3)}


def paths(factor, label):
    """The three records of one length of the pendulum and one set, in the pendulum's repository."""
    return sorted(glob.glob(f"results/simulation/{SETS[label][factor]}{LENGTHS[factor]}-alpha0-*.json"))


def covered(factor):
    """The time that all six records of one length of the pendulum cover, at most the first second [s]."""
    return min(1.0, min(json.load(open(path))["t"][-1] for label in SETS for path in paths(factor, label)))


def one(path, factor, length):
    """The numbers of one record, after its settings are held to what the condition says."""
    settings = json.load(open(path))["config"]
    assert np.isclose(settings["l_pend"], c.PLANT["l_pend"] * factor, rtol=1e-12), (path, settings["l_pend"])
    assert settings["nmpc_terminal_weight"] == 1.0 and settings["ekf_length"] is length, path
    assert all(np.isclose(settings[key], c.PLANT[key], rtol=1e-12) for key in ("m_pend", "motor")), path
    o = compare.one(path)
    o["s_error"] = None if o["s_end"] is None else o["s_end"] - factor
    o["path"] = path
    return o


def speed_error(path, until):
    """The RMS estimation error of the pendulum's angular velocity over t < until [deg/s], as read.py has it for 1 s."""
    r = json.load(open(path))
    x_hat = np.array(r["x_hat"], dtype=float)
    t, x = (np.array(r[key], dtype=float)[:len(x_hat)] for key in ("t", "x"))
    return float(np.rad2deg(np.sqrt(np.mean((x_hat[t < until, 3] - x[t < until, 3])**2))))


if __name__ == "__main__":
    out, every = {}, []
    for factor in LENGTHS:
        runs = {label: [one(path, factor, label == "estimate on") for path in paths(factor, label)] for label in SETS}
        assert all(len(runs[label]) == 3 for label in SETS), {label: len(runs[label]) for label in SETS}
        first = covered(factor)
        for label in SETS:
            for o in runs[label]:
                o["speed_rms_common"] = speed_error(o["path"], first)
        every += [o for label in SETS for o in runs[label]]
        print(f"\n=== the pendulum's length times {factor}: stabilized "
              + "; ".join(f"{sum(o['ok'] for o in runs[label])} of {len(runs[label])} ({label})" for label in SETS)
              + f"; all six records cover {first:.3f} s of the first second")
        for label in SETS:
            for o in runs[label]:
                for line in o["failed"]:
                    print(f"  {label}, {o['name']}: ended at {o['ended']:.3f} s; {line}")
        print("| number | " + " | ".join(SETS) + " | off minus on (floor) |")
        print("|---|" + "---|" * (len(SETS) + 1))
        out[str(factor)] = dict(covered=first, stabilized={label: sum(o["ok"] for o in runs[label]) for label in SETS},
                                failed={label: [len(o["failed"]) for o in runs[label]] for label in SETS},
                                commits=sorted({o["sha"] + (" dirty" if o["dirty"] else "") for o in every}))
        for key, (name, digits) in NUMBERS.items():
            values = {label: [o[key] for o in runs[label]] for label in SETS}
            out[str(factor)][key] = values
            cells = [compare.span(values[label], digits) for label in SETS]
            on, off = values["estimate on"], values["estimate off"]
            if all(v is not None and not (isinstance(v, float) and np.isnan(v)) for v in on + off):
                difference, floor = float(np.mean(off) - np.mean(on)), max(max(on) - min(on), max(off) - min(off))
                out[str(factor)].setdefault("difference", {})[key] = dict(difference=difference, floor=floor)
                cells.append(f"{difference:+.{digits + 1}f} ({floor:.{digits + 1}f})" + (" above" if abs(difference) > floor else ""))
            else:
                cells.append("-")
            print(f"| {name} | " + " | ".join(cells) + " |")
    print(f"\nin the {len(every)} records: failed checks {sum(len(o['failed']) for o in every)}; commits "
          f"{sorted({o['sha'] + (' dirty' if o['dirty'] else '') for o in every})}; the largest residual of the energy "
          f"balance {max(abs(o['residual']) for o in every):.1e} J; the largest count of IPOPT's Newton iterations for one "
          f"OCP {max(o['most'] for o in every):.0f}")
    if len(sys.argv) > 1:
        json.dump(out, open(sys.argv[1], "w"), indent=1)
