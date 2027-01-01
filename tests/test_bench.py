"""The simulation plugs into RunLab: its settings build the Lab's form, and its runs load and draw every chart, the scene
and the messages. Three short runs: the EKF with everything it can estimate, a tap and a changed plant; and two taps so
large that a check fails, one the energy balance, one a state that blows up: both must still be saved and say so. The
NMPC is left out, a choice made when its first run compiled for 2 minutes and took 2 GB; now it is 3 s and 0.2 GB."""

import numpy as np
import pytest
from runlab import with_overrides
from runlab.cli import main
from runlab.testing import check_project

import bench

RUNS = {
    "ekf": ["ekf_push=true", "ekf_length=true", "tap_size=0.005", "l_pend=0.15", "motor=0.9", "theta_ref=5"],
    "unbalanced": ["controller=PID", "tap_size=5"],
    "blown-up": ["controller=PID", "tap_size=1e6"]}


def test_the_simulation_plugs_into_the_bench(tmp_path):
    for name, settings in RUNS.items():
        settings = ["sees=EKF", "alpha0=170", "duration=0.2", "tap_time=0.1", *settings]
        main(["run", "simulation", "--name", name, "--out-dir", str(tmp_path),
              *(word for setting in settings for word in ("--set", setting))])
    paths = {name: tmp_path / "simulation" / f"{name}.json" for name in RUNS}
    # RunLab reads the imports of every Python file under the folders it is given, and it is given all of the
    # repository but `studies/`: those scripts are dated records and stay as they ran, and seven of them read RunLab's
    # internals of their day (`studies/redesign-2026-12-29/`), which RunLab refuses in a project's code. The root's
    # own files are gathered as links, because RunLab takes folders.
    own = tmp_path / "own"
    own.mkdir()
    for path in bench.ROOT.glob("*.py"):
        (own / path.name).symlink_to(path)
    folders = [p for p in bench.ROOT.iterdir() if p.is_dir() and p.name != "studies" and not p.name.startswith(".")]
    check_project(runs=list(paths.values()), sources=[own, *folders])
    said = {name: [m.text for m in bench.Record.load(path).messages()] for name, path in paths.items()}
    assert not said["ekf"]
    assert "energy balance off" in said["unbalanced"][0]
    assert "blew up" in said["blown-up"][0]


def _run(**settings):
    return bench.run(with_overrides(bench.Config(), [(key, str(value)) for key, value in settings.items()]))


@pytest.mark.parametrize("start", [0.0, 0.1, 0.4])      # 0.1 + 0.02 and 0.4 + 0.02 round up, above their sample
def test_a_tap_lasts_as_long_as_its_setting_says(start):
    record = _run(tap_size=0.001, tap_time=start, duration=0.5)
    assert np.count_nonzero(record.d) == 20
    assert record.t[np.flatnonzero(record.d)[0]] == pytest.approx(start)


def test_a_tap_between_two_samples_is_refused():
    with pytest.raises(ValueError, match="not a multiple"):
        _run(tap_size=0.001, tap_length=0.0005)


def test_the_arm_goes_to_its_reference_from_the_step_on():
    record = _run(controller="PID", alpha0=180, theta_ref=30, theta_ref_time=0.5, duration=4)
    assert np.max(np.abs(record.x[record.t <= 0.5, 0])) < 1e-6
    assert np.rad2deg(record.x[-1, 0]) == pytest.approx(30, abs=1)
    assert record.numbers["upright_for_good"] == 0          # the pendulum's lean for the step is no failure to settle


def test_a_run_that_blows_up_is_not_upright_for_good():
    numbers = _run(controller="PID", alpha0=179, duration=0.2, tap_size=1e200, tap_time=0.1).numbers
    assert numbers["first_upright"] == 0
    assert not {"upright_for_good", "chatter", "tap_swing", "tap_recovery"} & set(numbers)


def test_a_run_that_blows_up_at_once_is_kept_and_drawn(tmp_path):
    settings = ["controller=PID", "sees=EKF", "ekf_length=true", "duration=0.05", "tap_time=0", "tap_size=1e200"]
    main(["run", "simulation", "--name", "at-once", "--out-dir", str(tmp_path),
          *(word for setting in settings for word in ("--set", setting))])
    record = bench.Record.load(tmp_path / "simulation" / "at-once.json")
    assert "blew up" in record.failed_checks[0]
    assert record.series()


def test_the_scene_keeps_one_scale():
    """Issue #25: scaled again at every frame, the pendulum grew as it went up, out of the picture."""
    scene = _run(controller="PID", alpha0=180, duration=0.1, l_pend=0.3).figures()[0].figure["layout"]["scene"]
    assert scene["aspectmode"] == "manual"
    per_metre = [scene["aspectratio"][axis] / np.ptp(scene[f"{axis}axis"]["range"]) for axis in "xyz"]
    assert per_metre == pytest.approx([per_metre[0]] * 3)


def test_an_angle_limit_of_the_nmpc_can_be_left_empty():
    limited = with_overrides(bench.Config(), [("controller", "NMPC"), ("nmpc_theta_max", "60")])
    assert with_overrides(limited, [("nmpc_theta_max", "none")]).nmpc_theta_max is None


def test_a_group_that_the_form_does_not_have_is_refused():
    """A block asks for its settings by the name of its group: a misspelt name must not hand it an empty object."""
    with pytest.raises(ValueError, match="no group 'NMCP'"):
        bench.settings(bench.Config(), "NMCP")
