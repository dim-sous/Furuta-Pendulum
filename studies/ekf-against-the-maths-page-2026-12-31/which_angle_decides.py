"""At each update step of the record of the prototype: how far from the unstable equilibrium are the angle of the
pendulum of the predicted estimate, of the updated estimate and of the measurement? An angle of the Schmidt-Kalman update
between the first and the other two at one update step lets the test tell which of the three decides. Read from the
filter written out (prototype.reference), with the length factor estimated.
    PYTHONPATH=.:S uv run --no-sync python S/which_angle_decides.py estimator.py"""
import sys

import numpy as np

sys.argv = [sys.argv[0], sys.argv[1]]
import prototype as p


def away(angle):
    """Degrees from the unstable equilibrium, modulo a turn."""
    return np.rad2deg(abs(np.angle(np.exp(1j * (angle - np.pi)))))


y, u, x = p.record(p.START, p.N, p.DT, seed=1)
print(f"angle of the Schmidt-Kalman update in the prototype: {p.VALUES['ekf_length_hold']} deg")
for push in (False, True):
    start, step = p.reference(push, True, p.DT, p.SUBSTEPS, "casadi")
    z, P = start(y[0])
    print(f"disturbance estimated: {push}. Update step, then degrees from the unstable equilibrium of the predicted "
          "estimate, of the updated estimate and of the measurement, then whether the length factor is not corrected")
    for k in range(1, p.N + 1):
        z, P, nis, log_p, held = step(z, P, u[k - 1], y[k])
        print(f"   {k:2}  {away(step.predicted):8.4f}  {away(z[1]):8.4f}  {away(y[k, 1]):8.4f}   {held}")
