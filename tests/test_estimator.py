"""The EKF takes its settings as in a run, through the form (bench.settings): every one of them must be read."""

import bench
import config as c
import estimator


def test_every_setting_of_the_ekf_is_read():
    """A setting that is declared on the form and that nothing reads would be typed there and change nothing, without a
    word. The EKF is built with both of its switches on; each setting that it reads is noted."""
    read = set()

    class Noting:
        def __init__(self, held):
            self.held = held

        def __getattr__(self, name):
            read.add(name)
            return getattr(self.held, name)

    held = bench.settings(bench.Config(sees="EKF", ekf_push=True, ekf_length=True), "EKF")
    estimator.ekf(Noting(held), friction_arm=c.EKF["friction_arm"], friction_pend=c.EKF["friction_pend"], dt=c.DT,
                  substeps=c.RK4_SUBSTEPS)
    never = sorted(set(vars(held)) - read)
    assert not never, f"declared in the form's group EKF and never read by estimator.py: {never}"
