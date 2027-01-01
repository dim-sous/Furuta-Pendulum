"""Read the records of this study and print its numbers, one line per closed-loop simulation and one per condition.
Run in the pendulum's repository:
    uv run --no-sync python <this file> <the folder outside the repository that make.py wrote to> [<a json to write>]
For each record:
- stabilized, as in the study length-mismatch-2026-12-31: the state stays finite; the pendulum stays within 5 deg of
  the unstable equilibrium from 4 s to 5 s and from 7 s to 8 s, and within 90 deg from 5 s to 8 s;
- the record's own numbers (bench.py): the time at which the pendulum is first within 2 deg of the unstable
  equilibrium, the time from which it stays there, the arm's furthest angle from its start, the pendulum's largest
  angle after the disturbance;
- where the arm is at the end, in whole turns from its start;
- how often the pendulum comes towards the unstable equilibrium and falls back before it is first within 2 deg: the
  local minima of its angle from the unstable equilibrium that stand out by 40 deg;
- the share of the first 3 s in which the motor torque is at its limit; the arm's largest angular velocity."""
import glob
import json
import os
import sys

import numpy as np
from scipy.signal import find_peaks

import config as c

OUT = sys.argv[1]
CONDITIONS = {  # the label -> (the factor on the friction of the plant's arm joint, of its pendulum joint, on the
    # friction in the NMPC's system model, in the EKF's, the records)
    "both joints times 1.0": (1.0, 1.0, 1.0, 1.0, "results/simulation/mismatch-lengthoff-nmpc-none-alpha0-*.json"),
    **{f"both joints times {f}": (f, f, 1.0, 1.0, f"results/simulation/armturns-friction{f}-alpha0-*.json")
       for f in (1.05, 1.1, 1.15, 1.2, 1.25)},
    "both joints times 1.3": (1.3, 1.3, 1.0, 1.0, "results/simulation/mismatch-lengthoff-nmpc-friction1.3-alpha0-*.json"),
    "arm alone times 1.3": (1.3, 1.0, 1.0, 1.0, "results/simulation/armturns-armonly1.3-alpha0-*.json"),
    "pendulum alone times 1.3": (1.0, 1.3, 1.0, 1.0, "results/simulation/armturns-pendonly1.3-alpha0-*.json"),
    "both joints times 1.3, and the system model of the NMPC and of the EKF too":
        (1.3, 1.3, 1.3, 1.3, os.path.join(OUT, "simulation/armturns-matched1.3-alpha0-*.json")),
    "both joints times 1.3, and the system model of the NMPC alone too":
        (1.3, 1.3, 1.3, 1.0, os.path.join(OUT, "simulation/armturns-nmpcmodel1.3-alpha0-*.json")),
    "both joints times 1.3, and the system model of the EKF alone too":
        (1.3, 1.3, 1.0, 1.3, os.path.join(OUT, "simulation/armturns-ekfmodel1.3-alpha0-*.json")),
}
CONTROLS = {  # a record made the second way -> the record that it must equal
    "armturns-control1.3-alpha0-0.0": "results/simulation/mismatch-lengthoff-nmpc-friction1.3-alpha0-0.0.json",
    "armturns-splitcontrol1.3-alpha0-0.0": os.path.join(OUT, "simulation/armturns-matched1.3-alpha0-0.0.json"),
}


def read(path):
    r = json.load(open(path))
    t, x, u = np.array(r["t"], dtype=float), np.array(r["x"], dtype=float), np.array(r["u"], dtype=float)
    away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))          # deg from the unstable equilibrium

    def largest(a, b):
        part = away[(t >= a) & (t < b)]
        return float(part.max()) if len(part) else float("nan")

    finite = bool(np.isfinite(x).all()) and float(t[-1]) >= r["config"]["duration"] - 1e-9
    first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
    falls, _ = find_peaks(-away[:first], prominence=40)
    n = min(len(u), round(3 / c.DT))
    arm = np.rad2deg(x[:, 0] - x[0, 0])
    return dict(name=r["name"], ended=float(t[-1]), failed=[str(f) for f in r["failed_checks"]],
                ok=bool(finite and largest(4, 5) < 5 and largest(5, 8) < 90 and largest(7, 8) < 5),
                first=r["numbers"].get("first_upright"), for_good=r["numbers"].get("upright_for_good"),
                arm_swing=r["numbers"]["arm_swing"], tap_swing=r["numbers"].get("tap_swing"),
                turns=float(arm[-1] / 360), falls=int(len(falls)),
                at_limit=float(np.mean(np.abs(u[:n]) >= 0.999 * c.MAX_TORQUE)),
                arm_speed=float(np.max(np.abs(x[:, 2]))), sha=r["provenance"]["git_sha"],
                residual=float(r["numbers"]["residual"]),
                dirty=r["provenance"]["git_dirty"], x=x, t=t)


def span(values, digits, unit=""):
    values = [v for v in values if v is not None]
    if not values:
        return "never"
    low, high = min(values), max(values)
    return (f"{low:.{digits}f}" if round(low, digits) == round(high, digits) else f"{low:.{digits}f} to {high:.{digits}f}") + unit


if __name__ == "__main__":
    table, every = {}, []
    print("| closed-loop simulation | stabilized | first within 2 deg [s] | within 2 deg for good [s] | arm's furthest angle [deg] | "
          "arm at the end [turns] | falls back | torque at its limit, first 3 s | arm's largest speed [rad/s] | "
          "after the disturbance [deg] | failed checks | commit |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for label, (arm, pend, nmpc, ekf, pattern) in CONDITIONS.items():
        runs = [read(path) for path in sorted(glob.glob(pattern))]
        every += runs
        for o in runs:
            show = lambda v, d: "never" if v is None else f"{v:.{d}f}"                                    # noqa: E731
            print(f"| {o['name']} | {'yes' if o['ok'] else 'no'} | {show(o['first'], 3)} | {show(o['for_good'], 3)} | "
                  f"{o['arm_swing']:.0f} | {o['turns']:+.2f} | {o['falls']} | {o['at_limit']:.2f} | {o['arm_speed']:.1f} | "
                  f"{show(o['tap_swing'], 2)} | {len(o['failed'])} | {o['sha']}{' dirty' if o['dirty'] else ''} |")
        table[label] = dict(arm=arm, pend=pend, nmpc=nmpc, ekf=ekf, n=len(runs), stabilized=sum(o["ok"] for o in runs),
                            **{key: [o[key] for o in runs] for key in
                               ("first", "for_good", "arm_swing", "turns", "falls", "at_limit", "arm_speed", "tap_swing", "ended")})
    print()
    print("| condition: the friction of the simulated plant | stabilized | first within 2 deg [s] | within 2 deg for good [s] | "
          "arm's furthest angle [deg] | arm at the end [turns] | falls back | torque at its limit, first 3 s |")
    print("|---|---|---|---|---|---|---|---|")
    for label, row in table.items():
        print(f"| {label} | {row['stabilized']} of {row['n']} | {span(row['first'], 2)} | {span(row['for_good'], 2)} | "
              f"{span(row['arm_swing'], 0)} | {span(row['turns'], 0)} | {span(row['falls'], 0)} | {span(row['at_limit'], 2)} |")
    print(f"\nin the {len(every)} records above: failed checks {sum(len(o['failed']) for o in every)}; the largest residual of "
          f"the energy balance {max(o['residual'] for o in every):.1e} J; the largest angle after the disturbance in the "
          f"stabilized ones {min(o['tap_swing'] for o in every if o['ok']):.2f} to {max(o['tap_swing'] for o in every if o['ok']):.2f} deg")
    for control, other in CONTROLS.items():
        a, b = read(os.path.join(OUT, "simulation", control + ".json")), read(other)
        same = a["x"].shape == b["x"].shape and bool(np.array_equal(a["x"], b["x"]))
        print(f"the control {control} against {os.path.basename(other)}: the states are "
              f"{'equal, bit for bit' if same else 'NOT equal'}"
              + ("" if same or a["x"].shape != b["x"].shape else f"; largest difference {np.max(np.abs(a['x'] - b['x'])):.3g}"))
    if len(sys.argv) > 2:
        json.dump(table, open(sys.argv[2], "w"), indent=1)
