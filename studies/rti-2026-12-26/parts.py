"""Where one iteration's time goes: linearization, conversion, HPIPM. One 4 s swing-up."""
import sys, gc, os, time; root=os.environ["ROOT"]; sys.path.insert(0,root); import numpy as np, casadi as ca, bench, control, config as c; bench.stamp=lambda s: None
T=dict(lin=[],qp=[]); it=[]; cpu=[]; one=control._one_iteration
def wrapped(*a):
    f=one(*a)
    def g(w,p): t=time.thread_time(); r=f(w,p); cpu.append(1e3*(time.thread_time()-t)); return r
    return g
control._one_iteration=wrapped
def timed(f,k):
    def g(*a,**kw): t=time.perf_counter(); r=f(*a,**kw); T[k].append(1e3*(time.perf_counter()-t)); return r
    return g
class Q:
    def __init__(s,q): s.q,s.f=q,timed(q,"qp")
    def __call__(s,**k): r=s.f(**k); it.append(s.q.stats()["iter_count"]); return r
    def stats(s): return s.q.stats()
ext,con=ca.external,ca.conic; ca.external=lambda n,l: timed(ext(n,l),"lin") if n=="qp" else ext(n,l); ca.conic=lambda *a: Q(con(*a))
cfg=bench.Config(controller="NMPC",sees="EKF",duration=4.0,nmpc_solver="RTI",alpha0=float(sys.argv[1])); gc.collect(); gc.freeze(); gc.disable(); r=bench.run(cfg)
whole=1e3*r.solve_time[1:]; lin,qp=(np.array(T[k]) for k in ("lin","qp")); it=np.array(it); rest=whole-lin-qp
for n,v in (("whole",whole),("linearization",lin),("HPIPM",qp),("rest",rest),("CPU time",np.array(cpu))): print(f"{n:14s} mean {v.mean():.2f} median {np.median(v):.2f} 99 % {np.quantile(v,.99):.2f} largest {v.max():.2f} ms")
e=whole; print("over 5 ms: elapsed %d, CPU time %d of %d"%((e>5).sum(),(np.array(cpu)>5).sum(),len(e))); print("HPIPM iterations: mean %.1f, largest %d; ms per iteration %.3f; the 5 slowest:"%(it.mean(),it.max(),np.median(qp/it)),[(round(.005*(i+1),3),int(it[i]),round(float(whole[i]),1)) for i in np.argsort(whole)[-5:]])
