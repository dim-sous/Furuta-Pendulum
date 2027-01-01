"""The arm and the pendulum from 90 degrees, at rest: IPOPT and RTI, with and without the terminal cost."""
import os, pickle, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
Q=os.environ["Q"]; L=lambda n: pickle.load(open(f"{Q}/{n}.pkl","rb"))
runs=(("IPOPT, β = 1","r90_1_IPOPT","#2a78d6","-"),("RTI, β = 1","r90_1_RTI","#eb6834","-"),("IPOPT, β = 0","b0_IPOPT_90","#2a78d6",(0,(4,2))),("RTI, β = 0","b0_RTI_90","#eb6834",(0,(1.5,2))))
plt.rcParams.update({"font.size":11,"axes.spines.top":False,"axes.spines.right":False}); f,ax=plt.subplots(2,1,figsize=(8,7),sharex=True)
for name,n,col,ls in runs:
    r=L(n); k=r["t"]<=4
    for a,i in zip(ax,(0,1)): a.plot(r["t"][k][:len(r["x"])],np.rad2deg(r["x"][:,i][k[:len(r["x"])]]),color=col,ls=ls,lw=2,label=name)
for t in (0,360): ax[0].axhline(t,color="#8a8984",lw=1,zorder=0,label="reference of the arm, and one turn on" if t==0 else None)
for t in (-180,): ax[1].axhline(t,color="#8a8984",lw=1,zorder=0,label="upright" if t==-180 else None)
ax[0].set_ylabel("angle of the arm θ₁ [deg]"); ax[1].set_ylabel("angle of the pendulum θ₂ [deg]"); ax[1].set_xlabel("time t [s]")
for a in ax: a.grid(color="#e6e5e0",lw=.7); a.legend(frameon=False,fontsize=9,loc="center left",bbox_to_anchor=(1,.5))
f.tight_layout(); f.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)),"start-at-90.png"),dpi=130)
