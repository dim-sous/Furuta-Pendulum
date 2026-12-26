"""The energies that model.py writes by hand are those of the rotation matrices (docs/math.md, section 1). A run's
energy balance cannot show a mistake in them: its motion is derived from the same two expressions."""

import casadi as ca
import numpy as np
import pytest

import config as c
import model


def _ddt(expr):
    """Time derivative of an expression in q along the motion: (d expr/dq) qd."""
    return ca.jtimes(expr, model.q, model.qd)


def _omega(R):
    """Angular velocity in body axes, from skew(omega) = R^T dR/dt."""
    S = R.T @ ca.reshape(_ddt(ca.reshape(R, 9, 1)), 3, 3)
    return ca.vertcat(S[2, 1], S[0, 2], S[1, 0])


def _energies_from_rotations(plant, s):
    """model._energies from its definitions: kinetic energy, the translation of each centre of mass plus the rotation
    about it with the full inertia tensor; potential energy, from the height of each centre of mass."""
    m_arm, m_pend = plant["m_arm"], plant["m_pend"]
    (d_arm, j_arm), (d_pend, j_pend) = model.rod(m_arm, plant["l_arm"]), model.rod(m_pend, plant["l_pend"])
    com_arm = model.R_arm @ ca.vertcat(d_arm, 0, 0)
    com_pend = model.R_arm @ ca.vertcat(plant["l_arm"], 0, 0) + model.R_pend @ ca.vertcat(0, 0, -s * d_pend)
    v_arm, v_pend = _ddt(com_arm), _ddt(com_pend)
    w_arm, w_pend = _omega(model.R_arm), _omega(model.R_pend)
    T = (0.5 * plant["j_rotor"] * model.qd[0]**2
         + 0.5 * m_arm * ca.dot(v_arm, v_arm) + 0.5 * ca.dot(w_arm, ca.DM([0.0, j_arm, j_arm]) * w_arm)
         + 0.5 * m_pend * ca.dot(v_pend, v_pend)
         + 0.5 * ca.dot(w_pend, ca.DM([j_pend, j_pend, 0.0]) * s**2 * w_pend))
    V = c.G * (m_arm * com_arm[2] + m_pend * com_pend[2])
    return T, V


@pytest.mark.parametrize("s", [1, 0.7, 1.3])            # the pendulum's length factor
def test_the_energies_by_hand_are_those_of_the_rotation_matrices(s):
    most = np.array([[2 * np.pi], [2 * np.pi], [30.0], [40.0]])                 # rad, rad, rad/s, rad/s
    states = np.random.default_rng(0).uniform(-most, most, (4, 1000))
    by_hand, reference = (
        np.asarray(ca.Function("energies", [model.x], [ca.vertcat(*energies(c.PLANT, s))]).map(1000)(states))
        for energies in (model._energies, _energies_from_rotations))
    for ours, theirs in zip(by_hand, reference):        # T, then V
        np.testing.assert_allclose(ours, theirs, rtol=0, atol=1e-12 * np.abs(theirs).max())
