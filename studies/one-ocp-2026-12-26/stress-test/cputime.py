"""RTI's CPU time on the four cases with the most QP iterations whose first repeat goes through: five identical closed-loop
simulations each, one at a time (made by: job.sh "<case> RTI 0 tag=_t<j>"), the median of each OCP over the five."""
import pickle, sys
import numpy as np
sys.path.insert(0, "."); import cases as K; from words import said
names = list(K.cases(0.129))
print("| case | mean of the medians of each OCP over the five | largest of those medians | medians over 5 ms | mean over one simulation, least to largest | OCPs over 5 ms in one simulation | QP iterations: mean, largest | QP iterations at the medians over 5 ms |")
print("|---|---|---|---|---|---|---|---|")
for i in (25, 18, 15, 14):
    rs = [pickle.load(open(f"out/{i:02d}-RTI-0_t{j}.pkl", "rb")) for j in range(1, 6)]
    W = np.array([r["wall"][1:] for r in rs]); m = np.median(W, axis=0); q = rs[0]["qp"]; k = np.flatnonzero(m > 5)
    print(f"| {i + 1}: {said(names[i])} | {m.mean():.2f} ms | {m.max():.1f} ms | {len(k)} of {len(m)} | {W.mean(axis=1).min():.2f} to {W.mean(axis=1).max():.2f} ms | {100 * np.mean(W > 5, axis=1).min():.1f} to {100 * np.mean(W > 5, axis=1).max():.1f} % | {q.mean():.1f}, {q.max()} | {', '.join(map(str, q[k])) or 'none'} |")
