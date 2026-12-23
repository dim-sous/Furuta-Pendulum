"""State estimation from the encoder angles: a continuous-discrete extended Kalman filter, what the controller
sees in experiments with state="ekf". Sources [n] are the References in METHODS.md."""
import casadi as ca
import numpy as np

import model


def ekf(friction_arm, friction_pend, Q_c, R, P0_std, dt, substeps, disturbance=None):
    """Builds estimator(y, u_prev) -> (x_hat, P, nis, log_p), called once per sample period dt with the encoder
    readings y = [theta, alpha] and the motor torque held over the period that just ended.

    The filter's model is xdot = f(x, u, 0) + L(x) w: the plant's equations of motion with the friction laws
    friction_arm and friction_pend, plus white torque noise w on the arm's and the pendulum's joints, of
    intensity diag(Q_c) [(N m)^2 s]. L = [df/du, df/dd], so w enters exactly as the motor torque and a tap do.
    With `disturbance` = dict(tau, std), the state gains an unknown torque d on the pendulum's joint (a push, e.g.
    a tap), xdot = f(x, u, d) + L w, modelled as a first-order Gauss-Markov process ddot = -d / tau + w_d [31]: a
    push the filter expects to fade with time constant tau [s], of stationary standard deviation std [N m], so
    w_d's intensity is 2 std^2 / tau. This is the disturbance augmentation of offset-free estimation [25, sec. 1.5,
    5.5] with a decaying rather than a random-walk disturbance.

    Predict [18, Alg. 10.24]: from one sample to the next, the estimate z (x, and d if any) and its covariance follow
        dz/dt = g(z, u),    dP/dt = A P + P A^T + G W G^T,    A = dg/dz at the estimate, G = dg/dw,
    integrated together over dt in `substeps` RK4 steps with u held (zero-order hold, as the plant).
    Update: y = H x + v, H = [I 0], v white of covariance diag(R); innovation nu = y - H x, S = H P H^T + diag(R),
    gain K = P H^T S^-1, x_hat = x + K nu, and the covariance in Joseph form P = (I - K H) P (I - K H)^T +
    K diag(R) K^T [32], symmetric and positive definite by construction. nis = nu^T S^-1 nu, the normalised
    innovation squared [20], and log_p = -(nis + log det(2 pi S)) / 2, the reading's log-density under the
    prediction N(H x, S).

    The first call returns the start, x_hat = [y, 0, 0] and P = diag(P0_std)^2 (d: 0, with variance std^2),
    without an update (that would count the first reading twice); its nis and log_p are NaN. x_hat and P returned
    are always the four states' (the controllers see those); d stays inside the filter.
    """
    f, _ = model.dynamics(True, friction_arm, friction_pend)
    n = 4 if disturbance is None else 5
    x, P, u = ca.SX.sym("x", n), ca.SX.sym("P", n, n), ca.SX.sym("u")
    if disturbance is None:
        w = ca.SX.sym("w", 2)                                   # torque noise on the arm's and pendulum's joints
        xdot = f(x, u + w[0], w[1])
        W = ca.diag(ca.DM(Q_c))
    else:
        tau = disturbance["tau"]
        w = ca.SX.sym("w", 3)                                   # ... and the push's own noise
        xdot = ca.vertcat(f(x[:4], u + w[0], x[4] + w[1]), -x[4] / tau + w[2])
        W = ca.diag(ca.DM([*Q_c, 2 * disturbance["std"]**2 / tau]))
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
    H, R = ca.DM.eye(n)[:2, :], ca.diag(ca.DM(R))
    nu = y - H @ x
    S = H @ P @ H.T + R
    K = ca.solve(S.T, H @ P.T).T                                      # K S = P H^T
    I_KH = ca.DM.eye(n) - K @ H
    nis = ca.dot(nu, ca.solve(S, nu))
    update = ca.Function("update", [x, P, y], [x + K @ nu, I_KH @ P @ I_KH.T + K @ R @ K.T, nis,
                                               -(nis + ca.log(ca.det(2 * ca.pi * S))) / 2])

    x_hat, P_hat = None, None

    def estimator(y, u_prev):
        nonlocal x_hat, P_hat
        if x_hat is None:
            x_hat = np.concatenate([y, np.zeros(n - 2)])
            P_hat = np.diag(np.square(list(P0_std) + ([] if disturbance is None else [disturbance["std"]])))
            return x_hat[:4], P_hat[:4, :4], np.nan, np.nan
        x_new, P_new, nis, log_p = update(*predict(x_hat, P_hat, u_prev), y)
        x_hat, P_hat = np.asarray(x_new).ravel(), np.asarray(P_new)
        return x_hat[:4], P_hat[:4, :4], float(nis), float(log_p)

    return estimator
