"""Which use of the EKF's estimate of the factor on the pendulum's length carries its gain when that length is wrong.
"Estimate length factor" switches two things at once: the EKF estimates the factor, and the NMPC predicts with the
estimate. Here each is made alone, with the weight of the terminal cost 1. Run in the pendulum's repository:
    uv run --no-sync python <this file> <a folder outside the repository> [names ...]
Every other setting is that of the study length-wrong-beta1-2027-01-01, whose make.py is read for them: the NMPC with
IPOPT under output feedback, from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m for 20 ms at 5 s; the
pendulum's length of the simulated plant 0.7 and 1.3 times config.PLANT's; three repeats, the initial angle of the
pendulum shifted by 0, 1e-6 and 2e-6 rad.
- lengthuse-beta1-ekfonly-length<factor>: the EKF estimates the factor ("Estimate length factor" on at its defaults),
  and the NMPC keeps the nominal length: its OCP is built without the length factor and takes the four states of the
  estimate.
- lengthuse-beta1-nmpconly-length<factor>: the EKF keeps the nominal length ("Estimate length factor" off), and the
  NMPC predicts with the true factor: its OCP is built with the length factor and is handed the factor of the
  simulated plant, a constant, after the four states of the estimate.
bench.py gives one switch to both, so nmpc.controller is wrapped in the running program and no file is changed. A
record made so does not say what was changed: it cannot be made again from its own settings, and it goes to the folder
outside the repository, as <name>-alpha0-<the shift in deg>.
Three controls of this way of making a record, one closed-loop simulation each:
- lengthuse-control-asbuilt-length1.3: "Estimate length factor" on and the wrapping passing on what bench.py asks
  for, to hold beside the record that the pendulum's own command made.
- lengthuse-control-nmpconly-none: the pendulum's length right and the NMPC handed the factor 1, to hold beside the
  record with "Estimate length factor" off.
- lengthuse-control-ekfonly-none: the pendulum's length right, the EKF estimating the factor and the NMPC keeping the
  nominal length, to hold beside the records with the estimate off and on.
halve.py makes the first repeat of the four conditions again through `run`, with the integration step halved."""
import importlib.util
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    """The module in the file `path`, under a name of its own, so that two studies' make.py do not meet."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


before = load("length_wrong_make", os.path.join(HERE, "..", "length-wrong-beta1-2027-01-01", "make.py"))
ON, OFF = before.SETS["on"][1], before.SETS["off"][1]                       # the pairs of "Estimate length factor"
LENGTHS = {"length0.7": 0.7, "length1.3": 1.3, "none": 1.0}                 # the plant's name -> the factor on its length
# name -> (the plant, the pairs of "Estimate length factor", what the NMPC is built with)
CASES = {f"lengthuse-beta1-{case}-{plant}": (plant, pairs, how)
         for case, pairs, how in (("ekfonly", ON, "nominal"), ("nmpconly", OFF, "true factor"))
         for plant in ("length0.7", "length1.3")}
CONTROLS = {"lengthuse-control-asbuilt-length1.3": ("length1.3", ON, "as built"),
            "lengthuse-control-nmpconly-none": ("none", OFF, "true factor"),
            "lengthuse-control-ekfonly-none": ("none", ON, "nominal")}
SHIFTS = before.SHIFTS.split(",")


def apart(build, how, factor, said):
    """`build` (nmpc.controller) with its use of the length factor set apart from the EKF's; what it was built with
    is added to `said`.
    - "as built": what bench.py asks for, passed on.
    - "nominal": the OCP without the length factor, whatever the EKF estimates; the law takes the four states.
    - "true factor": the OCP with the length factor, handed `factor` after the four states of the estimate."""
    def built(*args, length, **rest):
        if how == "as built":
            said.append(f"bench.py asked for length={length}; built so")
            return build(*args, length=length, **rest)
        if how == "nominal":
            said.append(f"bench.py asked for length={length}; built with length=False")
            return build(*args, length=False, **rest)
        assert how == "true factor" and length is False, (how, length)      # the EKF hands no factor of its own
        law = build(*args, length=True, **rest)

        def given(t, x):
            assert len(x) == 4, len(x)
            return law(t, np.append(x, factor))
        given.failures, given.solves = law.failures, law.solves
        said.append(f"bench.py asked for length={length}; built with length=True and handed the factor {factor}")
        return given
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


def run(out, names, shifts, suffix=""):
    """Makes the conditions `names` (of CASES and CONTROLS), one closed-loop simulation after the other."""
    import nmpc
    whole = nmpc.controller
    for name in names:
        plant, pairs, how = (CASES | CONTROLS)[name]
        factor, said = LENGTHS[plant], []
        changed = [] if plant == "none" else before.PLANTS[plant]           # the form's pair for the pendulum's length
        nmpc.controller = apart(whole, how, factor, said)
        print(f"=== {name}: the pendulum's length times {factor}; {' '.join(pairs)}; the NMPC: {how}", flush=True)
        try:
            for shift in shifts if name in CASES else shifts[:1]:
                began = time.time()
                simulate(f"{name}-alpha0-{shift}{suffix}", before.BASE + pairs + changed + [f"alpha0={shift}"], out)
                assert len(said) == 1, said                                 # built once for each simulation
                print(f"    made {name}-alpha0-{shift}{suffix} in {time.time() - began:.1f} s; {said.pop()}", flush=True)
        finally:
            nmpc.controller = whole


if __name__ == "__main__":
    asked = sys.argv[2:]
    run(sys.argv[1], [name for name in CASES | CONTROLS if not asked or name in asked], SHIFTS)
    import resource
    print(f"the largest resident memory of this process: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.0f} MB")
