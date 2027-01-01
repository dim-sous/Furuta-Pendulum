import os, pickle, numpy as np; Q=os.environ["Q"]; L=lambda s,c,k: pickle.load(open(f"{Q}/perf_{s}_{c}_{k}.pkl","rb"))
def f(r):
    n=r["numbers"]; late=r["J"][-1]-(np.interp(5.0,r["at"],r["J"]) if r["at"][-1]>5 else 0); up=np.pi; x=r["x"]; after=r["t"]>=5.0
    lean=np.rad2deg(np.abs(np.abs((x[after,1]%(2*np.pi)))-np.pi)).max() if after.any() else np.nan
    return dict(J=r["J"][-1], after5=late, good=n.get("upright_for_good",np.nan), arm=n["arm_swing"], lean=lean, end=r["t"][-1])
for c in ("swing","step","tap","long"):
    for s in ("IPOPT","RTI"):
        a=[f(L(s,c,k)) for k in range(5)]; print(f"{c:6s}{s:6s}"+"  ".join(f"{q} {np.mean([v[q] for v in a]):.4f} [{min(v[q] for v in a):.4f}, {max(v[q] for v in a):.4f}]" for q in a[0]), "| failed:", sorted({m[:60] for k in range(5) for m in L(s,c,k)["failed"]}))
for c in ("from90","from120","from150","from170","tap40"):
    for s in ("IPOPT","RTI"): r=L(s,c,0); print(f"{c:8s}{s:6s}"+"  ".join(f"{q} {v:.4f}" for q,v in f(r).items()), "| failed:", [m[:150] for m in r["failed"]])
