"""HPIPM's stand-in for "no bound": the first repeat of every case with RTI, at config's 1e6 and at 1e5
(made by: job.sh "<case> RTI 0 inf=1e5 tag=_inf5")."""
import pickle, sys
import numpy as np
sys.path.insert(0, "."); import cases as K; from words import said
names = list(K.cases(0.129)); same = []
J = lambda r: f"{r['J']:.3f}" + ("" if r["stop"] is None else " until its stop")
print("| # | case | J with 1e6 | J with 1e5 | 1e5 against 1e6 | inputs apart, at most | stops with 1e6 | stops with 1e5 |"); print("|---|---|---|---|---|---|---|---|")
for i, name in enumerate(names):
    a = pickle.load(open(f"out/{i:02d}-RTI-0.pkl", "rb")); b = pickle.load(open(f"out/{i:02d}-RTI-0_inf5.pkl", "rb"))
    n = min(len(a["u"]), len(b["u"])); du = np.abs(a["u"][:n] - b["u"][:n]).max() if n else np.nan
    both = a["stop"] is None and b["stop"] is None
    if a["stop"] != b["stop"] or (both and abs(b["J"] / a["J"] - 1) > 2e-4):
        print(f"| {i + 1} | {said(name)} | {J(a)} | {J(b)} | {f'{100 * (b['J'] / a['J'] - 1):+.3f} %' if both else ''} | {1e3 * du:.2f} mN m | {f'at {a["stop"]:.3f} s' if a['stop'] is not None else 'none'} | {f'at {b["stop"]:.3f} s' if b['stop'] is not None else 'none'} |")
    else:
        same.append((i, 100 * (b["J"] / a["J"] - 1) if both else 0.0, du))
print(f"\nThe other {len(same)} cases: the same stops; J within {max(abs(s[1]) for s in same):.3f} %; inputs apart by at most {1e3 * np.nanmax([s[2] for s in same]):.1f} mN m.")
qa = np.concatenate([pickle.load(open(f"out/{i:02d}-RTI-0.pkl", "rb"))["qp"] for i in range(57)]); qb = np.concatenate([pickle.load(open(f"out/{i:02d}-RTI-0_inf5.pkl", "rb"))["qp"] for i in range(57)])
print(f"QP iterations over all cases: mean {qa.mean():.2f} with 1e6, {qb.mean():.2f} with 1e5.")
