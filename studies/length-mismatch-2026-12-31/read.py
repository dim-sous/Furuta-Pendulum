"""Read the records that make.py made and print what the study reports, one line per closed-loop simulation and one
per simulated plant. Run in the pendulum's repository:    uv run --no-sync python <this file>
The numbers are those of rob7.py (study rod-length-2026-12-23), so that they can be held beside the entries of
2026-12-23 in FINDINGS.md:
- stabilized: the state stays finite; the pendulum stays within 5 deg of the unstable equilibrium from 4 s to 5 s and
  from 7 s to 8 s, and within 90 deg from 5 s to 8 s;
- the factor on the pendulum's length, as the EKF estimates it, read at eleven times; its range over them;
- the RMS estimation error of the pendulum's angular velocity in the first second;
- the pendulum's largest angle from the unstable equilibrium after the disturbance (5 s to 8 s);
- the OCPs at which the solver did not converge, and every other failed check, as the record lists them."""
import glob
import json
import os

import numpy as np

import config as c

TIMES = [.05, .1, .2, .3, .5, 1, 2, 4, 4.99, 5.5, 7.99]


def read(path):
    r = json.load(open(path))
    t, x = np.array(r["t"], dtype=float), np.array(r["x"], dtype=float)
    n = len(r["u"])
    away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))          # deg from the unstable equilibrium

    def largest(a, b):
        part = away[(t >= a) & (t < b)]
        return float(part.max()) if len(part) else float("nan")

    ended = float(t[-1])
    finite = bool(np.isfinite(x).all()) and ended >= r["config"]["duration"] - 1e-9
    pre, tap, last = largest(4, 5), largest(5, 8), largest(7, 8)
    out = dict(name=r["name"], ended=ended, finite=finite, pre=pre, tap=tap, last=last,
               ok=bool(finite and pre < 5 and tap < 90 and last < 5), failed=r["failed_checks"],
               wall=r["provenance"]["duration_s"], sha=r["provenance"]["git_sha"], dirty=r["provenance"]["git_dirty"],
               numbers=r["numbers"])
    x_hat, first = np.array(r["x_hat"], dtype=float), t[:n] < 1
    out["speed_rms"] = float(np.rad2deg(np.sqrt(np.mean((x_hat[first, 3] - x[:n][first, 3])**2))))
    out |= dict(iterations=float(np.mean(r["solve_iterations"])), solve_ms=1e3 * float(np.mean(r["solve_time"])))
    if not isinstance(r["length"], list):                   # "Estimate length factor" off (make_off.py): no s
        return out
    s = np.array(r["length"], dtype=float)
    at = {a: float(s[round(a / c.DT)]) for a in TIMES if round(a / c.DT) < len(s)}
    out |= dict(s_at=at, s_low=min(at.values()), s_high=max(at.values()), s_end=at.get(7.99, float("nan")),
                s_std_end=float(np.array(r["length_std"], dtype=float)[-1]))
    return out


def span(values, digits):
    low, high = min(values), max(values)
    return f"{low:.{digits}f}" if round(low, digits) == round(high, digits) else f"{low:.{digits}f} to {high:.{digits}f}"


if __name__ == "__main__":
    groups = {}
    for path in sorted(glob.glob("results/simulation/mismatch-nmpc-*-alpha0-*.json")):
        name = os.path.basename(path)[:-5]
        groups.setdefault(name.split("-alpha0-")[0], []).append(read(path))
    print("| closed-loop simulation | ended [s] | stabilized | s low | s high | s at 8 s | its std | speed error, 1st s [deg/s] | "
          "from the unstable equilibrium: 4-5 s / after the disturbance / 7-8 s [deg] | failed checks | iterations per OCP | wall [s] | commit |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for plant, runs in groups.items():
        for o in runs:
            print(f"| {o['name']} | {o['ended']:.3f} | {'yes' if o['ok'] else 'no'} | {o['s_low']:.3f} | {o['s_high']:.3f} | "
                  f"{o['s_end']:.4f} | {o['s_std_end']:.4f} | {o['speed_rms']:.1f} | {o['pre']:.2f} / {o['tap']:.2f} / {o['last']:.2f} | "
                  f"{len(o['failed'])} | {o['iterations']:.1f} | {o['wall']:.0f} | {o['sha']}{' dirty' if o['dirty'] else ''} |")
    print()
    print("| simulated plant | stabilized | s, range at the times read | s at 8 s | speed error, 1st s [deg/s] | after the disturbance [deg] | failed checks |")
    print("|---|---|---|---|---|---|---|")
    for plant, runs in groups.items():
        print(f"| {plant.removeprefix('mismatch-nmpc-')} | {sum(o['ok'] for o in runs)} of {len(runs)} | "
              f"{min(o['s_low'] for o in runs):.2f} to {max(o['s_high'] for o in runs):.2f} | {span([o['s_end'] for o in runs], 3)} | "
              f"{span([o['speed_rms'] for o in runs], 1)} | {span([o['tap'] for o in runs], 1)} | "
              f"{', '.join(str(len(o['failed'])) for o in runs)} |")
    print()
    for plant, runs in groups.items():
        for o in runs:
            if o["failed"]:
                print(f"{o['name']}: {len(o['failed'])} failed checks; the first: {o['failed'][0]}")
    print()
    print("s at the times read [s]:", TIMES)
    for plant, runs in groups.items():
        for o in runs:
            print(f"{o['name']}: " + " ".join(f"{v:.3f}" for v in o["s_at"].values()))
