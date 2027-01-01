"""Where the two records of each condition part: the first repeat of each of the four conditions of make.py, and the
same closed-loop simulation with the integration step of the simulated plant and of the EKF halved (the records that
halve.py left in the folder given). Run in the pendulum's repository:
    uv run --no-sync python <this file> <the folder given to halve.py> [<a json file to write the numbers to>]
For each condition:
- the largest difference between the two records in the angle of the pendulum, over the time that both cover;
- the time until which the two closed loops are in the same state: the last OCP before the two estimates that the
  two OCPs start from differ by more than 1e-3 in one of the four states (rad or rad/s);
- within that time, the first OCP at which the costs of the two solutions that IPOPT returns differ by more than 1 %:
  the two costs, IPOPT's Newton iterations for each, and the largest difference between the two estimates there;
- within that time, the first OCP at which the two inputs differ by more than 1 mN m (2 % of the input limit): the
  two inputs, and the same difference between the two estimates.
Under the table, for a condition with a failed check: each failed check of the two records in the record's own words,
and IPOPT's Newton iterations at the last four OCPs of each.
The json keeps the numbers of gain.py for both records of each condition, for figure.py; the RMS estimation error of
the pendulum's angular velocity is taken over the same time as in gain.py, the time that all six records of the
length cover."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gain
import make
import config as c

KEEP = ("ok", "for_good", "first", "arm_swing", "tap_swing", "falls", "speed_rms", "s_end", "ended")

if __name__ == "__main__":
    folder, out, stops = sys.argv[1], {}, []
    print("| set | length of the pendulum | largest difference of the angle of the pendulum [deg] | the two estimates agree "
          "to 1e-3 until [s] | until then: first OCP with the two costs more than 1 % apart [s] | the two costs there | "
          "IPOPT's Newton iterations there | the two estimates there differ by at most | until then: first OCP with the two "
          "inputs more than 1 mN m apart [s] | the two inputs there [mN m] | the two estimates there differ by at most |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for which, (prefix, _) in make.SETS.items():
        for plant in make.PLANTS:
            factor = float(plant.removeprefix("length"))
            paths = (f"results/simulation/{prefix}{plant}-alpha0-0.0.json",
                     os.path.join(folder, "simulation", f"{prefix}{plant}-halved.json"))
            a, b = (json.load(open(path)) for path in paths)
            assert a["config"] == b["config"], plant                               # the same settings: only the step differs
            for steps, r in (("4", a), ("8", b)):
                stops += [f"{which}, times {factor}, {steps} integration steps per ms: {line}" for line in r["failed_checks"]]
                if r["failed_checks"]:
                    stops.append(f"{which}, times {factor}, {steps} integration steps per ms: IPOPT's Newton iterations at the "
                                 "last four OCPs, at " + ", ".join(f"{at:.3f}" for at in r["solve_at"][-4:]) + " s: "
                                 + " ".join(f"{n:.0f}" for n in r["solve_iterations"][-4:]))
            out[f"{which}, {factor}"] = {
                steps: {key: gain.one(path, factor, which == "on")[key] for key in KEEP}
                | dict(speed_rms_common=gain.speed_error(path, gain.covered(factor)))
                for steps, path in zip(("4", "8"), paths)}
            n = min(len(a["solve_at"]), len(b["solve_at"]))                        # a record may end early
            at = np.array(a["solve_at"], dtype=float)[:n]
            assert np.array_equal(at, np.array(b["solve_at"], dtype=float)[:n])
            x, estimate, u = ([np.array(r[key], dtype=float) for r in (a, b)] for key in ("x", "x_hat", "u"))
            cost, iterations = ([np.array(r[key], dtype=float)[:n] for r in (a, b)] for key in ("solve_cost", "solve_iterations"))
            index = np.rint(at / c.DT).astype(int)                                 # the sampling instant of each OCP
            index = index[index < min(len(estimate[0]), len(estimate[1]), len(u[0]), len(u[1]))]
            at, cost, iterations = at[:len(index)], [v[:len(index)] for v in cost], [v[:len(index)] for v in iterations]
            apart = np.abs(estimate[0][index][:, :4] - estimate[1][index][:, :4]).max(axis=1)
            both = min(len(x[0]), len(x[1]))
            angle = np.rad2deg(np.abs(x[0][:both, 1] - x[1][:both, 1])).max()
            same = np.flatnonzero(apart > 1e-3)
            same = int(same[0]) if len(same) else len(at)                          # the OCPs before this one start alike
            costs = np.flatnonzero(np.abs(cost[0] - cost[1])[:same] > 0.01 * np.abs(cost[1])[:same])
            inputs = np.flatnonzero(np.abs(u[0][index] - u[1][index])[:same] > 1e-3)
            cells = [f"{at[same - 1]:.3f}"]
            cells += ["none", "", "", ""] if not len(costs) else [
                f"{at[costs[0]]:.3f}", f"{cost[0][costs[0]]:.1f} and {cost[1][costs[0]]:.1f}",
                f"{iterations[0][costs[0]]:.0f} and {iterations[1][costs[0]]:.0f}", f"{apart[costs[0]]:.0e}"]
            cells += ["none", "", ""] if not len(inputs) else [
                f"{at[inputs[0]]:.3f}", f"{1e3 * u[0][index[inputs[0]]]:.1f} and {1e3 * u[1][index[inputs[0]]]:.1f}",
                f"{apart[inputs[0]]:.0e}"]
            print(f"| {which} | times {factor} | {angle:.1f} | " + " | ".join(cells) + " |")
    print()
    for line in stops:
        print(line)
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], "w"), indent=1)
