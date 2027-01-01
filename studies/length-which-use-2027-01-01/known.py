"""The case with a known answer for the length factor: the system model with the factor s on the pendulum's length is
the system model of a pendulum s times as long at the same mass. Run in the pendulum's repository:
    uv run --no-sync python <this file>
The simulated plant of the form's "Pendulum length" is model.dynamics with that length in its parameters, and the
NMPC's and the EKF's system model with the length factor is model.dynamics with the factor as an input. Here the two
are evaluated with the same friction laws (config.EKF's, so that only the length differs) at 1000 states, inputs and
disturbances drawn once, for the factors 0.7, 1 and 1.3, and the largest difference between the two state derivatives
is printed beside the largest entry of the derivatives themselves.
What it does not hold: that the OCP uses this model with the factor it is given. The pendulum's own test
test_the_ocp_is_the_one_of_the_maths_page holds that, with the factor 1.1."""
import numpy as np

import config as c
import model

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    most = np.array([2 * np.pi, 2 * np.pi, 30.0, 40.0])                         # rad, rad, rad/s, rad/s
    states = rng.uniform(-most, most, (1000, 4))
    inputs = rng.uniform(-c.MAX_TORQUE, c.MAX_TORQUE, 1000)                     # N m
    pushes = rng.uniform(-0.01, 0.01, 1000)                                     # N m, on the pendulum's joint
    laws = c.EKF["friction_arm"], c.EKF["friction_pend"]
    with_factor = model.dynamics(True, *laws, length=True)[0]
    for factor in (0.7, 1.0, 1.3):
        rod = model.dynamics(True, *laws, plant=c.PLANT | dict(l_pend=c.PLANT["l_pend"] * factor))[0]
        ours = np.array([np.asarray(with_factor(x, u, d, factor)).ravel() for x, u, d in zip(states, inputs, pushes)])
        theirs = np.array([np.asarray(rod(x, u, d)).ravel() for x, u, d in zip(states, inputs, pushes)])
        print(f"the factor {factor}: the two state derivatives differ by at most {np.abs(ours - theirs).max():.1e}; "
              f"their largest entry is {np.abs(theirs).max():.1e} (rad/s and rad/s^2)")
    nominal = model.dynamics(True, *laws)[0]
    moved = np.array([np.asarray(with_factor(x, u, d, 1.3)).ravel() - np.asarray(nominal(x, u, d)).ravel()
                      for x, u, d in zip(states, inputs, pushes)])
    print(f"for scale, the factor 1.3 beside the nominal length: they differ by up to {np.abs(moved).max():.1e}")
