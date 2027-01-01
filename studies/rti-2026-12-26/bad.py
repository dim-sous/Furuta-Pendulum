from qp import *; bad=[b[0] for b in pickle.load(open(S+"/rti/bad.pkl","rb"))]
def residuals(q,s):
    h,a,g=q["h"],q["a"],q["g"]; x,lx,la=(np.array(s[k]).ravel() for k in ("x","lam_x","lam_a")); hx=np.array(h@x).ravel(); al=np.array(a.T@la).ravel()
    st=hx+g+al+lx; size=np.max([abs(hx).max(),abs(g).max(),abs(al).max()]); lb,ub=q["lbx"],q["ubx"]; eq=np.array(a@x).ravel()-q["lba"]
    comp=np.maximum(np.where(np.isfinite(ub),np.maximum(lx,0)*(np.where(np.isfinite(ub),ub,0)-x),0),np.where(np.isfinite(lb),np.maximum(-lx,0)*(x-np.where(np.isfinite(lb),lb,0)),0))
    return abs(st).max(),size,abs(eq).max(),abs(comp).max()
print("the largest term in the stationarity condition, and the residuals of HPIPM's answer at its default settings")
for q in bad: s=make()(**q); print("  stationarity %.1e of terms up to %.1e (relative %.0e); dynamics %.1e; complementarity %.1e"%((lambda r:(r[0],r[1],r[0]/r[1],r[2],r[3]))(residuals(q,s))))
for o in ({}, dict(res_g_max=1e-7), dict(res_g_max=1e-6), dict(res_b_max=1e-7), dict(res_d_max=1e-7), dict(res_m_max=1e-7), dict(mode="speed"), dict(mode="balance"), dict(mode="robust"), dict(iter_max=1000)):
    qp=make(**o); out=[]
    for q in bad: s=qp(**q); st=qp.stats(); out.append((st["iter_count"],st["success"]))
    print(o, " ".join(f"{i}{'' if ok else ' no'}," for i,ok in out))
ref=ca.conic("ref","qrqp",dict(h=hs,a=sa),dict(print_iter=False,print_header=False,print_info=False,error_on_fail=False)); q7,q0=make(res_g_max=1e-6),make()
for q in bad:
    b=ref(**q); print("  first input against qrqp: default %.1e, stationarity 1e-6 %.1e N m; whole answer %.1e; qrqp solved: %s"%(abs(float(q0(**q)["x"][5]-b["x"][5])),abs(float(q7(**q)["x"][5]-b["x"][5])),np.abs(np.array(q7(**q)["x"]-b["x"])).max(),ref.stats()["success"]))
