"""State estimation from the encoder angles: a continuous-discrete extended Kalman filter, what the controller
sees in runs with sees="EKF". Sources [n] are the References in docs/math.md."""
import casadi as ca
import numpy as np

import model


def ekf(settings, *, friction_arm, friction_pend, dt, substeps):
    """Builds estimator(y, u_prev) -> (x_hat, P, nis, log_p), called once per sample period dt with the encoder
    readings y = [theta, alpha] and the motor torque held over the period that just ended.

    `settings` holds the settings of the form's group "EKF" (bench.settings); a setting is named below without its
    `ekf_`. The object is not called s as the NMPC's is: here s is the pendulum's length factor, as in docs/math.md.

    The filter's model is xdot = f(x, u, 0) + L(x) w: the plant's equations of motion with the friction laws
    friction_arm and friction_pend, plus white torque noise w on the arm's and the pendulum's joints, of
    intensity diag(q_arm, q_pendulum) [(N m)^2 s]. L = [df/du, df/dd], so w enters exactly as the motor torque and a
    tap do.
    With `push` on, the state gains an unknown torque d on the pendulum's joint (a push, e.g. a tap),
    xdot = f(x, u, d) + L w, modelled as a first-order Gauss-Markov process ddot = -d / push_tau + w_d [31]: a push the
    filter expects to fade with time constant push_tau [s], of stationary standard deviation push_std [N m], so w_d's
    intensity is 2 push_std^2 / push_tau. This is the disturbance augmentation of offset-free estimation [25, sec. 1.5,
    5.5] with a decaying rather than a random-walk disturbance.
    With `length` on, the state gains the pendulum's length factor s (its length over the model's, same mass), a
    constant the filter learns: xdot = f(x, u, d, s) + L w, sdot = 0 [32, sec. 13.4], starting at 1 with standard
    deviation length_std. At an equilibrium (at rest, no torque) df/ds = 0: nothing is learnt there. While balancing,
    the readings say little about s, but their rounding, taken for fresh noise at every sample, makes it drift: within
    length_hold [rad] of upright its row of K is set to 0, the Schmidt-Kalman "consider" update [33]. s and its
    variance then stay as they are, and still count in the other states' covariance; the Joseph form below holds for
    any gain.

    Predict [18, Alg. 10.24]: from one sample to the next, the estimate z (x, then d and s if any) and its covariance
    follow
        dz/dt = g(z, u),    dP/dt = A P + P A^T + G W G^T,    A = dg/dz at the estimate, G = dg/dw,
    integrated together over dt in `substeps` RK4 steps with u held (zero-order hold, as the plant).
    Update: y = H x + v, H = [I 0], v white of covariance R = diag(r_arm, r_pendulum) [rad^2]; innovation
    nu = y - H x, S = H P H^T + R, gain K = P H^T S^-1, x_hat = x + K nu, and the covariance in Joseph form
    P = (I - K H) P (I - K H)^T + K R K^T [32], symmetric and positive definite by construction. nis = nu^T S^-1 nu,
    the normalised innovation squared [20], and log_p = -(nis + log det(2 pi S)) / 2, the reading's log-density under
    the prediction N(H x, S).

    The first call returns the start, x_hat = [y, 0, 0] and P = diag(std_angle, std_angle, std_rate, std_rate)^2
    [rad, rad/s] (d: 0, with variance push_std^2; s: 1, with variance length_std^2), without an update (that would
    count the first reading twice); its nis and log_p are NaN. x_hat and P returned are the whole z and its covariance;
    of the extra states only the NMPC's model uses any: s, and d if asked to (nmpc.controller).
    """
    push, learn = settings.ekf_push, settings.ekf_length
    f, _ = model.dynamics(True, friction_arm, friction_pend, length=learn)
    n = 4 + push + learn
    x, P, u = ca.SX.sym("x", n), ca.SX.sym("P", n, n), ca.SX.sym("u")
    w = ca.SX.sym("w", 2 + push)                                # torque noise on the two joints, then the push's own
    d, s = x[4] if push else 0, [x[n - 1]] if learn else []
    xdot = ca.vertcat(f(x[:4], u + w[0], d + w[1], *s), *([-d / settings.ekf_push_tau + w[2]] if push else []),
                      *([0] if learn else []))
    W = ca.diag(ca.DM([settings.ekf_q_arm, settings.ekf_q_pendulum,
                       *([2 * settings.ekf_push_std**2 / settings.ekf_push_tau] if push else [])]))
    start = [0.0, 0.0] + [0.0] * push + [1.0] * learn           # after the two angles
    start_std = [settings.ekf_std_angle, settings.ekf_std_angle, settings.ekf_std_rate, settings.ekf_std_rate,
                 *([settings.ekf_push_std] if push else []), *([settings.ekf_length_std] if learn else [])]
    zero = ca.DM.zeros(w.shape)
    linearised = ca.Function("linearised", [x, u], [ca.substitute(xdot, w, zero),
                                                    ca.substitute(ca.jacobian(xdot, x), w, zero),
                                                    ca.substitute(ca.jacobian(xdot, w), w, zero)])

    def ode(xs, Ps):
        xdot, A, G = linearised(xs, u)
        return xdot, A @ Ps + Ps @ A.T + G @ W @ G.T

    h = dt / substeps
    xs, Ps = x, P
    for _ in range(substeps):
        k1 = ode(xs, Ps)
        k2 = ode(xs + h / 2 * k1[0], Ps + h / 2 * k1[1])
        k3 = ode(xs + h / 2 * k2[0], Ps + h / 2 * k2[1])
        k4 = ode(xs + h * k3[0], Ps + h * k3[1])
        xs = xs + h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
        Ps = Ps + h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
    predict = ca.Function("predict", [x, P, u], [xs, Ps])

    y = ca.SX.sym("y", 2)
    H, R = ca.DM.eye(n)[:2, :], ca.diag(ca.DM([settings.ekf_r_arm, settings.ekf_r_pendulum]))
    nu = y - H @ x
    S = H @ P @ H.T + R
    K = ca.solve(S.T, H @ P.T).T                                      # K S = P H^T
    if learn:
        K[-1, :] = ca.if_else(ca.cos(x[1]) < -np.cos(settings.ekf_length_hold), 0, K[-1, :])
    I_KH = ca.DM.eye(n) - K @ H
    nis = ca.dot(nu, ca.solve(S, nu))
    update = ca.Function("update", [x, P, y], [x + K @ nu, I_KH @ P @ I_KH.T + K @ R @ K.T, nis,
                                               -(nis + ca.log(ca.det(2 * ca.pi * S))) / 2])

    x_hat, P_hat = None, None

    def estimator(y, u_prev):
        nonlocal x_hat, P_hat
        if x_hat is None:
            x_hat, P_hat = np.concatenate([y, start]), np.diag(np.square(start_std))
            return x_hat, P_hat, np.nan, np.nan
        x_new, P_new, nis, log_p = update(*predict(x_hat, P_hat, u_prev), y)
        x_hat, P_hat = np.asarray(x_new).ravel(), np.asarray(P_new)
        return x_hat, P_hat, float(nis), float(log_p)

    return estimator
