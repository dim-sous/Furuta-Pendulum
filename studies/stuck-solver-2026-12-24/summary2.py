import pickle, sys, numpy as np
folder = sys.argv[1]; reps = range(3) if folder == "runs2" else [None]
for c in ("A", "A2", "B", "N"):
    for s in ("base", "ref", "tail", "sim", "cont", "fresh"):
        cells, rounds, big, extra, up, n = [], [], [], [], [], 0
        for k in reps:
            try: d = pickle.load(open(f"{folder}/{c}_{s}" + (f"_{k}" if k is not None else "") + ".pkl", "rb"))
            except Exception: cells.append("(missing)"); continue
            n += 1; log = d["log"]; r = np.array([l["rounds"] for l in log]); subs = np.array([l["subs"] for l in log])
            fail = [f for f in d["failed"] if "NMPC" in f]
            cells.append(fail[0].split("t = ")[1].split(" s")[0] if fail else "-")
            dev = np.rad2deg(np.abs((d["x"][:, 1] % (2 * np.pi)) - np.pi))
            up.append("up" if (not fail and dev[-1] <= 2) else f"{dev[-1]:.0f}")
            rounds.append(int(r[1:].sum())); big.append(int((r[1:] > 50).sum())); extra.append(int((subs - 1).sum()))
        if n: print(f"{c:3s} {s:6s} failed solve at [s]: {' / '.join(cells):24s} pendulum at the end [deg from upright or up]: {' / '.join(up):18s} "
                    f"rounds after the first solve: {' / '.join(map(str, rounds)):20s} solves over 50 rounds: {' / '.join(map(str, big)):10s} extra solves: {' / '.join(map(str, extra))}")
