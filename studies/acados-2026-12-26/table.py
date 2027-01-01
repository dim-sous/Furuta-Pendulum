"""Control performance by version and case: mean and spread (largest - smallest) over the repeats"""
import glob, pickle, sys, numpy as np
R = {}
for f in glob.glob("runs/perf_*.pkl"): o = pickle.load(open(f, "rb")); R.setdefault((o["case"], o["version"]), []).append(o)
order = ["ipopt", "sqp", "rti_mirror", "rti_project", "rti_gn", "as_rti_1", "as_rti_2", "as_rti_gn_1", "as_rti_gn_2"]; deg = np.rad2deg
def one(o):
    t, x, J, at, n = o["t"], o["x"], o["J"], o["at"], o["numbers"]; q = {}; done = not o["failed"]
    before = J[np.searchsorted(at, 5.0) - 1] if at[-1] >= 5 else np.nan
    q["J"] = J[-1] if done else np.nan
    if o["case"] in ("step", "tap"): q["J after 5 s"] = J[-1] - before if done else np.nan
    q["upright for good s"] = n.get("upright_for_good", np.nan); q["arm deg"] = n["arm_swing"]
    if o["case"] == "swing" and done:
        q["chatter mN m"] = 1e3 * n.get("chatter", np.nan)
    if o["case"] == "tap": q["lean deg"], q["pendulum back s"] = n.get("tap_swing", np.nan), n.get("tap_recovery", np.nan)
    if o["case"] == "step" and done:
        a = deg(x[t >= 5, 0]); a = a - 360 * np.round((a[-1] - 45) / 360); out = np.flatnonzero(abs(a - 45) > 2); q["arm within 2 deg s"] = (out[-1] + 1) * 1e-3; q["overshoot deg"] = a.max() - 45
        q["lean deg"] = np.max(abs(deg(x[t >= 5, 1]) % 360 - 180))
    q["ends at s"] = t[-1]; return q
for case in ("swing", "step", "tap", "long"):
    print(f"\n{case}")
    for v in order:
        if (case, v) not in R: continue
        rows = [one(o) for o in R[case, v]]; keys = list(dict.fromkeys(k for r in rows for k in r)); bad = sum(bool(o["failed"]) for o in R[case, v]); text = []
        for k in keys:
            a = np.array([r.get(k, np.nan) for r in rows]); a = a[np.isfinite(a)]
            text.append(f"{k} {a.mean():.3f} ({np.ptp(a):.3f})" if len(a) else f"{k} -")
        print(f"  {v:12s} N={len(rows)} failed {bad}: " + ", ".join(text)); 
        if bad: print("       ", [str(o["failed"])[:140] for o in R[case, v] if o["failed"]][0])
