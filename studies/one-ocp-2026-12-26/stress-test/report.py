"""The stress test's tables as markdown, from table.pkl (table.py) and the saved simulations: no number is typed by hand."""
import pickle, sys, glob
import numpy as np
sys.path.insert(0, "."); import cases as K; from words import said
rows = pickle.load(open("table.pkl", "rb"))
def J(s):
    return f"{np.mean(s['J']):.3f} ({np.ptp(s['J']):.3f})" if s["J"] else "none"
def stops(s):
    out = []
    if s["stops"]: out.append(f"{len(s['stops'])} of {s['n']} stop at {min(s['stops']):.3f} s" + (f" to {max(s['stops']):.3f} s" if max(s["stops"]) - min(s["stops"]) > 1e-9 else ""))
    return "; ".join(out) or "none"
def up(s):
    """From when theta_2 stays within 10 deg of the unstable equilibrium for 0.5 s: the median over the repeats."""
    return f"{np.median(s['up']):.2f} s" if s["up"] else ("never" if s["never"] else "stops before")
print("| # | case | J with IPOPT | J with RTI | RTI against IPOPT | floor | θ_2 near the unstable equilibrium from: IPOPT, RTI | IPOPT: stops | RTI: stops | QP iterations: mean, largest |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in rows[:33]:
    a, b = r["IPOPT"], r["RTI"]
    gap = f"{r['gap']:+.3f} %" if np.isfinite(r["gap"]) else ""
    floor = f"{r['floor']:.3f} %" if np.isfinite(r["floor"]) else ""
    print(f"| {r['i'] + 1} | {said(r['name'])} | {J(a)} | {J(b)} | {gap} | {floor} | {up(a)}, {up(b)} | {stops(a)} | {stops(b)} | {b['qp']:.1f}, {b['qpmax']} |")
print()
print("| # | case | amount by which the true angle passes its bound, at most: IPOPT | RTI |")
print("|---|---|---|---|")
for r in rows[:33]:
    a, b = r["IPOPT"], r["RTI"]
    if a["passed"]:
        f = lambda s: ", ".join(f"{k} {v:.2f} deg" for k, v in s["passed"].items())
        print(f"| {r['i'] + 1} | {said(r['name'])} | {f(a)} | {f(b)} |")
print()
names = list(K.cases(0.129)); L = lambda i, s: pickle.load(open(f"out/{i:02d}-{s}-0.pkl", "rb"))
def near(r):
    if not r["n"]: return None
    t, a = r["t"], np.rad2deg(np.abs((r["x"][:, 1] % (2 * np.pi)) - np.pi)); ok = a < 10; n = 100
    return next((float(t[k]) for k in range(len(t) - n) if ok[k:k + n].all()), None)
def cell(q):
    if q["stop"] is None: return f"{q['J']:.3f}, from {near(q):.2f} s"
    why = q["failed"][0].split("(")[1].split(")")[0] if q["failed"] else ""
    return f"stops at {q['stop']:.3f} s ({why})"
rng = np.random.default_rng(11)
print("| # | θ_1, θ_2 (deg); θ̇_1, θ̇_2 (deg/s) | β = 1: IPOPT | β = 1: RTI | RTI against IPOPT | β = 0: IPOPT | β = 0: RTI | RTI against IPOPT |")
print("|---|---|---|---|---|---|---|---|")
for i in range(12):
    x0 = [float(rng.uniform(-90, 90)), float(rng.uniform(-180, 180)), float(rng.uniform(-180, 180)), float(rng.uniform(-360, 360))]
    out = f"| {i + 1} | {x0[0]:.1f}, {x0[1]:.1f}; {x0[2]:.1f}, {x0[3]:.1f} |"
    for b in (0, 1):
        a, r = L(33 + 2 * i + b, "IPOPT"), L(33 + 2 * i + b, "RTI")
        gap = f"{100 * (r['J'] / a['J'] - 1):+.3f} %" if a["stop"] is None and r["stop"] is None else ""
        out += f" {cell(a)} | {cell(r)} | {gap} |"
    print(out)
