"""What the records of mixed.py show beside the numbers of use.py, from the first repeat of each of the four
conditions (the EKF alone estimates the length factor; the NMPC alone predicts with the true factor). Run in the
pendulum's repository:
    uv run --no-sync python <this file> <the folder given to mixed.py>
The same lines as describe.py of the study length-wrong-beta1-2027-01-01, from which this file was copied:
- each approach of the pendulum that falls back before it is first within 2 deg of the unstable equilibrium: when and
  how near; after it is first within 2 deg, each interval in which it is outside again, with the largest angle in it;
- where the EKF estimates the factor: its estimate s at the times read, the time from which it is within 5 % and
  within 1 % of the true factor for good, the time from which it no longer changes, and the time at which the
  pendulum is first within 20 deg of the unstable equilibrium, where the filter stops updating s;
- the arm's largest angle from its start between 2 s and the disturbance, and after the disturbance; the arm's largest
  speed, and the share of each of the first three seconds with the motor torque at a limit;
- IPOPT's Newton iterations for one OCP: the mean, the largest and the OCP that has it; every failed check, in the
  record's own words;
- for a condition whose record ends before 8 s: where the pendulum is nearest to the unstable equilibrium and its
  angular velocity there, the state and the estimation errors at the last sampling instant with an estimate, and the
  same for the other two repeats."""
import json
import os
import sys

import numpy as np
from scipy.signal import find_peaks

import config as c

PLANTS = {"length0.7": 0.7, "length1.3": 1.3}
SETS = {"the EKF alone": "lengthuse-beta1-ekfonly-", "the NMPC alone": "lengthuse-beta1-nmpconly-"}
TIMES = [.02, .05, .1, .2, .3, .5, 1, 2, 4, 4.99, 5.5, 7.99]
SHIFTS = ("0.0", "5.729577951308232e-05", "0.00011459155902616463")             # the three repeats, as make.py names them


def stop(r):
    """One line on a record that ends early: the nearest approach, and the last sampling instant with an estimate."""
    t, x, estimate = (np.array(r[key], dtype=float) for key in ("t", "x", "x_hat"))
    away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))
    near, last = int(away.argmin()), len(estimate) - 1
    error = np.rad2deg(estimate[last, :4] - x[last, :4])
    return (f"nearest to the unstable equilibrium {away[near]:.2f} deg at {t[near]:.3f} s, where the pendulum's angular "
            f"velocity is {np.rad2deg(x[near, 3]):.0f} deg/s; at {t[last]:.3f} s: the pendulum {away[last]:.1f} deg from the "
            f"unstable equilibrium with {np.rad2deg(x[last, 3]):.0f} deg/s, the arm {np.rad2deg(x[last, 0] - x[0, 0]):.0f} deg "
            f"from its start with {np.rad2deg(x[last, 2]):.0f} deg/s; estimation errors there: the two angles "
            f"{error[0]:.2f} and {error[1]:.2f} deg, the two angular velocities {error[2]:.0f} and {error[3]:.0f} deg/s; "
            "IPOPT's Newton iterations at the last four OCPs: " + " ".join(f"{n:.0f}" for n in r["solve_iterations"][-4:]))

if __name__ == "__main__":
    folder = os.path.join(sys.argv[1], "simulation")
    for plant, factor in PLANTS.items():
        for label, prefix in SETS.items():
            r = json.load(open(os.path.join(folder, f"{prefix}{plant}-alpha0-0.0.json")))
            t, x, u = (np.array(r[key], dtype=float) for key in ("t", "x", "u"))
            away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))
            first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
            falls, _ = find_peaks(-away[:first], prominence=40)
            print(f"\n=== the pendulum's length times {factor}, {label} ({r['name']}); ended at {t[-1]:.3f} s; failed checks "
                  f"{len(r['failed_checks'])}")
            for line in r["failed_checks"]:
                print(f"  failed check: {line}")
            print(f"  first within 2 deg: {f'{t[first]:.3f} s' if first < len(t) else 'never'}; approaches that fall back: "
                  + ("none" if not len(falls) else "; ".join(f"{t[i]:.3f} s, {away[i]:.1f} deg" for i in falls))
                  + f"; nearest to the unstable equilibrium: {away.min():.2f} deg at {t[int(away.argmin())]:.3f} s")
            outside = np.flatnonzero(away[first:] > 2) + first
            if len(outside):
                cut = np.flatnonzero(np.diff(outside) > 1)
                spans = zip(np.r_[outside[0], outside[cut + 1]], np.r_[outside[cut], outside[-1]])
                print("  outside 2 deg again after the first time within it: " + "; ".join(
                    f"{t[a]:.3f} to {t[b]:.3f} s, at most {away[a:b + 1].max():.2f} deg" for a, b in spans))
            if isinstance(r["length"], list):
                s = np.array(r["length"], dtype=float)
                changes = np.flatnonzero(np.diff(s) != 0)
                near = int(np.argmax(away <= 20)) if (away <= 20).any() else None
                read = [a for a in TIMES if round(a / c.DT) < len(s)]
                print("  s at " + ", ".join(f"{a:g}" for a in read) + " s: " + " ".join(f"{s[round(a / c.DT)]:.3f}" for a in read))
                for share in (0.05, 0.01):
                    off = np.flatnonzero(np.abs(s / factor - 1) > share)
                    print(f"  s is within {share:.0%} of the true factor for good from "
                          + (f"{t[off[-1] + 1]:.3f} s" if len(off) and off[-1] + 1 < len(s) else "the start" if not len(off)
                             else "no time"))
                print(f"  s no longer changes from {t[changes[-1] + 1]:.3f} s; the pendulum is first within 20 deg at "
                      + (f"{t[near]:.3f} s" if near is not None else "no time") + f"; s is {s.min():.3f} to {s.max():.3f} over "
                      f"the whole record, and {s[-1]:.4f} at its end, where the filter's own standard deviation of s is "
                      f"{r['length_std'][-1]:.4f}")
            if t[-1] >= 5:
                settled = (t >= 2) & (t < 5)
                print(f"  the arm's largest angle from its start between 2 s and the disturbance at 5 s: "
                      f"{np.rad2deg(np.abs(x[settled, 0] - x[0, 0]).max()):.1f} deg; after the disturbance: "
                      f"{np.rad2deg(np.abs(x[t >= 5, 0] - x[0, 0]).max()):.1f} deg")
            print(f"  the arm's furthest angle from its start {np.rad2deg(np.abs(x[:, 0] - x[0, 0]).max()):.0f} deg; its largest "
                  f"speed {np.abs(x[:, 2]).max():.1f} rad/s; share of each of the first three seconds with the torque at a "
                  "limit: " + " ".join(f"{np.mean(np.abs(u[(t[:-1] >= a) & (t[:-1] < a + 1)]) >= 0.999 * c.MAX_TORQUE):.2f}"
                                       for a in range(3) if (t[:-1] >= a).any()))
            at, iterations = np.array(r["solve_at"], dtype=float), np.array(r["solve_iterations"], dtype=float)
            worst = int(iterations.argmax())
            print(f"  IPOPT's Newton iterations for one OCP: mean {iterations.mean():.1f}, largest {iterations.max():.0f} at "
                  f"the OCP of t = {at[worst]:.3f} s; OCPs with more than 50: {int(np.sum(iterations > 50))} of {len(at)}; "
                  "the last five: " + " ".join(f"{n:.0f}" for n in iterations[-5:]))
            if t[-1] < r["config"]["duration"] - 1e-9:
                for shift in SHIFTS:
                    other = json.load(open(os.path.join(folder, f"{prefix}{plant}-alpha0-{shift}.json")))
                    print(f"  the repeat {other['name'].rsplit('-alpha0-')[1]}: ended at {other['t'][-1]:.3f} s; {stop(other)}")
