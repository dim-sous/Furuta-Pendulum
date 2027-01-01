"""Case 24 with one of HPIPM's settings changed: does the closed loop go on? usage: why24c.py "dict(...)" (CasADi's options of hpipm)"""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench, ocp, config as c; bench.stamp = lambda s: None
change = eval(sys.argv[1]); base = c.NMPC["options"]["hpipm"]
c.NMPC["options"] = c.NMPC["options"] | dict(hpipm=base | {k: v for k, v in change.items() if k != "hpipm"} | (dict(hpipm=change["hpipm"]) if "hpipm" in change else {}))
k = dict(controller="NMPC", sees="EKF", nmpc_solver="RTI", duration=1.0, alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=True, tap_size=0.02, tap_time=0.5)
r = bench.run(bench.Config(**k))
print(sys.argv[1], "->", "runs through" if not r.failed_checks else r.failed_checks[0][:90], "| samples", len(r.u))
