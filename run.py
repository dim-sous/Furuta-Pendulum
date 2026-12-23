"""The simulation loop, its energy checks and the EKF's consistency tests; bench.py runs them for the Lab, sysid.py and
tune.py for their own simulations."""
import numpy as np
from scipy.stats import chi2

import config as c
import model


def encoder(x):
    """Encoder readings [theta, alpha] of state x: each angle rounded to whole counts of c.ENCODER_RESOLUTION."""
    return c.ENCODER_RESOLUTION * np.round(x[:2] / c.ENCODER_RESOLUTION)


def simulate(x0, t_end, controller, with_friction, dt, substeps, disturbance=lambda t: 0.0, estimate=None,
             friction_arm=c.FRICTION_ARM, friction_pend=c.FRICTION_PEND, plant=c.PLANT):
    """Simulates the pendulum from state x0 for t_end seconds: the plant's values (a dict like config.PLANT) and its
    joints' friction laws are config's by default; the controllers and the EKF never see them.

    controller(t, x) gives the motor torque and disturbance(t) the torque on the pendulum's joint, both every
    sample period dt and held constant until the next sample (zero-order hold); RK4 integrates each period in
    `substeps` steps. The controller sees the true state, or, given an estimator estimate(y, u_prev) ->
    (x_hat, P, nis, log_p) (estimator.py), the estimate made from the encoder readings y.
    Returns times t (n+1), states x (n+1, 4), motor torques u (n), the cumulative motor work and friction loss
    (n+1 each), disturbance torques d (n) and the cumulative disturbance work (n+1), the works integrated
    alongside the state for the energy balance; and, with an estimator, a dict of its estimates x_hat (n, m), covariances
    P (n, m, m) and NIS (n) at each sample, else None: m = 4 states, then the filter's extra ones, if any.
    """
    n = round(t_end / dt)
    if not np.isclose(n * dt, t_end, rtol=1e-12, atol=0):
        raise ValueError(f"t_end = {t_end} s is not a multiple of dt = {dt} s")
    f, P = model.dynamics(with_friction, friction_arm, friction_pend, plant=plant)
    step = model.rk4_step(f, P, dt, substeps)
    t = dt * np.arange(n + 1)
    x = np.empty((n + 1, 4))
    x[0] = x0
    u, d = np.empty(n), np.empty(n)
    work = np.zeros((n + 1, 3))
    x_hat, P, nis = [None] * n, [None] * n, np.empty(n)
    for k in range(n):
        if estimate:
            x_hat[k], P[k], nis[k], _ = estimate(encoder(x[k]), u[k - 1] if k else 0.0)
        u[k] = controller(t[k], x_hat[k] if estimate else x[k])
        d[k] = disturbance(t[k])
        x_next, dwork = step(x[k], u[k], d[k])
        x[k + 1] = np.asarray(x_next).ravel()
        work[k + 1] = work[k] + np.asarray(dwork).ravel()
    estimates = dict(x_hat=np.array(x_hat), P=np.array(P), nis=nis) if estimate else None
    return t, x, u, work[:, 0], work[:, 1], d, work[:, 2], estimates


def energy_checks(x, motor_work, tap_work, friction_loss, plant=c.PLANT):
    """The energy E(t) of states x, the energy balance residual max |E - E(0) - motor work - tap work + friction
    loss|, and the messages of whichever checks fail: the balance holds within c.ENERGY_TOL, and friction never
    adds energy."""
    E = np.asarray(model.energy(plant).map(len(x))(x.T)).ravel()
    residual = np.max(np.abs(E - E[0] - motor_work - tap_work + friction_loss))
    failed = []
    if not residual <= c.ENERGY_TOL:  # written as 'not <=' so that a NaN fails too
        failed.append(f"energy balance off by {residual:.1e} J (tolerance {c.ENERGY_TOL:.0e} J): "
                      "RK4 too coarse for this run, try a larger RK4_SUBSTEPS")
    if np.any(np.diff(friction_loss) < 0):  # each RK4 increment is a sum of tau_f * qd >= 0
        failed.append("friction added energy instead of removing it: the friction law is wrong")
    return E, residual, failed


def consistency(x, estimates):
    """The estimates with their error x_hat - x against the true states x added, and the consistency tests of
    [20, sec. 5.4]: NEES = e^T P^-1 e at each sample, chi-square with 4 degrees of freedom if the filter's
    covariance P is right, and NIS, chi-square with 2 (the measured angles); their two-sided 95% bounds, and the
    fraction of samples inside them, from the second sample (the first has no update). Diagnostics, never failed
    checks: the rounding error is not the white noise the filter assumes. NEES is NaN where P is not a finite,
    positive-definite covariance (a diverged filter), and such samples count as outside."""
    error, P = estimates["x_hat"][:, :4] - x, estimates["P"][:, :4, :4]
    valid = np.all(np.isfinite(P), axis=(1, 2))
    valid[valid] = np.all(np.linalg.eigvalsh(P[valid]) > 0, axis=1)
    nees = np.full(len(error), np.nan)
    e, P = error[valid], P[valid]
    nees[valid] = np.einsum("ki,ki->k", e, np.linalg.solve(P, e[..., None])[..., 0])
    nees_bounds, nis_bounds = (chi2.ppf([0.025, 0.975], df=df) for df in (error.shape[1], 2))
    inside = lambda s, bounds: np.mean((bounds[0] <= s[1:]) & (s[1:] <= bounds[1]))
    return dict(estimates, error=error, nees=nees, nees_bounds=nees_bounds, nis_bounds=nis_bounds,
                nees_inside=inside(nees, nees_bounds), nis_inside=inside(estimates["nis"], nis_bounds))
