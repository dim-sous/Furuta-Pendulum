"""Is "PID" alone the same closed-loop simulation as "swing-up+PID" when the pendulum starts inside the hand-over angle?
Light: no NMPC. Compares the state and the input sample by sample."""
import sys
import numpy as np
from runlab import with_overrides
import bench

cases = {
    "from 170 deg, true state":      ["alpha0=170", "duration=3"],
    "from 165 deg, EKF, tap, step":  ["alpha0=165", "duration=4", "sees=EKF", "tap_size=0.02", "tap_time=1",
                                      "theta_ref=30", "theta_ref_time=2.5"],
    "from 150 deg (30 from upright)": ["alpha0=150", "duration=3"],
    "from 120 deg":                   ["alpha0=120", "duration=3"],
}
for name, pairs in cases.items():
    runs = {}
    for controller in ("PID", "swing-up+PID"):
        cfg = with_overrides(bench.Config(), [("controller", controller), *(tuple(p.split("=", 1)) for p in pairs)])
        runs[controller] = bench.run(cfg)
    a, b = runs["PID"], runs["swing-up+PID"]
    same = a.x.shape == b.x.shape and np.array_equal(a.x, b.x, equal_nan=True) and np.array_equal(a.u, b.u, equal_nan=True)
    far = float(np.max(bench._from_upright(a.x[:, 1])))
    print(f"{name}: identical = {same}; PID alone: furthest from upright {far:.1f} deg, "
          f"upright for good = {a.numbers.get('upright_for_good')}; hybrid: {b.numbers.get('upright_for_good')}")
