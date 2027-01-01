"""How far is the estimate from its value with many integration steps? The estimator as it is, on the record of the
prototype with both switches off, with 1, 2, 4, 8, 16 and 64 integration steps per sampling time against 256; once with
the EKF's friction of the arm and once with its Coulomb part at zero. The difference is given in the estimate's own
standard deviations.
    PYTHONPATH=.:S uv run --no-sync python S/integration_steps.py estimator.py"""
import sys
import numpy as np
sys.argv = [sys.argv[0], sys.argv[1]]
import prototype as p
import config as c
import estimator

print("arm friction of the EKF:", c.EKF["friction_arm"])
y, u, x = p.record(p.START, p.N, p.DT, seed=1)
s = p.settings(False, False)
laws = {"as it is": c.EKF["friction_arm"], "Coulomb part at zero": dict(c.EKF["friction_arm"], coulomb=0.0, breakaway=0.0)}
for name, law in laws.items():
    def path(substeps):
        est = estimator.ekf(s, friction_arm=law, friction_pend=c.EKF["friction_pend"], dt=p.DT, substeps=substeps)
        out = [est(y[0], 0.0)]
        out += [est(y[k], u[k - 1]) for k in range(1, p.N + 1)]
        return np.array([o[0] for o in out]), np.array([o[1] for o in out])
    fine_x, fine_P = path(256)
    std = np.sqrt(np.array([np.diag(P) for P in fine_P]))
    print(f"friction of the arm {name}: the estimate's angular velocity of the arm over the calls "
          f"{np.array2string(fine_x[:, 2], precision=3)}")
    for n in (1, 2, 4, 8, 16, 64):
        got_x, got_P = path(n)
        diff = np.abs(got_x - fine_x) / std
        k, i = np.unravel_index(np.argmax(diff), diff.shape)
        print(f"   {n:3} integration steps: largest difference {diff.max():.1e} of a standard deviation "
              f"(call {k}, state {i}); in the angular velocity of the arm {np.abs(got_x - fine_x)[:, 2].max():.1e} rad/s")
