"""The names of the stress test's cases in the developer's terms (project-notes' terms.md): one place for the tables and the figures."""


def said(name, symbols=True):
    """The case's name; with `symbols` the angles are theta_1 and theta_2 beside their terms."""
    arm, pendulum = ("angle of the arm θ_1", "angle of the pendulum θ_2") if symbols else ("angle of the arm", "angle of the pendulum")
    for old, new in (("+-", "±"), ("reference: ", "reference of the arm: "), (" per sample", " per sampling time"), ("input rate within", "rate of change of the input within"),
                     ("pendulum within 10 deg of upright, hard, started upright", f"{pendulum} within 10 deg of the unstable equilibrium, hard, started there"),
                     ("pendulum within 10 deg of upright, soft, started upright", f"{pendulum} within 10 deg of the unstable equilibrium, soft, started there"),
                     ("arm within", f"{arm} within"), ("everything at once", "moving reference and every kind of constraint at once"),
                     ("motor 20 %", "motor torque 20 %"), ("tap of", "disturbance of")):
        name = name.replace(old, new)
    return name + (" than in the system model" if "%" in name else "")
