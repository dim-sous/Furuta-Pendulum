"""Read the records of this study and print its numbers: one line for each closed-loop simulation and one for each
condition, beside the records of the study arm-turns-2026-12-31 with the terminal weight 0 and the horizon 0.5 s. Run
in the pendulum's repository:
    uv run --no-sync python <this file> [<a json to write>]
For each record:
- stabilized, as in that study: the state stays finite; the pendulum stays within 5 deg of the unstable equilibrium
  from 4 s to 5 s and from 7 s to 8 s, and within 90 deg from 5 s to 8 s;
- the record's own numbers (bench.py): the time at which the pendulum is first within 2 deg of the unstable
  equilibrium, the time from which it stays there, the arm's furthest angle from its start, the pendulum's largest
  angle after the disturbance;
- where the arm is at the end, in turns from its start;
- how often the pendulum comes towards the unstable equilibrium and falls back before it is first within 2 deg: the
  local minima of its angle from the unstable equilibrium that stand out by 40 deg, and the nearest of them;
- the share of the first 3 s in which the motor torque is at one of its limits; the arm's largest speed;
- IPOPT's Newton iterations for one OCP, the mean and the largest; the mean CPU time of one OCP; the failed checks."""
import glob
import json
import sys

import numpy as np
from scipy.signal import find_peaks

import config as c

FACTORS = (1.0, 1.1, 1.2, 1.3)
BEFORE = {1.0: "mismatch-lengthoff-nmpc-none", 1.1: "armturns-friction1.1", 1.2: "armturns-friction1.2",
          1.3: "mismatch-lengthoff-nmpc-friction1.3"}
SETS = {  # the label -> (the weight of the terminal cost, the prediction horizon [s], the name of a record by its factor)
    "terminal weight 0, horizon 0.5 s": (0.0, 0.5, BEFORE.get),
    "terminal weight 1, horizon 0.5 s": (1.0, 0.5, lambda f: f"armturns-terminal1-friction{f}"),
    "terminal weight 0, horizon 1 s": (0.0, 1.0, lambda f: f"armturns-horizon1s-friction{f}"),
}


def read(path):
    r = json.load(open(path))
    t, x, u = np.array(r["t"], dtype=float), np.array(r["x"], dtype=float), np.array(r["u"], dtype=float)
    away = np.rad2deg(np.abs(x[:, 1] % (2 * np.pi) - np.pi))          # deg from the unstable equilibrium

    def largest(a, b):
        part = away[(t >= a) & (t < b)]
        return float(part.max()) if len(part) else float("nan")

    cfg = r["config"]
    finite = bool(np.isfinite(x).all()) and float(t[-1]) >= cfg["duration"] - 1e-9
    first = int(np.argmax(away <= 2)) if (away <= 2).any() else len(away)
    falls, _ = find_peaks(-away[:first], prominence=40)
    n = min(len(u), round(3 / c.DT))
    iterations = np.array(r["solve_iterations"], dtype=float)
    return dict(name=r["name"], ended=float(t[-1]), failed=[str(f) for f in r["failed_checks"]],
                ok=bool(finite and largest(4, 5) < 5 and largest(5, 8) < 90 and largest(7, 8) < 5),
                first=r["numbers"].get("first_upright"), for_good=r["numbers"].get("upright_for_good"),
                arm_swing=r["numbers"]["arm_swing"], tap_swing=r["numbers"].get("tap_swing"),
                turns=float(np.rad2deg(x[-1, 0] - x[0, 0]) / 360), falls=int(len(falls)),
                nearest=float(away[falls].min()) if len(falls) else None,
                at_limit=float(np.mean(np.abs(u[:n]) >= 0.999 * c.MAX_TORQUE)),
                arm_speed=float(np.max(np.abs(x[:, 2]))), iterations=float(iterations.mean()),
                most=float(iterations.max()), cpu=float(r["numbers"]["solve_time_mean"]),
                residual=float(r["numbers"]["residual"]), sha=r["provenance"]["git_sha"],
                dirty=r["provenance"]["git_dirty"], beta=cfg["nmpc_terminal_weight"], horizon=cfg["nmpc_horizon"],
                length=cfg["ekf_length"], viscous=cfg["arm_viscous"])


def span(values, digits):
    values = [v for v in values if v is not None]
    if not values:
        return "never"
    low, high = min(values), max(values)
    return f"{low:.{digits}f}" if round(low, digits) == round(high, digits) else f"{low:.{digits}f} to {high:.{digits}f}"


if __name__ == "__main__":
    table, every = {}, []
    show = lambda v, d: "never" if v is None else f"{v:.{d}f}"                                            # noqa: E731
    print("| closed-loop simulation | stabilized | first within 2 deg [s] | within 2 deg for good [s] | arm's furthest "
          "angle [deg] | arm at the end [turns] | falls back | nearest of them [deg] | torque at a limit, first 3 s | "
          "arm's largest speed [rad/s] | after the disturbance [deg] | iterations, mean | largest | CPU time of one OCP "
          "[ms] | failed checks | commit |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for label, (beta, horizon, named) in SETS.items():
        for factor in FACTORS:
            runs = [read(path) for path in sorted(glob.glob(f"results/simulation/{named(factor)}-alpha0-*.json"))]
            for o in runs:
                assert (o["beta"], o["horizon"], o["length"]) == (beta, horizon, False), o["name"]
                assert abs(o["viscous"] - c.FRICTION_ARM["viscous"] * factor) < 1e-12, o["name"]
                print(f"| {o['name']} | {'yes' if o['ok'] else 'no'} | {show(o['first'], 3)} | {show(o['for_good'], 3)} | "
                      f"{o['arm_swing']:.0f} | {o['turns']:+.2f} | {o['falls']} | {show(o['nearest'], 1)} | "
                      f"{o['at_limit']:.2f} | {o['arm_speed']:.1f} | {show(o['tap_swing'], 2)} | {o['iterations']:.1f} | "
                      f"{o['most']:.0f} | {o['cpu']:.1f} | {len(o['failed'])} | {o['sha']}{' dirty' if o['dirty'] else ''} |")
            every += runs
            table[f"{label}; friction times {factor}"] = dict(
                set=label, beta=beta, horizon=horizon, factor=factor, n=len(runs), stabilized=sum(o["ok"] for o in runs),
                **{key: [o[key] for o in runs] for key in ("first", "for_good", "arm_swing", "turns", "falls", "nearest",
                                                           "at_limit", "arm_speed", "tap_swing", "iterations", "cpu",
                                                           "ended")}, failed=[len(o["failed"]) for o in runs])
    print()
    print("| the NMPC's settings | friction of the simulated plant | stabilized | first within 2 deg [s] | within 2 deg for "
          "good [s] | arm's furthest angle [deg] | arm at the end [turns] | falls back | torque at a limit, first 3 s | "
          "after the disturbance [deg] | iterations, mean | CPU time of one OCP [ms] |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in table.values():
        print(f"| {row['set']} | times {row['factor']} | {row['stabilized']} of {row['n']} | {span(row['first'], 2)} | "
              f"{span(row['for_good'], 2)} | {span(row['arm_swing'], 0)} | {span(row['turns'], 1)} | "
              f"{span(row['falls'], 0)} | {span(row['at_limit'], 2)} | {span(row['tap_swing'], 2)} | "
              f"{span(row['iterations'], 1)} | {span(row['cpu'], 1)} |"
              + (f" the simulation ends at {span(row['ended'], 3)} s" if min(row["ended"]) < 8 else ""))
    print(f"\nin the {len(every)} records: failed checks {sum(len(o['failed']) for o in every)}; the largest residual of the "
          f"energy balance {max(o['residual'] for o in every):.1e} J")
    for o in every:
        for line in o["failed"]:
            print(f"   {o['name']}: {line}")
    if len(sys.argv) > 1:
        json.dump(table, open(sys.argv[1], "w"), indent=1)
