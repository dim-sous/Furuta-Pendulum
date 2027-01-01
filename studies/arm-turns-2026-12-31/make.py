"""Why the arm turns when the friction of the simulated plant is 30% high: the closed-loop simulations of this study,
made one after the other. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository> [names ...]
Every simulation is the NMPC with IPOPT under output feedback, from the stable equilibrium at rest, 8 s, a disturbance
of 5 mN m for 20 ms at t = 5 s, the weight of the terminal cost 0 and "Estimate length factor" off: the settings of
make_off.py of the study length-mismatch-2026-12-31, whose records with no parameter off and with the friction times
1.3 are the two ends of the steps here. Three repeats of each condition, the initial angle of the pendulum shifted by
0, 1e-6 and 2e-6 rad.
- armturns-friction<factor>: every friction torque of both joints of the plant times the factor.
- armturns-armonly1.3, armturns-pendonly1.3: the friction torques of one joint times 1.3.
  These go to results/simulation/, named <name>-alpha0-<the shift in deg>, with the pendulum's own command.
- armturns-matched1.3: the plant's friction times 1.3, and the friction of the system model of the NMPC and of the EKF
  times 1.3 as well. The model's friction is not on the form, so it is set in the running program and no file is
  changed; a record made so cannot be made again from its own settings, and it goes to the folder outside the
  repository.
- armturns-control1.3: the check of that second way of making a record: the plant's friction times 1.3 with the
  model's friction as it is, to hold beside the record that the pendulum's own command made.
Added after the first results, each with its prediction said before it was made:
- armturns-nmpcmodel1.3, armturns-ekfmodel1.3: the plant's friction times 1.3, and the friction times 1.3 in the
  system model of the NMPC alone, or of the EKF alone. bench.py hands one friction to both, so nmpc.controller and
  estimator.ekf are wrapped in the running program, each multiplying the friction that it is handed.
- armturns-splitcontrol1.3: the check of the wrapping: both wrapped with 1.3, to hold beside armturns-matched1.3.
- armturns-friction1.1-30s: the plant's friction times 1.1 for 30 s for the 8 s, one simulation, by the pendulum's
  own command."""
import os
import subprocess
import sys
import time

import numpy as np

import config as c

COMMON = ["controller=NMPC", "sees=EKF", "duration=8", "tap_size=0.005", "tap_time=5", "tap_length=0.02",
          "nmpc_terminal_weight=0", "ekf_length=false"]
SHIFTS = [repr(float(np.rad2deg(shift))) for shift in (0.0, 1e-6, 2e-6)]                # deg, as the form takes them
TORQUES = ("viscous", "coulomb", "breakaway")


def friction(arm=1.0, pend=1.0):
    """The friction torques of the plant's arm joint times `arm` and of its pendulum joint times `pend`; the
    breakaway speeds stay."""
    return [f"{joint}_{key}={torques[key] * factor!r}" for joint, torques, factor in
            (("arm", c.FRICTION_ARM, arm), ("pend", c.FRICTION_PEND, pend)) for key in TORQUES]


BY_COMMAND = {f"armturns-friction{factor}": friction(factor, factor) for factor in (1.05, 1.1, 1.15, 1.2, 1.25)}
BY_COMMAND |= {"armturns-armonly1.3": friction(arm=1.3), "armturns-pendonly1.3": friction(pend=1.3)}
IN_PROGRAM = {"armturns-matched1.3": (friction(1.3, 1.3), 1.3), "armturns-control1.3": (friction(1.3, 1.3), 1.0)}
SPLIT = {"armturns-nmpcmodel1.3": (1.3, 1.0), "armturns-ekfmodel1.3": (1.0, 1.3),      # the factor on the friction in
         "armturns-splitcontrol1.3": (1.3, 1.3)}                                       # the NMPC's model, the EKF's
LONG = {"armturns-friction1.1-30s": [pair for pair in COMMON if not pair.startswith("duration")] + ["duration=30"]
        + friction(1.1, 1.1) + ["alpha0=0.0"]}


def scaled(build, factor, said):
    """`build` (nmpc.controller or estimator.ekf) with the friction torques of the system model that it is handed
    times `factor`; what it was built with is added to `said`."""
    def built(*args, friction_arm, friction_pend, **rest):
        arm, pend = (law | {key: law[key] * factor for key in TORQUES} for law in (friction_arm, friction_pend))
        said.append(f"{build.__module__}.{build.__name__}: arm {arm['viscous']:.6g}, {arm['coulomb']:.6g}; "
                    f"pendulum {pend['viscous']:.6g}")
        return build(*args, friction_arm=arm, friction_pend=pend, **rest)
    return built


def simulate(name, pairs, out):
    """One closed-loop simulation through the pendulum's command, in this program, its record written to `out`."""
    from runlab.cli import main
    sys.argv = ["furuta", "run", "simulation", "--name", name, "--out-dir", out,
                *(word for pair in pairs for word in ("--set", pair))]
    stdout, sys.stdout = sys.stdout, open(os.devnull, "w")
    try:
        main()
    except SystemExit as stop:
        if stop.code:
            raise
    finally:
        sys.stdout = stdout

if __name__ == "__main__":
    out, only = sys.argv[1], sys.argv[2:]
    for name, plant in BY_COMMAND.items():
        if only and name not in only:
            continue
        began = time.time()
        command = ["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, "--sweep",
                   f"alpha0={','.join(SHIFTS)}", *(word for pair in COMMON + plant for word in ("--set", pair))]
        done = subprocess.run(command, capture_output=True, text=True)
        print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s; set: {' '.join(plant)}")
        print(done.stdout.strip()[-600:])
        if done.returncode:
            print(done.stderr.strip()[-2000:])
        sys.stdout.flush()
    nominal = {joint: dict(c.EKF[joint]) for joint in ("friction_arm", "friction_pend")}
    for name, (plant, factor) in IN_PROGRAM.items():
        if only and name not in only:
            continue
        for joint, law in nominal.items():
            c.EKF[joint] = law | {key: law[key] * factor for key in TORQUES}
        print(f"=== {name}: the model's friction times {factor}: {c.EKF['friction_arm']} {c.EKF['friction_pend']}")
        for shift in SHIFTS[:1] if name.startswith("armturns-control") else SHIFTS:
            simulate(f"{name}-alpha0-{shift}", COMMON + plant + [f"alpha0={shift}"], out)
            print(f"    made {name}-alpha0-{shift}", flush=True)
    for joint, law in nominal.items():
        c.EKF[joint] = law
    import estimator
    import nmpc
    whole = nmpc.controller, estimator.ekf
    for name, (of_nmpc, of_ekf) in SPLIT.items():
        if only and name not in only:
            continue
        said = []
        nmpc.controller, estimator.ekf = scaled(whole[0], of_nmpc, said), scaled(whole[1], of_ekf, said)
        print(f"=== {name}: the friction of the NMPC's model times {of_nmpc}, of the EKF's times {of_ekf}")
        for shift in SHIFTS[:1] if "control" in name else SHIFTS:
            simulate(f"{name}-alpha0-{shift}", COMMON + friction(1.3, 1.3) + [f"alpha0={shift}"], out)
            print(f"    made {name}-alpha0-{shift}; built with: {' | '.join(said[-2:])}", flush=True)
    nmpc.controller, estimator.ekf = whole
    for name, pairs in LONG.items():
        if only and name not in only:
            continue
        began = time.time()
        done = subprocess.run(["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name,
                               *(word for pair in pairs for word in ("--set", pair))], capture_output=True, text=True)
        print(f"=== {name}: exit {done.returncode}, {time.time() - began:.1f} s")
        print(done.stdout.strip()[-600:])
        if done.returncode:
            print(done.stderr.strip()[-2000:])
