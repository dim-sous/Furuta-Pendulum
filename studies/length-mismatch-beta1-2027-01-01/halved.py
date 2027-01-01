"""Where the two records of each condition part: the first repeat of each of the 14 conditions of make.py, and the same
closed-loop simulation with the integration step of the simulated plant and of the EKF halved (the records that
halve.py left in the folder given). Run in the pendulum's repository:
    uv run --no-sync python <this file> <the folder given to halve.py> [<a json file to write the numbers to>]
For each condition:
- the largest difference between the two records in the angle of the pendulum, over the whole record;
- the time until which the two closed loops are in the same state: the last OCP before the two estimates that the
  two OCPs start from differ by more than 1e-3 in one of the four states (rad or rad/s);
- within that time, the first OCP at which the costs of the two solutions that IPOPT returns differ by more than 1 %:
  the two costs, IPOPT's Newton iterations for each, and the largest difference between the two estimates there;
- within that time, the first OCP at which the two inputs differ by more than 1 mN m (2 % of the input limit): the
  two inputs, and the same difference between the two estimates.
Then, for each condition in which the time at which the pendulum is first within 2 deg of the unstable equilibrium
moves by more than 0.01 s: that time, the count of approaches that fall back, and the pendulum's nearest angle to the
unstable equilibrium in the first second, in each record.
The json keeps the numbers of compare.py for both records of each condition, for figure.py."""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make                                         # before compare, which puts two other studies' folders first
import compare
import config as c

KEEP = ("ok", "for_good", "first", "arm_swing", "tap_swing", "falls", "speed_rms", "s_end", "ended")

if __name__ == "__main__":
    folder, out, moved = sys.argv[1], {}, []
    print("| set | simulated plant | largest difference of the angle of the pendulum [deg] | the two estimates agree to "
          "1e-3 until [s] | until then: first OCP with the two costs more than 1 % apart [s] | the two costs there | IPOPT's "
          "Newton iterations there | the two estimates there differ by at most | until then: first OCP with the two inputs "
          "more than 1 mN m apart [s] | the two inputs there [mN m] | the two estimates there differ by at most |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for which, (prefix, _) in make.SETS.items():
        for plant in make.PLANTS:
            paths = (f"results/simulation/{prefix}{plant}-alpha0-0.0.json",
                     os.path.join(folder, "simulation", f"{prefix}{plant}-halved.json"))
            a, b = (json.load(open(path)) for path in paths)
            assert a["config"] == b["config"], plant                               # the same settings: only the step differs
            out[f"{which}, {plant}"] = {steps: {key: compare.one(path)[key] for key in KEEP}
                                        for steps, path in zip(("4", "8"), paths)}
            x, estimate, u, cost, iterations = ([np.array(r[key], dtype=float) for r in (a, b)]
                                                for key in ("x", "x_hat", "u", "solve_cost", "solve_iterations"))
            at = np.array(a["solve_at"], dtype=float)
            assert np.array_equal(at, np.array(b["solve_at"], dtype=float))
            index = np.rint(at / c.DT).astype(int)                                 # the sampling instant of each OCP
            apart = np.abs(estimate[0][index] - estimate[1][index]).max(axis=1)
            angle = np.rad2deg(np.abs(x[0][:, 1] - x[1][:, 1])).max()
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
            print(f"| {which} | {plant} | {angle:.1f} | " + " | ".join(cells) + " |")
            pair = out[f"{which}, {plant}"]
            if abs(pair["4"]["first"] - pair["8"]["first"]) > 0.01:
                time = np.array(a["t"], dtype=float)
                away = [np.rad2deg(np.abs(one[time < 1, 1] % (2 * np.pi) - np.pi)) for one in x]
                moved.append(f"{which}, {plant}: " + "; ".join(
                    f"with {steps} integration steps per ms it is first within 2 deg at {pair[steps]['first']:.3f} s, "
                    f"{pair[steps]['falls']} approaches fall back, and in the first second it is nearest at "
                    f"{time[int(one.argmin())]:.3f} s, {one.min():.2f} deg away" for steps, one in zip(("4", "8"), away)))
    print("\nthe conditions in which the time at which the pendulum is first within 2 deg moves by more than 0.01 s:")
    print("\n".join(moved))
    if len(sys.argv) > 2:
        json.dump(out, open(sys.argv[2], "w"), indent=1)
