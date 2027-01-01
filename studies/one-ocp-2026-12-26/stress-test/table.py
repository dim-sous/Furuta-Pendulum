"""The stress test as a table: per case and solver, stops, when the pendulum is upright, the closed-loop objective."""
import sys, glob, pickle, re, collections; sys.path.insert(0, "/tmp/claude-1000/s/732038436774/scratchpad/stress2")
import numpy as np, cases as K
names = list(K.cases(0.129)); R = collections.defaultdict(list)
for f in sorted(glob.glob("out/*.pkl")):
    m = re.fullmatch(r"out/(\d+)-(IPOPT|RTI)-(\d+)\.pkl", f)
    if m: R[int(m.group(1)), m.group(2)].append(pickle.load(open(f, "rb")))
def upright_from(r, band=10.0, hold=0.5):
    """First time [s] from which the pendulum stays within `band` deg of upright for `hold` s, or None."""
    if not r["n"]: return None
    t, up = r["t"], np.rad2deg(np.abs((r["x"][:, 1] % (2 * np.pi)) - np.pi)); ok = up < band; n = int(hold / 0.005)
    return next((float(t[k]) for k in range(len(t) - n) if ok[k:k + n].all()), None)
def falls(r, band=45.0):
    """Whether the pendulum leaves `band` deg of upright after it was first upright."""
    a = upright_from(r)
    if a is None: return None
    t, up = r["t"], np.rad2deg(np.abs((r["x"][:, 1] % (2 * np.pi)) - np.pi)); return bool(up[t >= a].max() > band)
rows = []
for i, name in enumerate(names):
    row = dict(i=i, name=name)
    for s in ("IPOPT", "RTI"):
        rs = R[i, s]; through = [r for r in rs if r["stop"] is None]
        ups = [upright_from(r) for r in rs]
        row[s] = dict(n=len(rs), stops=[r["stop"] for r in rs if r["stop"] is not None], J=[r["J"] for r in through], rep=[r["repeat"] for r in through],
                      up=[u for u in ups if u is not None], never=sum(u is None for u, r in zip(ups, rs) if r["stop"] is None), fell=sum(bool(falls(r)) for r in through),
                      arm=[r["arm_rms"] for r in through], passed={k: max(r["passed"][k] for r in rs) for k in rs[0]["passed"]},
                      qp=np.mean([r["qp"].mean() for r in rs if len(r["qp"])]) if any(len(r["qp"]) for r in rs) else np.nan, qpmax=max([int(r["qp"].max()) for r in rs if len(r["qp"])], default=0),
                      it=np.mean([r["it"][1:].mean() for r in rs if len(r["it"]) > 1]) if any(len(r["it"]) > 1 for r in rs) else np.nan)
    a, b = row["IPOPT"], row["RTI"]; both = sorted(set(a["rep"]) & set(b["rep"]))
    Ja = np.array([a["J"][a["rep"].index(k)] for k in both]); Jb = np.array([b["J"][b["rep"].index(k)] for k in both])
    row["gap"] = 100 * (Jb.mean() / Ja.mean() - 1) if len(both) else np.nan
    row["pairs"] = (100 * (Jb / Ja - 1)).tolist()
    row["floor"] = 100 * max(np.ptp(Ja), np.ptp(Jb)) / Ja.mean() if len(both) > 1 else np.nan
    rows.append(row)
pickle.dump(rows, open("table.pkl", "wb"))
def cell(s):
    if not s["J"]: return f"stops {len(s['stops'])}/{s['n']} at {min(s['stops']):.2f} s"
    txt = f"{np.mean(s['J']):9.3f} ({np.ptp(s['J']):.3f})"
    if s["stops"]: txt += f", stops {len(s['stops'])}/{s['n']} at {min(s['stops']):.2f} s"
    if s["never"]: txt += f", never upright {s['never']}/{s['n']}"
    return txt
for r in rows:
    a, b = r["IPOPT"], r["RTI"]
    up = lambda s: f"{np.median(s['up']):.2f}" if s["up"] else "-"
    print(f"{r['i']:02d} | {r['name'][:54]:54s} | {cell(a):46s} | {cell(b):46s} | {r['gap']:+8.3f} % | {r['floor']:6.3f} % | upright from {up(a):>5s} / {up(b):>5s} s | QP its {b['qp']:4.1f}, {b['qpmax']:3d} | {'/'.join(f'{v:.2f}' for v in a['passed'].values()) or '-':>9s} {'/'.join(f'{v:.2f}' for v in b['passed'].values()) or '-':>9s}")
