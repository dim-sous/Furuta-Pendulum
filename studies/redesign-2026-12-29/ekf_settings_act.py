"""Does each of the EKF's 12 settings act in the comparison simulation `swing-ekf-all`? It is simulated once, and once
more for each setting with that one setting back at its default; the largest difference of the estimates between the
two is printed. Run in the pendulum's repository, one process at a time:
    uv run --no-sync python <this file> <folder to save them in>"""
import json
import subprocess
import sys

import numpy as np

out = sys.argv[1]
BASE = dict(sees="EKF", duration=3, l_pend=0.14, tap_size=0.004, tap_time=2,
            ekf_q_arm=5e-9, ekf_q_pendulum=2e-9, ekf_r_arm=1.2e-6, ekf_r_pendulum=6e-7, ekf_std_angle=0.002,
            ekf_std_rate=0.6, ekf_push="true", ekf_push_tau=0.08, ekf_push_std=0.004, ekf_length="true",
            ekf_length_std=0.2, ekf_length_hold=35)
BEHIND = dict(ekf_push=("ekf_push_tau", "ekf_push_std"), ekf_length=("ekf_length_std", "ekf_length_hold"))


def simulate(name, settings):
    done = subprocess.run(["uv", "run", "--no-sync", "furuta", "run", "simulation", "--name", name, "--out-dir", out,
                           *(word for key, value in settings.items() for word in ("--set", f"{key}={value}"))],
                          capture_output=True, text=True)
    if done.returncode:
        print(name, "exit", done.returncode, done.stderr.strip()[-400:])
    return json.load(open(f"{out}/simulation/{name}.json"))


base = simulate("ekf-all", BASE)
numbers = base["numbers"]
print("the candidate: failed checks", numbers.get("failed_checks"), "; first within 2 deg at", numbers.get("first_upright"),
      "s; upright for good at", numbers.get("upright_for_good"), "s; length factor at the end", numbers.get("length"))
alpha = np.rad2deg(np.asarray(base["x"])[:, 1])
away = np.abs(180 - np.abs(alpha))           # degrees from the unstable equilibrium
print(f"degrees from the unstable equilibrium: from {away.max():.1f} down to {away.min():.3f}; samples outside 35 deg: "
      f"{np.mean(away > 35):.0%}, between 20 and 35 deg: {np.mean((away > 20) & (away <= 35)):.1%}, inside 20 deg: "
      f"{np.mean(away <= 20):.0%}")
series = ("x_hat", "d_hat", "length", "length_std", "nis")
for name in [k for k in BASE if k.startswith("ekf_")]:
    changed = {k: v for k, v in BASE.items() if k != name and k not in BEHIND.get(name, ())}
    other = simulate(f"ekf-all-but-{name}", changed)
    moved = {}
    for key in series:
        if base.get(key) is not None and other.get(key) is not None:
            a, b = np.asarray(base[key], dtype=float), np.asarray(other[key], dtype=float)
            n = min(len(a), len(b))
            moved[key] = float(np.nanmax(np.abs(a[:n] - b[:n])))
    print(f"{name:18} back at its default: " + ", ".join(f"{k} moves by {v:.3g}" for k, v in moved.items()))
