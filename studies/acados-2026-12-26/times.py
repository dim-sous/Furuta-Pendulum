"""CPU time of each OCP: the median over the identical repeated runs, so an interruption of one run does not count. Also what one run alone shows."""
import glob, pickle, numpy as np
R = {}
for f in glob.glob("runs/time*_*.pkl"): o = pickle.load(open(f, "rb")); R.setdefault((o["case"], o["version"]), []).append(o)
order = ["ipopt", "sqp", "rti_mirror", "rti_project", "rti_gn", "as_rti_1", "as_rti_2", "as_rti_gn_1", "as_rti_gn_2"]
for case in ("swing", "step", "tap", "long"):
    for v in order:
        if (case, v) not in R: continue
        o = R[case, v]; assert all(np.array_equal(p["x"], o[0]["x"], equal_nan=True) for p in o), "runs differ"
        W = np.array([p["wall"] for p in o])[:, 1:]; F = 1e3 * np.array([p["more"][:, 1] for p in o])[:, 1:]; m = np.median(W, 0); at = o[0]["at"][1:len(m) + 1]; k = np.argmax(m)
        print(f"{case:6s} {v:12s} runs {len(o)}, OCPs {len(m)}: mean {m.mean():5.2f}, largest {m.max():5.1f} ms (t = {at[k]:.3f} s), over 5 ms {100 * np.mean(m > 5):5.1f} %; feedback mean {np.median(F, 0).mean():.2f}, largest {np.median(F, 0).max():.2f}; single runs: largest {np.round(W.max(1), 1)}, over 5 ms {np.round(100 * np.mean(W > 5, 1), 1)} %")
