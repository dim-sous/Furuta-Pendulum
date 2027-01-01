"""RTI from 90 deg: its plan at some instants; IPOPT started from that plan; and from the straight line at the same state."""
import sys, os; sys.path.insert(0,os.environ["ROOT"]); import numpy as np, casadi as ca, bench, control, config as c; bench.stamp=lambda s: None
kept=[]; one=control._one_iteration
def wrapped(*a):
    f=one(*a)
    def g(w,p): r=f(w,p); kept.append((np.array(w),np.array(p),np.array(r[0]))); return r
    return g
control._one_iteration=wrapped; solvers={}; nlpsol=ca.nlpsol
def spy(n,*a): s=nlpsol(n,*a); solvers[n]=s; return s
ca.nlpsol=spy; r=bench.run(bench.Config(controller="NMPC",sees="EKF",duration=3.0,nmpc_solver="RTI",alpha0=90.0)); print("solvers",list(solvers))
N=100; m=4*(N+1); deg=np.rad2deg; lbx=np.r_[np.full(m,-np.inf),np.full(N,c.NMPC["u_min"])]; ubx=-lbx; z=np.zeros(m); S=solvers["cold"]
def J(w,p): return float(S.oracle()(w,p)[0])
for t in (0.1,0.12,0.15,0.3,0.6,1.0,2.0,2.9):
    w0,p,w=kept[int(round(t/.005))-1]; X=w[:m].reshape(-1,4); U=w[m:]; print(f"t {t}: state th {deg(p[0]):.0f} al {deg(p[1]):.0f}; plan ends th {deg(X[-1,0]):.0f}, al {deg(X[-1,1]):.0f} deg, rates {X[-1,2]:.1f} {X[-1,3]:.1f}; al along it {np.round(deg(X[::20,1])).astype(int)}; inputs at a limit {np.sum(np.abs(U)>.0499)} of 100; cost {J(w,p):.2f}; largest change this iteration {np.abs(w-w0)[4:].max():.1e}")
    for name,x0 in (("from RTI's plan",w),("from the straight line",np.r_[np.linspace(p[:4],[2*np.pi*np.round(p[0]/2/np.pi),np.pi*(2*np.round((p[1]/np.pi-1)/2)+1),0,0],N+1).ravel(),np.zeros(N)])):
        q=S(x0=x0,p=p,lbx=lbx,ubx=ubx,lbg=z,ubg=z); v=np.asarray(q["x"]).ravel(); V=v[:m].reshape(-1,4); print(f"     IPOPT {name}: {S.stats()['return_status']}, {S.stats()['iter_count']} iterations, cost {float(q['f']):.2f}, first input {v[m]:.4f} (RTI {U[0]:.4f}), ends th {deg(V[-1,0]):.0f} al {deg(V[-1,1]):.0f}")
