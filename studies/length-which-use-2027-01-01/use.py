"""The 12 closed-loop simulations of mixed.py (the EKF alone estimates the length factor; the NMPC alone predicts with
the true factor) beside the 12 of the study length-wrong-beta1-2027-01-01 ("Estimate length factor" off and on), for
the pendulum's length 0.7 and 1.3 times the system model's. Run in the pendulum's repository:
    uv run --no-sync python <this file> <the folder given to mixed.py> [<a json file to write the numbers to>
        [<the folder given to halve.py of that study>]]
The numbers of a record are read by gain.py of that study, so that they are the same numbers as there, after each
record is held to the settings of its condition. The RMS estimation error of the pendulum's angular velocity is taken
over the time that all 12 records of a length cover, at most the first second. The estimate s of the length factor is
read at the last sampling instant of the record, since six records end before 8 s. One number was added after the
first reading, with no prediction: the same RMS estimation error over the 0.3 s from the start of the disturbance.
For each length:
- the numbers of the four cases side by side, each as its range over the three repeats;
- four differences between two cases, each beside its floor, the larger of the two ranges. Three change one use
  alone: the NMPC's length with the EKF's system model nominal, the NMPC's length with the EKF estimating, and the
  EKF's estimate with the NMPC's length nominal. The fourth, "both" minus "the NMPC alone", changes two things: the
  EKF estimates the factor, and the NMPC is handed that estimate in place of the true factor. A difference is marked
  only when it is above the floor;
- every failed check, in the record's own words.
Then the three controls of mixed.py, each held beside the record it should equal or be near; and, where halve.py has
left them, the first repeat of the four conditions of mixed.py beside the same with the integration step halved. With
the folder of that study's halve.py, its two cases are read beside theirs as well, so that the estimation error of all
four cases is over the same time."""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "length-wrong-beta1-2027-01-01"))
import gain                                                                        # noqa: E402

SHIFTS = ("0.0", "5.729577951308232e-05", "0.00011459155902616463")             # the three repeats, as the records name them
# the case -> (the prefix of its records, "Estimate length factor" in their settings, whether mixed.py made them)
CASES = {"both nominal (off)": ("lengthwrong-beta1-lengthoff-nmpc-", False, False),
         "the EKF alone": ("lengthuse-beta1-ekfonly-", True, True),
         "the NMPC alone": ("lengthuse-beta1-nmpconly-", False, True),
         "both (on)": ("lengthwrong-beta1-nmpc-", True, False)}
# what changes -> (from, to)
PAIRS = {"the NMPC's length, the EKF nominal": ("both nominal (off)", "the NMPC alone"),
         "the NMPC's length, the EKF estimating": ("the EKF alone", "both (on)"),
         "the EKF's estimate, the NMPC nominal": ("both nominal (off)", "the EKF alone"),
         "the EKF's estimate, and that estimate for the true factor in the NMPC": ("the NMPC alone", "both (on)")}
NUMBERS = {key: gain.NUMBERS[key] for key in ("for_good", "first", "arm_swing", "falls", "tap_swing", "tap_recovery",
                                               "speed_rms_common", "at_limit", "iterations", "most", "ended", "s_end",
                                               "s_error")}
NUMBERS["speed_rms_common"] = ("RMS estimation error of the pendulum's angular velocity over the time that all 12 records "
                               "cover [deg/s]", 1)
NUMBERS["s_end"], NUMBERS["s_error"] = ("s at the end of the record", 4), ("s at the end minus the true factor", 4)
NUMBERS["speed_rms_tap"] = ("the same over the 0.3 s from the start of the disturbance [deg/s]", 1)
TAP, AFTER = 5.0, 0.3                               # s: the start of the disturbance, and the time read from it


def path(out, case, factor, shift, suffix=""):
    prefix, _, mixed = CASES[case]
    folder = os.path.join(out, "simulation") if mixed else "results/simulation"
    return os.path.join(folder, f"{prefix}length{factor}-alpha0-{shift}{suffix}.json")


def real(values):
    return all(v is not None and not (isinstance(v, float) and np.isnan(v)) for v in values)


def series(file):
    r = json.load(open(file))
    return r, {key: np.array(r[key], dtype=float) for key in ("t", "x", "u", "x_hat")}


def shown(both, key, digits):
    """The number `key` of the two records, side by side."""
    return " and ".join("-" if o[key] is None else f"{o[key]:.{digits}f}" for o in both)


def one(file, factor, length):
    """The numbers of gain.py for one record, with s at the last sampling instant of the record in place of s at 8 s."""
    o = gain.one(file, factor, length)
    s = json.load(open(file))["length"]
    o["s_end"] = float(s[-1]) if isinstance(s, list) and len(s) else None
    o["s_error"] = None if o["s_end"] is None else o["s_end"] - factor
    return o


def error_after(file):
    """The RMS estimation error of the pendulum's angular velocity over AFTER s from the start of the disturbance
    [deg/s]; None for a record that ends before."""
    r = json.load(open(file))
    x_hat = np.array(r["x_hat"], dtype=float)
    t, x = (np.array(r[key], dtype=float)[:len(x_hat)] for key in ("t", "x"))
    there = (t >= TAP) & (t < TAP + AFTER)
    return float(np.rad2deg(np.sqrt(np.mean((x_hat[there, 3] - x[there, 3])**2)))) if there.any() else None


def beside(a, b):
    """The largest differences between two records over the sampling instants that both cover, and where they part:
    the first sampling instant at which their inputs differ by more than 1e-6 mN m."""
    n = min(len(a["u"]), len(b["u"]))
    angle, torque = np.rad2deg(np.abs(a["x"][:n, 1] - b["x"][:n, 1])), 1e3 * np.abs(a["u"][:n] - b["u"][:n])
    apart = np.flatnonzero(torque > 1e-6)
    said = f"the angle of the pendulum differs by at most {angle.max():.2e} deg, the input by at most {torque.max():.2e} mN m"
    if len(apart) and apart[0]:
        said += (f", first by more than 1e-6 mN m at {a['t'][apart[0]]:.3f} s, and by at most {torque[:apart[0]].max():.1e} "
                 f"mN m before")
    elif len(apart):
        said += ", from the first sampling instant on"
    return said


def at_rest(a):
    """What is left of the motion between 3 s and the disturbance at TAP: how far the pendulum is from the unstable
    equilibrium at most, and the ranges of the arm's angle and of the input."""
    there = (a["t"][:len(a["u"])] >= 3.0) & (a["t"][:len(a["u"])] < TAP)
    pendulum = np.rad2deg(np.abs(np.abs(a["x"][:len(a["u"])][there, 1]) - np.pi)).max()
    return (f"between 3 s and {TAP:g} s the pendulum is within {pendulum:.2f} deg of the unstable equilibrium, the arm moves "
            f"over {np.rad2deg(np.ptp(a['x'][:len(a['u'])][there, 0])):.2f} deg and the input over "
            f"{1e3 * np.ptp(a['u'][there]):.1f} mN m")


if __name__ == "__main__":
    out, table = sys.argv[1], {}
    for factor in (0.7, 1.3):
        runs = {case: [one(path(out, case, factor, shift), factor, length) for shift in SHIFTS]
                for case, (_, length, _) in CASES.items()}
        first = min(1.0, min(o["ended"] for case in CASES for o in runs[case]))
        for case in CASES:
            for o in runs[case]:
                o["speed_rms_common"], o["speed_rms_tap"] = gain.speed_error(o["path"], first), error_after(o["path"])
        print(f"\n=== the pendulum's length times {factor}: stabilized "
              + "; ".join(f"{sum(o['ok'] for o in runs[case])} of 3 ({case})" for case in CASES)
              + f"; all 12 records cover {first:.3f} s of the first second")
        for case in CASES:
            for o in runs[case]:
                for line in o["failed"]:
                    print(f"  {case}, {o['name']}: ended at {o['ended']:.3f} s; {line}")
        print("| number | " + " | ".join(CASES) + " |")
        print("|---|" + "---|" * len(CASES))
        table[str(factor)] = dict(covered=first, stabilized={case: sum(o["ok"] for o in runs[case]) for case in CASES},
                                  failed={case: [len(o["failed"]) for o in runs[case]] for case in CASES})
        for key, (name, digits) in NUMBERS.items():
            values = {case: [o[key] for o in runs[case]] for case in CASES}
            table[str(factor)][key] = values
            print(f"| {name} | " + " | ".join(gain.compare.span(values[case], digits) for case in CASES) + " |")
        print("\n| what changes | " + " | ".join(NUMBERS[key][0] for key in ("for_good", "tap_swing", "tap_recovery", "arm_swing",
                                                                         "speed_rms_common", "speed_rms_tap")) + " |")
        print("|---|---|---|---|---|---|---|")
        for what, (before, after) in PAIRS.items():
            cells = []
            for key in ("for_good", "tap_swing", "tap_recovery", "arm_swing", "speed_rms_common", "speed_rms_tap"):
                a, b, digits = table[str(factor)][key][before], table[str(factor)][key][after], NUMBERS[key][1]
                if not (real(a) and real(b)):
                    cells.append("-")
                    continue
                difference, floor = float(np.mean(b) - np.mean(a)), max(max(a) - min(a), max(b) - min(b))
                table[str(factor)].setdefault("differences", {}).setdefault(what, {})[key] = dict(difference=difference,
                                                                                                 floor=floor)
                cells.append(f"{difference:+.{digits + 1}f} ({floor:.{digits + 1}f})" + (" above" if abs(difference) > floor else ""))
            print(f"| {what}: {after} minus {before} | " + " | ".join(cells) + " |")
        every = [o for case in CASES for o in runs[case]]
        print(f"\n  in the 12: commits {sorted({o['sha'] + (' dirty' if o['dirty'] else '') for o in every})}; the largest residual "
              f"of the energy balance {max(abs(o['residual']) for o in every):.1e} J; failed checks "
              f"{sum(len(o['failed']) for o in every)}")

    print("\n=== the controls of mixed.py")
    folder = os.path.join(out, "simulation")
    _, made = series(os.path.join(folder, "lengthuse-control-asbuilt-length1.3-alpha0-0.0.json"))
    record, by_command = series("results/simulation/lengthwrong-beta1-nmpc-length1.3-alpha0-0.0.json")
    same = all(np.array_equal(made[key], by_command[key]) for key in made)
    print(f"the wrapping that passes on what bench.py asks for, beside the record of the pendulum's own command "
          f"({record['name']}): t, x, u and x_hat are {'the same, bit for bit' if same else 'NOT the same'}")
    table["controls"] = dict(asbuilt=bool(same))
    for control, others in (("lengthuse-control-nmpconly-none", ("mismatch-beta1-lengthoff-nmpc-none",)),
                            ("lengthuse-control-ekfonly-none", ("mismatch-beta1-lengthoff-nmpc-none", "mismatch-beta1-nmpc-none"))):
        file = os.path.join(folder, control + "-alpha0-0.0.json")
        _, made = series(file)
        o = one(file, 1.0, "ekfonly" in control)
        print(f"{control}: stabilized {'yes' if o['ok'] else 'no'}; within 2 deg for good {o['for_good']:.3f} s; largest "
              f"angle after the disturbance {o['tap_swing']:.2f} deg; failed checks {len(o['failed'])}"
              + (f"; s at the end {o['s_end']:.4f}" if o["s_end"] is not None else "") + f"; {at_rest(made)}")
        table["controls"][control] = dict(ok=o["ok"], for_good=o["for_good"], tap_swing=o["tap_swing"], beside={})
        for other in others:
            file = f"results/simulation/{other}-alpha0-0.0.json"
            _, theirs = series(file)
            p = one(file, 1.0, "lengthoff" not in other)
            print(f"    beside {other}-alpha0-0.0 ({p['for_good']:.3f} s, {p['tap_swing']:.2f} deg; {at_rest(theirs)}): "
                  f"{beside(made, theirs)}")
            table["controls"][control]["beside"][other] = dict(for_good=p["for_good"], tap_swing=p["tap_swing"])

    halved, earlier = {}, sys.argv[3] if len(sys.argv) > 3 else None
    for factor in (0.7, 1.3):
        for case, (prefix, _, mixed) in CASES.items():
            if mixed:
                file = path(out, case, factor, "0.0", "-halved")
            else:                                                       # as halve.py of the study before names them
                file = os.path.join(earlier or "", "simulation", f"{prefix}length{factor}-halved.json")
            if not os.path.exists(file):
                continue
            if not halved:
                print("\n=== the first repeat, and the same with the integration step halved (4 and 8 RK4 steps per ms)")
                print("| case | length of the pendulum | stabilized | within 2 deg for good [s] | first within 2 deg [s] | largest "
                      "angle after the disturbance [deg] | arm's furthest angle [deg] | estimation error [deg/s] | s at the end | "
                      "ended [s] | failed checks | the two records |")
                print("|---|---|---|---|---|---|---|---|---|---|---|---|")
            both = [one(f, factor, CASES[case][1]) for f in (path(out, case, factor, "0.0"), file)]
            for o in both:
                o["speed_rms_common"] = gain.speed_error(o["path"], table[str(factor)]["covered"])
            print(f"| {case} | times {factor} | {' and '.join('yes' if o['ok'] else 'no' for o in both)} | "
                  f"{shown(both, 'for_good', 3)} | {shown(both, 'first', 3)} | {shown(both, 'tap_swing', 2)} | "
                  f"{shown(both, 'arm_swing', 0)} | {shown(both, 'speed_rms_common', 1)} | {shown(both, 's_end', 4)} | "
                  f"{shown(both, 'ended', 3)} | {' and '.join(str(len(o['failed'])) for o in both)} | "
                  f"{beside(series(both[0]['path'])[1], series(both[1]['path'])[1])} |")
            halved[f"{case}, {factor}"] = {steps: {key: o[key] for key in ("ok", "for_good", "first", "tap_swing", "arm_swing",
                                                                           "speed_rms_common", "s_end", "ended")}
                                           for steps, o in zip(("4", "8"), both)}
            for steps, o in zip((4, 8), both):
                for line in o["failed"]:
                    print(f"    {case}, times {factor}, {steps} steps: {line}")
    table["halved"] = halved
    if len(sys.argv) > 2:
        json.dump(table, open(sys.argv[2], "w"), indent=1)
