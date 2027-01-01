"""Checks 2, 3 and 4 of the design page, on a copy of the built code outside the repository. Each mistake of prototype.py
is made, one at a time, in the copy's estimator.py, and the built tests are run in the copy: the new test, and beside it
the tests that there were before and that use the estimator. Then the refusal is taken out of bench.settings, and the
angle of the hold in the new test is set to 35 deg. From the pendulum's folder:
    PYTHONPATH=.:S uv run --no-sync python S/breaks.py . <a scratch folder> > S/breaks.log"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

repo, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.argv = [sys.argv[0], str(repo / "estimator.py")]
from labels import LABELS
from prototype import MISTAKES

NEW = "tests/test_estimator.py::test_the_ekf_is_the_one_of_the_maths_page"
BEFORE = ["tests/test_bench.py", "tests/test_estimator.py::test_every_setting_of_the_ekf_is_read",
          "--deselect", "tests/test_bench.py::test_a_group_that_the_form_does_not_have_is_refused"]
copy, python = work / "copy", repo / ".venv/bin/python"
env = os.environ | dict(PYTHONPATH=str(copy), PYTHONDONTWRITEBYTECODE="1", COLUMNS="400")


def run(*args):
    return subprocess.run([python, *args], cwd=copy, env=env, capture_output=True, text=True).stdout


def tests(*which):
    """(the last line of pytest's output, its lines of failed tests)"""
    out = run("-m", "pytest", "-q", "-rf", "-p", "no:cacheprovider", *which).strip().splitlines()
    return out[-1], [line for line in out if line.startswith("FAILED")]


def edit(path, old, new):
    text = (copy / path).read_text()
    assert text.count(old) == 1, (path, old, text.count(old))
    (copy / path).write_text(text.replace(old, new))
    return text                                         # as it was, to put back


shutil.rmtree(copy, ignore_errors=True)
files = subprocess.run(["git", "-C", repo, "ls-files", "-co", "--exclude-standard"], capture_output=True, text=True)
for name in files.stdout.splitlines():
    (copy / name).parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(repo / name, copy / name)
shutil.copytree(repo / ".git", copy / ".git")           # a simulation stamps its record with `git rev-parse`
print("the copy as built. The files that the tests import:")
print(run("-c", "import bench, estimator; print(bench.__file__); print(estimator.__file__)").strip())
print("the new test:", tests(NEW)[0], "| the tests there were before, of the bench and of the EKF:", tests(*BEFORE)[0])

print(f"\ncheck 2: each of {len(MISTAKES)} mistakes, made alone in estimator.py")
seen = 0
for working_name, (old, new) in MISTAKES.items():
    built = edit("estimator.py", old, new)
    last, failed = tests(NEW)
    cases = [re.search(r"\[(.*?)\]", line).group(1) for line in failed]
    first = re.sub(r"^.*? - ", "", failed[0])[:150] if failed else "NOT SEEN"
    before = tests(*BEFORE)[0]
    (copy / "estimator.py").write_text(built)
    seen += bool(failed)
    print(f"- {LABELS[working_name]}\n    the new test fails in {len(failed)} of 4 cases ({', '.join(cases)}); first: {first}\n"
          f"    the tests there were before: {before}")
print(f"the new test fails for {seen} of {len(MISTAKES)} mistakes")
print("the copy put back:", tests(NEW)[0])

print("\ncheck 3: the refusal taken out of bench.settings")
built = edit("bench.py", '    if not held:\n        raise ValueError(f"the form has no group {group!r}")\n', "")
print(*tests("tests/test_bench.py::test_a_group_that_the_form_does_not_have_is_refused"), sep="\n")
(copy / "bench.py").write_text(built)

print("\ncheck 4: the angle of the hold set to 35 deg in the new test")
built = edit("tests/test_estimator.py", "length_hold=35.3)", "length_hold=35.0)")
print(*tests(NEW), sep="\n")
(copy / "tests/test_estimator.py").write_text(built)
print("\nthe copy put back, the whole of the two files:", tests("tests/test_estimator.py", "tests/test_bench.py")[0])
