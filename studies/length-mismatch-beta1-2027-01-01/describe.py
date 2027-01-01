"""What the records of make.py show beside the numbers of compare.py, from the first repeat of each of the 14
conditions (beta = 1). Run in the pendulum's repository:
    uv run --no-sync python <this file>
- each approach of the pendulum that falls back before it is first within 2 deg of the unstable equilibrium: when and
  how near; after it is first within 2 deg, each interval in which it is outside again, with the largest angle in it;
- with "Estimate length factor" on: the EKF's estimate s of the factor on the pendulum's length at the times read, the
  time from which it no longer changes, and the time at which the pendulum is first within 20 deg of the unstable
  equilibrium, where the filter stops updating s;
- the arm's largest angle from its start between 2 s and the disturbance, and after the disturbance; the arm's largest
  speed, and the share of each of the first three seconds with the motor torque at a limit;
- IPOPT's Newton iterations for one OCP: the mean, the largest and the OCP that has it."""
import json

import numpy as np
from scipy.signal import find_peaks

import config as c

PLANTS = ["none", "motor0.7", "motor1.3", "mass0.7", "mass1.3", "friction0.7", "friction1.3"]
SETS = {"estimate on": "mismatch-beta1-nmpc-", "estimate off": "mismatch-beta1-lengthoff-nmpc-"}
TIMES = [.05, .1, .2, .3, .5, 1, 2, 4, 4.99, 5.5, 7.99]

if __name__ == "__main__":
    for plant in PLANTS:
        for label, prefix in SETS.items():
            r = json.load(open(f"results/simulation/{prefix}{plant}-alpha0-0.0.json"))
            t, x, u = (np.array(r[key], dtype=float) for key in ("t", "x", "u"))
            away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))
            first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
            falls, _ = find_peaks(-away[:first], prominence=40)
            print(f"\n=== {plant}, {label} ({r['name']}); ended at {t[-1]:.3f} s; failed checks {len(r['failed_checks'])}")
            print(f"  first within 2 deg: {f'{t[first]:.3f} s' if first < len(t) else 'never'}; approaches that fall back: "
                  + ("none" if not len(falls) else "; ".join(f"{t[i]:.3f} s, {away[i]:.1f} deg" for i in falls)))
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
                print("  s at " + ", ".join(f"{a:g}" for a in TIMES) + " s: " + " ".join(f"{s[round(a / c.DT)]:.3f}" for a in TIMES))
                print(f"  s no longer changes from {t[changes[-1] + 1]:.3f} s; the pendulum is first within 20 deg at "
                      + (f"{t[near]:.3f} s" if near is not None else "no time") + f"; s is {s.min():.3f} to {s.max():.3f} over "
                      "the whole record")
            settled = (t >= 2) & (t < 5)
            print(f"  the arm's largest angle from its start between 2 s and the disturbance at 5 s: "
                  f"{np.rad2deg(np.abs(x[settled, 0] - x[0, 0]).max()):.1f} deg; after the disturbance: "
                  f"{np.rad2deg(np.abs(x[t >= 5, 0] - x[0, 0]).max()):.1f} deg")
            print(f"  the arm's largest speed {np.abs(x[:, 2]).max():.1f} rad/s; share of each of the first three seconds with "
                  "the torque at a limit: " + " ".join(
                      f"{np.mean(np.abs(u[(t[:-1] >= a) & (t[:-1] < a + 1)]) >= 0.999 * c.MAX_TORQUE):.2f}" for a in range(3)))
            at, iterations = np.array(r["solve_at"], dtype=float), np.array(r["solve_iterations"], dtype=float)
            worst = int(iterations.argmax())
            print(f"  IPOPT's Newton iterations for one OCP: mean {iterations.mean():.1f}, largest {iterations.max():.0f} at "
                  f"the OCP of t = {at[worst]:.3f} s; OCPs with more than 50: {int(np.sum(iterations > 50))} of {len(at)}")
