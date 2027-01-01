"""The first OCP of IPOPT at rest from alpha0, for one copy of the code. usage: cold.py root beta alpha0..."""
import sys; root,beta=sys.argv[1],float(sys.argv[2]); sys.path.insert(0,root); import numpy as np, control, config as c
k={k:v for k,v in c.NMPC.items()}; k["terminal"]=dict(weight=beta,constraint=False)
for a in sys.argv[3:]:
    f=control.nmpc(**k|dict(dt=c.DT)); u=f(0.0,np.r_[0,np.deg2rad(float(a)),0,0]); t,took,n,J=f.solves[0]; print(f"  {a}: {'solved' if not f.failures else 'NOT solved'}, {n} iterations, cost {J:.3f}, u {u:.4f}")
