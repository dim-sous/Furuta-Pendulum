import os, pickle, numpy as np; Q=os.environ["Q"]; L=lambda s: pickle.load(open(f"{Q}/r90_1_{s}.pkl","rb")); i,r=L("IPOPT"),L("RTI")
du=np.abs(i["u"][::5]-r["u"][::5]); k=int(np.argmax(du>1e-3)); print(f"inputs differ by more than 1e-3 N m first at t = {.005*k:.3f} s; before it at most {du[:k].max():.1e}")
b=[j for j in np.where(i["it"]>60)[0] if j]; print("IPOPT's OCPs after the first with over 60 iterations:", [(round(.005*j,3),int(i["it"][j])) for j in b])
for j in range(k-3,k+4): print(f"  t {.005*j:.3f}: plan cost IPOPT {i['cost'][j]:.3f} ({int(i['it'][j])} iterations), RTI {r['cost'][j]:.3f}; angle {np.rad2deg(i['x'][5*j,1]):.1f} / {np.rad2deg(r['x'][5*j,1]):.1f}, u {i['u'][5*j]:.4f} / {r['u'][5*j]:.4f}")
