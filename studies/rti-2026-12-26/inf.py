from qp import *; bad=[b[0] for b in pickle.load(open(S+"/rti/bad.pkl","rb"))]; mk=lambda inf,**o: ca.conic("qp","hpipm",dict(h=hs,a=sa),dict(N=N,nx=[5]*(N+1),nu=[1]*N+[0],ng=[0]*(N+1),error_on_fail=False,inf=inf,hpipm=o))
for inf in (1e10,1e9,1e8,1e7,1e6,1e5,1e4):
    q=mk(inf); r=[]
    for b in bad: q(**b); r.append((q.stats()["iter_count"],q.stats()["success"]))
    print(f"no limit passed as {inf:.0e}:", r)
QP=[qp_at(k)[0] for k in range(1,600)]
for inf in (1e8,1e6,1e5):
    for o in ({},dict(mode="speed")):
        q=mk(inf,**o); n,t,u=[],[],[]
        for b in QP: t0=time.perf_counter(); s=q(**b); t.append(time.perf_counter()-t0); n.append((q.stats()["iter_count"],q.stats()["success"])); u.append(np.array(s["x"]).ravel())
        n=np.array(n); t=1e3*np.array(t); u=np.array(u)
        if inf==1e8 and not o: U0=u
        print(f"{inf:.0e} {str(o):18s} not converged {np.sum(n[:,1]==0)} of 599, iterations mean {n[:,0].mean():.1f} largest {n[:,0].max()}; ms mean {t.mean():.2f} median {np.median(t):.2f}; largest difference from the default's answer {np.abs(u-U0).max():.1e}; largest step in a state {np.abs(np.delete(u,np.s_[5::6],1)).max():.0f}")
