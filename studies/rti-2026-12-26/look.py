import os, pickle, numpy as np; Q=os.environ["Q"]
for c in ("from90_0","from120_0","from150_0","from170_0","tap40_0","long_0","long_1","long_2","long_3"):
    for s in ("IPOPT","RTI"):
        try: r=pickle.load(open(f"{Q}/perf_{s}_{c}.pkl","rb"))
        except FileNotFoundError: print(c,s,"crashed"); continue
        n=r["numbers"]; print(f"{c:9s} {s:5s} samples {len(r['u'])}, J {r['J'][-1] if len(r['J']) else np.nan:.3f}, for good {n.get('upright_for_good',np.nan):.3f} s, arm swing {n.get('arm_swing',np.nan):.1f}; first iterations {list(r['it'][:4])}, OCP costs {np.round(r['cost'][:4],2)}; {[m[:170] for m in r['failed']]}")
