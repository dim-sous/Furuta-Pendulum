"""Which files changed together in the pendulum's merged pull requests, and which pull requests added NMPC settings to
the form. Read-only: git log and git diff. Run in the pendulum's repository:  python3 <this file>"""
import collections
import re
import subprocess


def git(*words):
    return subprocess.run(["git", *words], capture_output=True, text=True, check=True).stdout


rows = []
for line in git("log", "--first-parent", "--merges", "--format=%h %s").splitlines():
    commit, subject = line.split(" ", 1)
    number = int(subject.split("#")[1].split()[0])
    files = [f for f in git("diff", "--name-only", f"{commit}^1", commit).split() if f.endswith(".py") and "/" not in f]
    if not files:
        continue                                                # a pull request of documents or tests only
    added = []
    if "bench.py" in files:                                     # a new line of the form that declares an NMPC setting
        diff = git("diff", "-U0", f"{commit}^1", commit, "--", "bench.py")
        new, old = (set(re.findall(rf"^\{sign}\s+(nmpc_\w+) = ", diff, re.M)) for sign in "+-")
        added = sorted(new - old)
    rows.append((number, commit, files, added))

rows.sort()
count = collections.Counter(f for _, _, files, _ in rows for f in files)
print(f"{len(rows)} pull requests changed a Python file of the root. How many changed each file:")
print("  ", ", ".join(f"{name} {n}" for name, n in count.most_common()))
three = [number for number, _, files, _ in rows if {"bench.py", "config.py", "control.py"} <= set(files)]
print(f"bench.py, config.py and control.py changed together in {len(three)}: {three}")
since = [row for row in rows if row[0] >= 17]
print(f"From #17 on, where the form came: {len(since)} pull requests; bench.py changed in "
      f"{sum('bench.py' in files for _, _, files, _ in since)} of them.")
print("Pull requests that added NMPC settings to the form:")
for number, commit, files, added in rows:
    if added:
        print(f"  #{number} ({commit}): {len(added)} new, {', '.join(added)}; files: {', '.join(files)}")
