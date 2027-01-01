"""Solve again the saved failing solve of a case with given IPOPT options, writing IPOPT's iteration log."""
import sys, pickle, json
import numpy as np
import casadi as ca
case, tag, extra = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
which = sys.argv[4] if len(sys.argv) > 4 else "warm"       # base options: warm or cold
d = pickle.load(open(case, "rb"))
bad = d["solves"][-1]
base = dict(d["library"][which]["ipopt"])
opts = base | dict(print_level=5, output_file=case.replace(".pkl", f".{tag}.txt"), file_print_level=5, max_iter=300) | extra
opts["print_level"] = 0
s = ca.nlpsol("s", "ipopt", d["library"]["path"], {"print_time": False, "ipopt": opts})
inp = dict(bad["inputs"])
if which == "cold" and "--keep-duals" not in sys.argv:
    inp = {k: v for k, v in inp.items() if not k.startswith("lam")}
sol = s(**inp)
st = s.stats()
print(f"{tag}: {st['return_status']}, {st['iter_count']} iterations, cost {float(sol['f']):.3f}")
pickle.dump({k: np.asarray(sol[k]).ravel() for k in ("x", "lam_g", "lam_x", "f", "g")} | dict(status=st["return_status"]),
            open(case.replace(".pkl", f".{tag}.sol"), "wb"))
