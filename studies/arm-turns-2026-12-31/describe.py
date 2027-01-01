"""What the records of this study show beside the numbers of table.py, from the first repeat of each condition. Run in
the pendulum's repository:
    uv run --no-sync python <this file> <the folder outside the repository that make.py wrote to>
- each time the pendulum comes towards the unstable equilibrium and falls back before it is first within 2 deg (a
  local minimum of its angle from the unstable equilibrium that stands out by 40 deg): when, how near, the angular
  velocities of the pendulum and of the arm and the motor torque at that instant, and how far back it goes between
  two of them;
- for each second: the arm's mean angular velocity, the share of the second with the motor torque at one of its
  limits, and the share with it at the negative limit;
- the EKF's estimate against the true state: the largest and the RMS error of each state over the simulation;
- IPOPT's Newton iterations per OCP: the mean and the largest; the failed checks;
- for the simulation with no parameter off: the energy that the friction of each joint takes until the pendulum is
  first within 2 deg, from the friction law of the plant and the recorded angular velocities;
- the simulation of 30 s: the same list of approaches, in short."""
import json
import os
import sys

import numpy as np
from scipy.signal import find_peaks

import config as c
import model

OUT = sys.argv[1]
RECORDS = {
    "both joints times 1.0": "results/simulation/mismatch-lengthoff-nmpc-none-alpha0-0.0.json",
    **{f"both joints times {f}": f"results/simulation/armturns-friction{f}-alpha0-0.0.json" for f in (1.05, 1.1, 1.15, 1.2, 1.25)},
    "both joints times 1.3": "results/simulation/mismatch-lengthoff-nmpc-friction1.3-alpha0-0.0.json",
    "arm alone times 1.3": "results/simulation/armturns-armonly1.3-alpha0-0.0.json",
    "pendulum alone times 1.3": "results/simulation/armturns-pendonly1.3-alpha0-0.0.json",
    "both joints times 1.3, model of the NMPC and of the EKF too": os.path.join(OUT, "simulation/armturns-matched1.3-alpha0-0.0.json"),
    "both joints times 1.3, model of the NMPC alone too": os.path.join(OUT, "simulation/armturns-nmpcmodel1.3-alpha0-0.0.json"),
    "both joints times 1.3, model of the EKF alone too": os.path.join(OUT, "simulation/armturns-ekfmodel1.3-alpha0-0.0.json"),
    "both joints times 1.1, for 30 s": "results/simulation/armturns-friction1.1-30s.json",
}


def load(path):
    r = json.load(open(path))
    return r, np.array(r["t"], dtype=float), np.array(r["x"], dtype=float), np.array(r["u"], dtype=float)


def approaches(t, x):
    """The indices at which the pendulum is nearest the unstable equilibrium before it falls back, the index at which
    it is first within 2 deg (the length of the record if never), and its angle from the unstable equilibrium [deg]."""
    away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))
    first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
    falls, _ = find_peaks(-away[:first], prominence=40)
    return falls, first, away


if __name__ == "__main__":
    for label, path in RECORDS.items():
        r, t, x, u = load(path)
        falls, first, away = approaches(t, x)
        seconds = range(int(round(t[-1])))
        e = np.array(r["x_hat"], dtype=float) - x[:len(r["x_hat"])]
        e[:, :2] = np.rad2deg(e[:, :2])
        iterations = np.array(r["solve_iterations"], dtype=float)
        print(f"\n=== {label} ({os.path.basename(path)})")
        print(f"first within 2 deg: {f'{t[first]:.3f} s' if first < len(t) else 'never'}; the arm at the end: "
              f"{np.rad2deg(x[-1, 0] - x[0, 0]) / 360:+.2f} turns; approaches that fall back: {len(falls)}")
        if len(falls):
            nearest, gaps = away[falls], np.diff(t[falls])
            print(f"  nearest angle to the unstable equilibrium: {nearest.min():.1f} to {nearest.max():.1f} deg"
                  + (f"; time between two approaches: {gaps.min():.3f} to {gaps.max():.3f} s, mean {gaps.mean():.3f} s" if len(gaps) else ""))
            print(f"  there: the pendulum's angular velocity within {np.abs(x[falls, 3]).max():.2f} rad/s of zero; the arm's "
                  f"{x[falls, 2].min():+.1f} to {x[falls, 2].max():+.1f} rad/s; the motor torque "
                  f"{1e3 * u[np.minimum(falls, len(u) - 1)].min():+.1f} to {1e3 * u[np.minimum(falls, len(u) - 1)].max():+.1f} mN m")
            if len(falls) > 1:
                back = [away[i:j].max() for i, j in zip(falls[:-1], falls[1:])]
                print(f"  between two approaches the pendulum goes back to {min(back):.0f} to {max(back):.0f} deg from the "
                      f"unstable equilibrium")
            if len(falls) <= 16:
                print("  each: " + "; ".join(f"{t[i]:.3f} s, {away[i]:.1f} deg" for i in falls))
        if len(seconds) <= 8:
            at = lambda a, values: values[(t[:len(values)] >= a) & (t[:len(values)] < a + 1)]          # noqa: E731
            print("  the arm's mean angular velocity in each second [rad/s]: " + " ".join(f"{at(a, x[:, 2]).mean():+6.1f}" for a in seconds))
            print("  share of each second with the torque at a limit:        " + " ".join(f"{np.mean(np.abs(at(a, u)) >= 0.999 * c.MAX_TORQUE):6.2f}" for a in seconds))
            print("  share of each second with the torque at the negative limit: " + " ".join(f"{np.mean(at(a, u) <= -0.999 * c.MAX_TORQUE):6.2f}" for a in seconds))
        else:
            late = t[:-1] >= 1
            print(f"  from 1 s on: the arm's mean angular velocity {x[:-1, 2][late].mean():+.1f} rad/s; the torque at a limit in "
                  f"{np.mean(np.abs(u[late]) >= 0.999 * c.MAX_TORQUE):.2f} of the time; nearest angle of all {away[t >= 1].min():.1f} deg")
        print(f"  the EKF's estimate against the true state, largest (RMS): arm's angle {np.abs(e[:, 0]).max():.2f} ({np.sqrt(np.mean(e[:, 0] ** 2)):.3f}) deg; "
              f"pendulum's angle {np.abs(e[:, 1]).max():.2f} ({np.sqrt(np.mean(e[:, 1] ** 2)):.3f}) deg; arm's angular velocity "
              f"{np.abs(e[:, 2]).max():.2f} ({np.sqrt(np.mean(e[:, 2] ** 2)):.3f}) rad/s; pendulum's {np.abs(e[:, 3]).max():.2f} "
              f"({np.sqrt(np.mean(e[:, 3] ** 2)):.3f}) rad/s; the arm's largest speed {np.abs(x[:, 2]).max():.1f} rad/s")
        print(f"  IPOPT's Newton iterations per OCP: mean {iterations.mean():.1f}, largest {iterations.max():.0f}; "
              f"failed checks: {len(r['failed_checks'])}; ended at {t[-1]:.3f} s")
    r, t, x, u = load(RECORDS["both joints times 1.0"])
    _, first, _ = approaches(t, x)
    loss = {}
    for joint, law, w in (("arm", c.FRICTION_ARM, x[:first, 2]), ("pendulum", c.FRICTION_PEND, x[:first, 3])):
        torque = np.array([float(model.friction(wi, law["viscous"], law["coulomb"], law["breakaway"], law["w_breakaway"])) for wi in w])
        loss[joint] = float(np.trapezoid(torque * w, t[:first]))
    work = float(np.trapezoid(u[:first] * x[:first, 2], t[:first]))
    print(f"\nno parameter off, until the pendulum is first within 2 deg ({t[first]:.3f} s): the motor's work {work:.4f} J; the friction "
          f"takes {loss['arm']:.4f} J in the arm's joint and {loss['pendulum']:.4f} J in the pendulum's "
          f"({loss['arm'] / (loss['arm'] + loss['pendulum']):.0%} in the arm's); the arm's largest speed {np.abs(x[:first, 2]).max():.1f} rad/s")
