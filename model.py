"""Furuta pendulum plant: the Quanser QUBE-Servo 2 with its rotary pendulum module.

The equations of motion come from Lagrange's equations, derived symbolically by CasADi from the kinematics of
two rigid bodies with full inertia tensors. This is the general model of Cazzolato & Prime (2011), eq. (19),
plus the motor rotor and hub inertia and a smooth Stribeck friction law on both joints.

State x = [theta, alpha, theta_dot, alpha_dot]:
  theta  arm angle about the upward vertical, counter-clockwise seen from above;
  alpha  pendulum angle about the arm's outward axis (right-hand rule), 0 = hanging down.
Inputs: u, the motor torque on the arm [N m]; d, a disturbance torque on the pendulum's joint [N m], e.g. a tap.
Every function takes the plant's values as `plant`, a dict like config.PLANT, which is the default.
"""
import casadi as ca
import numpy as np

import config as c

q = ca.SX.sym("q", 2)                   # [theta, alpha]
qd = ca.SX.sym("qd", 2)                 # [theta_dot, alpha_dot]
x = ca.vertcat(q, qd)
u = ca.SX.sym("u")
d = ca.SX.sym("d")


def _rot_z(a):
    return ca.blockcat([[ca.cos(a), -ca.sin(a), 0], [ca.sin(a), ca.cos(a), 0], [0, 0, 1]])


def _rot_x(a):
    return ca.blockcat([[1, 0, 0], [0, ca.cos(a), -ca.sin(a)], [0, ca.sin(a), ca.cos(a)]])


def _ddt(expr):
    """Time derivative of an expression in q along the motion: (d expr/dq) qd."""
    return ca.jtimes(expr, q, qd)


def _omega(R):
    """Angular velocity in body axes, from skew(omega) = R^T dR/dt."""
    S = R.T @ ca.reshape(_ddt(ca.reshape(R, 9, 1)), 3, 3)
    return ca.vertcat(S[2, 1], S[0, 2], S[1, 0])


def rod(mass, length):
    """A uniform thin rod pivoted at its end: the distance from the pivot to its centre of mass [m], and its moment of
    inertia about an axis through the centre of mass, across the rod [kg m^2] (along the rod: 0)."""
    return length / 2, mass * length**2 / 12


# Kinematics. Arm axes: x along the arm, z up. Pendulum axes: the arm axes turned by alpha about the arm's x (the
# pivot axis); the pendulum lies along their -z.
R_arm = _rot_z(q[0])
R_pend = R_arm @ _rot_x(q[1])


def _energies(plant, s=1):
    """Kinetic energy (translation of each centre of mass plus rotation about it) and potential energy (gravity, zero
    at the height of the arm), of a pendulum s times as long as the plant's at the same mass: its centre of mass moves
    with s, its inertia with s^2."""
    m_arm, m_pend = plant["m_arm"], plant["m_pend"]
    (d_arm, j_arm), (d_pend, j_pend) = rod(m_arm, plant["l_arm"]), rod(m_pend, plant["l_pend"])
    com_arm = R_arm @ ca.vertcat(d_arm, 0, 0)
    com_pend = R_arm @ ca.vertcat(plant["l_arm"], 0, 0) + R_pend @ ca.vertcat(0, 0, -s * d_pend)
    v_arm, v_pend = _ddt(com_arm), _ddt(com_pend)
    w_arm, w_pend = _omega(R_arm), _omega(R_pend)
    T = (0.5 * plant["j_rotor"] * qd[0]**2
         + 0.5 * m_arm * ca.dot(v_arm, v_arm) + 0.5 * ca.dot(w_arm, ca.DM([0.0, j_arm, j_arm]) * w_arm)
         + 0.5 * m_pend * ca.dot(v_pend, v_pend)
         + 0.5 * ca.dot(w_pend, ca.DM([j_pend, j_pend, 0.0]) * s**2 * w_pend))
    V = c.G * (m_arm * com_arm[2] + m_pend * com_pend[2])
    return T, V


def energy(plant=c.PLANT):
    """CasADi function x -> T + V [J]."""
    return ca.Function("energy", [x], [sum(_energies(plant))])


def points(plant=c.PLANT):
    """CasADi function [theta, alpha] -> the positions [m] of the pendulum's pivot and of its tip; origin on the motor
    axis at the height of the arm, z up."""
    pivot = R_arm @ ca.vertcat(plant["l_arm"], 0, 0)
    return ca.Function("points", [q], [pivot, pivot + R_pend @ ca.vertcat(0, 0, -plant["l_pend"])])


def friction(w, viscous, coulomb, breakaway, w_breakaway):
    """Friction torque [N m] opposing the joint speed w [rad/s]: viscous + Coulomb + Stribeck breakaway peak,
    as in the MathWorks Simscape "Rotational Friction" block. Smooth, so RK4 converges at 4th order once the
    step resolves the Coulomb band |w| < w_breakaway/10. Dissipative when breakaway >= coulomb >= 0 and
    viscous >= 0."""
    w_st = np.sqrt(2) * w_breakaway     # Stribeck velocity threshold
    w_coul = w_breakaway / 10           # Coulomb velocity threshold
    return (np.sqrt(2 * np.e) * (breakaway - coulomb) * ca.exp(-(w / w_st)**2) * w / w_st
            + coulomb * ca.tanh(w / w_coul) + viscous * w)


def dynamics(with_friction, friction_arm=c.FRICTION_ARM, friction_pend=c.FRICTION_PEND, length=False, plant=c.PLANT):
    """CasADi functions of the plant: xdot = f(x, u, d), and P(x, u, d) = [motor power, friction power loss,
    disturbance power]. The arm gets the torque plant["motor"] u. With friction, each joint's friction law takes its
    parameters from friction_arm and friction_pend (dicts like config.FRICTION_ARM; the plant's own by default, the EKF
    passes its model's). With `length`, f takes the pendulum's length factor s (_energies) as a fourth input,
    f(x, u, d, s); without, s = 1.

    Lagrange's equations d/dt(dL/dqd) - dL/dq = Q, solved for the accelerations:
    M(q) qdd = Q + dL/dq - (d/dq dL/dqd) qd, with the mass matrix M = d/dqd dL/dqd.
    """
    tau_f = (ca.vertcat(friction(qd[0], **friction_arm), friction(qd[1], **friction_pend))
             if with_friction else ca.DM.zeros(2))
    tau_m = plant["motor"] * u
    Q = ca.vertcat(tau_m, d) - tau_f    # generalised forces
    s = ca.SX.sym("s") if length else 1
    T, V = _energies(plant, s)
    L = T - V
    dL_dqd = ca.gradient(L, qd)
    M = ca.jacobian(dL_dqd, qd)
    qdd = ca.solve(M, Q + ca.gradient(L, q) - ca.jacobian(dL_dqd, q) @ qd)
    f = ca.Function("f", [x, u, d] + [s] * length, [ca.vertcat(qd, qdd)])
    P = ca.Function("P", [x, u, d], [ca.vertcat(tau_m * qd[0], ca.dot(tau_f, qd), d * qd[1])])
    return f, P


def rk4_step(f, P, dt, substeps, length=False):
    """Builds step(x, u, d) -> (x after dt, [motor work, friction loss, disturbance work] over dt): `substeps`
    classical Runge-Kutta 4 steps of length dt / substeps, with u and d held constant over the whole of dt.

    Integrating the three powers alongside the state makes E(t) - E(0) = motor work + disturbance work -
    friction loss hold to RK4 accuracy. With `length`, for an f(x, u, d, s) of dynamics, step takes s last too.
    """
    s = [ca.SX.sym("s")] * length

    def ode(z):
        return ca.vertcat(f(z[:4], u, d, *s), P(z[:4], u, d))

    h = dt / substeps
    z = ca.vertcat(x, 0, 0, 0)
    for _ in range(substeps):
        k1 = ode(z)
        k2 = ode(z + h / 2 * k1)
        k3 = ode(z + h / 2 * k2)
        k4 = ode(z + h * k3)
        z = z + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return ca.Function("step", [x, u, d, *s], [z[:4], z[4:]])
