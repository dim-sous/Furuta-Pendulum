"""Medians over the five identical simulations, OCP by OCP; the first OCP apart."""
import os, pickle, numpy as np; Q=os.environ["Q"]
for s in ("IPOPT","RTI"):
    for c in ("tap","step"):
        r=[pickle.load(open(f"{Q}/time_{s}_{c}_{k}.pkl","rb")) for k in range(5)]; assert all(np.array_equal(r[0]["u"],x["u"]) for x in r), "not identical"
        w=np.array([x["wall"] for x in r]); m=np.median(w,0)[1:]; over=(w[:,1:]>5).sum(0)
        print(f"{s:6s}{c:5s} first {np.median(w[:,0]):.0f} ms; after it, median of 5: mean {m.mean():.2f}, 99 % below {np.quantile(m,.99):.2f}, largest {m.max():.2f} ms at t = {.005*(m.argmax()+1):.3f} s, over 5 ms {100*np.mean(m>5):.1f} %; single simulations: largest {w[:,1:].max():.1f} ms, OCPs over 5 ms in 1, 2, 3+ of them: {(over==1).sum()}, {(over==2).sum()}, {(over>2).sum()}")
