"""Read the stress test: per case, RTI against IPOPT over the repeats. usage: read.py [tag]"""
import sys, glob, pickle, re, collections; sys.path.insert(0, "/tmp/claude-1000/s/732038436774/scratchpad/stress2")
import numpy as np, cases as K
tag = sys.argv[1] if len(sys.argv) > 1 else ""
R = collections.defaultdict(list)
for f in sorted(glob.glob("out/*.pkl")):
    m = re.fullmatch(r"out/(\d+)-(IPOPT|RTI)-(\d+)(.*)\.pkl", f)
    if m and m.group(4) == tag:
        R[int(m.group(1)), m.group(2)].append(pickle.load(open(f, "rb")))
names = list(K.cases(0.129)); rows = []
def lean(r, since=2.0):
    """The pendulum's largest angle from upright [deg] from `since` s on (from 1 s on where it starts upright)."""
    if not r["n"]: return np.nan
    t, up = r["t"], np.rad2deg(np.abs((r["x"][:, 1] % (2 * np.pi)) - np.pi)); sel = t >= since
    return float(up[sel].max()) if sel.any() else np.nan
def summary(rs):
    J = np.array([r["J"] for r in rs]); stops = [r["stop"] for r in rs if r["stop"] is not None]
    ok = [r for r in rs if r["stop"] is None]
    return dict(n=len(rs), J=J.mean() if not stops else np.nan, Js=J.max() - J.min() if not stops else np.nan, stands=sum(r["stop"] is None and lean(r) < 45 for r in rs), lean=max(lean(r) for r in rs), stops=stops,
                arm=np.mean([r["arm_rms"] for r in ok]) if ok else np.nan, armmax=max([r["arm_max"] for r in ok]) if ok else np.nan,
                passed={k: max(r["passed"][k] for r in rs) for k in rs[0]["passed"]}, upass=max(r["u_passed"] for r in rs), rpass=max(r["rate_passed"] for r in rs),
                wall=np.mean([r["wall"][1:].mean() for r in rs if len(r["wall"]) > 1]), it=np.mean([r["it"][1:].mean() for r in rs if len(r["it"]) > 1]),
                itmax=max([r["it"][1:].max() for r in rs if len(r["it"]) > 1], default=np.nan),
                qp=np.mean([r["qp"].mean() for r in rs if len(r["qp"])]) if any(len(r["qp"]) for r in rs) else np.nan, qpmax=max([r["qp"].max() for r in rs if len(r["qp"])], default=0),
                up=[r["first_upright"] for r in rs])
print(f"{'case':58s} | {'IPOPT: J (spread)':>22s} stands stops | {'RTI: J (spread)':>22s} stands stops | {'RTI-IPOPT':>9s} {'floor':>7s} | arm rms I/R deg | lean I/R deg | passed I/R deg | QP its mean/max | IPOPT its mean/max")
for i, name in enumerate(names):
    if (i, "IPOPT") not in R or (i, "RTI") not in R:
        continue
    a, b = summary(R[i, "IPOPT"]), summary(R[i, "RTI"])
    gap = 100 * (b["J"] - a["J"]) / a["J"]; floor = 100 * max(a["Js"], b["Js"]) / a["J"] if a["n"] > 1 else np.nan
    f = lambda s: f"{s['J']:12.3f} ({s['Js']:7.3f})" if not np.isnan(s["J"]) else f"{'stopped':>22s}"
    st = lambda s: ",".join(f"{t:.2f}" for t in s["stops"]) or "-"
    ps = lambda s: "/".join(f"{v:.2f}" for v in s["passed"].values()) or "-"
    print(f"{i:02d} {name[:55]:55s} | {f(a)} {a['stands']}/{a['n']} {st(a):>10s} | {f(b)} {b['stands']}/{b['n']} {st(b):>10s} | {gap:8.3f}% {floor:6.3f}% | {a['arm']:6.2f} {b['arm']:6.2f} | {a['lean']:5.1f} {b['lean']:5.1f} | {ps(a):>9s} {ps(b):>9s} | {b['qp']:5.1f} {b['qpmax']:3d} | {a['it']:5.1f} {a['itmax']:5.0f}")
    rows.append((i, name, a, b, gap, floor))
pickle.dump(rows, open(f"summary{tag}.pkl", "wb"))
