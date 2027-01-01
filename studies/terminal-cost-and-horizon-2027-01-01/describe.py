"""What the records of this study show beside the numbers of table.py, from the first repeat of each condition. Run in
the pendulum's repository:
    uv run --no-sync python <this file>
- each time the pendulum comes towards the unstable equilibrium and falls back before it is first within 2 deg: when
  and how near; after it is first within 2 deg, each interval in which it is outside again, with the largest angle in
  it; the arm's largest speed; the share of each of the first three seconds with the motor torque at a limit;
- IPOPT's Newton iterations for one OCP: the mean, the largest and the OCP that has it, and the last five OCPs of a
  record that ends early, with the failed checks in the record's own words;
- with the horizon of 1 s: the true state at 0.200 s for each friction, to see how far apart the closed loops are just
  before the solver stops with two of them;
- IPOPT's Newton iterations at each OCP from 0.200 s to 0.260 s, for every condition."""
import json

import numpy as np
from scipy.signal import find_peaks

import config as c
import table


def load(name):
    r = json.load(open(f"results/simulation/{name}-alpha0-0.0.json"))
    return r, np.array(r["t"], dtype=float), np.array(r["x"], dtype=float), np.array(r["u"], dtype=float)


if __name__ == "__main__":
    for label, (beta, horizon, named) in table.SETS.items():
        for factor in table.FACTORS:
            r, t, x, u = load(named(factor))
            away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))
            first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
            falls, _ = find_peaks(-away[:first], prominence=40)
            at, iterations = np.array(r["solve_at"], dtype=float), np.array(r["solve_iterations"], dtype=float)
            print(f"\n=== {label}; friction times {factor} ({r['name']}); ended at {t[-1]:.3f} s")
            print(f"  first within 2 deg: {f'{t[first]:.3f} s' if first < len(t) else 'never'}; approaches that fall back: "
                  + ("none" if not len(falls) else "; ".join(f"{t[i]:.3f} s, {away[i]:.1f} deg" for i in falls[:6])
                     + (" ..." if len(falls) > 6 else "")))
            outside = np.flatnonzero(away[first:] > 2) + first
            if len(outside):
                cut = np.flatnonzero(np.diff(outside) > 1)
                spans = zip(np.r_[outside[0], outside[cut + 1]], np.r_[outside[cut], outside[-1]])
                print("  outside 2 deg again after the first time within it: " + "; ".join(
                    f"{t[a]:.3f} to {t[b]:.3f} s, at most {away[a:b + 1].max():.2f} deg" for a, b in spans))
            print(f"  the pendulum's nearest angle to the unstable equilibrium in the record: {away.min():.1f} deg, at "
                  f"{t[int(away.argmin())]:.3f} s; the arm's largest speed {np.abs(x[:, 2]).max():.1f} rad/s; the arm at the "
                  f"end {np.rad2deg(x[-1, 0] - x[0, 0]):+.0f} deg")
            seconds = range(min(3, int(np.ceil(t[-1]))))
            print("  share of each of the first seconds with the torque at a limit: " + " ".join(
                f"{np.mean(np.abs(u[(t[:-1] >= a) & (t[:-1] < a + 1)]) >= 0.999 * c.MAX_TORQUE):.2f}" for a in seconds))
            worst = int(iterations.argmax())
            print(f"  IPOPT's Newton iterations for one OCP: mean {iterations.mean():.1f}, largest {iterations.max():.0f} at "
                  f"the OCP of t = {at[worst]:.3f} s; OCPs with more than 50: {int(np.sum(iterations > 50))} of {len(at)}")
            if r["failed_checks"]:
                print("  the last five OCPs: " + "; ".join(f"t = {a:.3f} s, {n:.0f} iterations" for a, n in
                                                           zip(at[-5:], iterations[-5:])))
                for line in r["failed_checks"]:
                    print(f"  failed check: {line}")
    print("\nthe true state at 0.200 s with the horizon of 1 s (angle of the arm [deg], angle of the pendulum from the "
          "stable equilibrium [deg], their angular velocities [rad/s]), and the motor torque over the 0.2 s:")
    for factor in table.FACTORS:
        r, t, x, u = load(table.SETS["terminal weight 0, horizon 1 s"][2](factor))
        k = int(np.argmin(np.abs(t - 0.2)))
        print(f"  friction times {factor}: {np.rad2deg(x[k, 0]):+7.2f}  {np.rad2deg(x[k, 1]):+7.2f}  {x[k, 2]:+6.2f}  "
              f"{x[k, 3]:+6.2f}; torque at the negative limit in {np.mean(u[:k] <= -0.999 * c.MAX_TORQUE):.2f} of it, at the "
              f"positive in {np.mean(u[:k] >= 0.999 * c.MAX_TORQUE):.2f}")
    instants = [round(0.2 + 0.005 * k, 3) for k in range(13)]
    print("\nIPOPT's Newton iterations at the OCPs from 0.200 s to 0.260 s (a dash: the simulation has ended):")
    print("  " + " " * 46 + " ".join(f"{a:5.3f}" for a in instants))
    for label, (beta, horizon, named) in table.SETS.items():
        for factor in table.FACTORS:
            r, t, x, u = load(named(factor))
            at = {round(a, 3): n for a, n in zip(r["solve_at"], r["solve_iterations"])}
            print(f"  {label + ', friction times ' + str(factor):46s}" + " ".join(
                f"{at[a]:5.0f}" if a in at else "    -" for a in instants))
