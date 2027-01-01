"""The Gauss-Newton QPs of the recorded OCPs, for CasADi's HPIPM: which options exist, and why some are reported as not converged"""
import sys, time, pickle; import numpy as np, casadi as ca; S="/tmp/claude-1000/s/732038436774/scratchpad"; sys.path.insert(0, S+"/after")
import config as c, control
C=c.NMPC; N=100; T=.005; d=np.load(S+"/ac/ipopt.npz"); W=d["w"]; m=4*N+4
F=control._over_a_period(T,3,C["friction_arm"],C["friction_pend"]); x,u=ca.MX.sym("x",4),ca.MX.sym("u"); v=ca.vertcat(x,u)
lin=ca.Function("lin",[x,u],[F(x,u),ca.densify(ca.jacobian(F(x,u),v))]).map(N)
P,_=control._terminal(T,3,C["friction_arm"],C["friction_pend"],(C["q_arm"],C["q_pendulum"],0,0),C["r"],C["r_change"],C["u_min"],C["u_max"],C["rate"],False)
xs=ca.SX.sym("x",5); z=ca.vertcat(xs,ca.SX.sym("u")); w=np.sqrt(2*T*np.array([C["q_pendulum"]]*2+[C["q_arm"]]*2+[C["r"],C["r_change"]]))
y=w*ca.vertcat(ca.sin(xs[1]),1+ca.cos(xs[1]),ca.sin(xs[0]),1-ca.cos(xs[0]),z[5],z[5]-xs[4]); J=ca.jacobian(y,z); stage=ca.Function("stage",[z],[ca.densify(J.T@J),J.T@y]).map(N)
r=ca.vertcat(ca.sin(xs[0]),-ca.sin(xs[1]),xs[2:],1-ca.cos(xs[0]),1+ca.cos(xs[1])); We=np.zeros((7,7)); We[:5,:5]=2*P; We[5,5]=2*P[0,0]; We[6,6]=2*P[1,1]; Je=ca.jacobian(r,xs); end=ca.Function("end",[xs],[ca.densify(Je.T@We@Je),Je.T@We@r])
nz=6*N+5; hs=ca.diagcat(*[ca.Sparsity.dense(6,6)]*N,ca.Sparsity.dense(5,5)); rows,cols=[],[]
for k in range(N):
    for i in range(4): rows+=[5*k+i]*5; cols+=[6*k+j for j in (0,1,2,3,5)]
    rows+=[5*k+4]; cols+=[6*k+5]; rows+=[5*k+i for i in range(5)]; cols+=[6*k+6+i for i in range(5)]
sa=ca.Sparsity.triplet(5*N,nz,rows,cols); ind=sa.get_triplet()
make=lambda **o: ca.conic("qp","hpipm",dict(h=hs,a=sa),dict(N=N,nx=[5]*(N+1),nu=[1]*N+[0],ng=[0]*(N+1),error_on_fail=False,hpipm=o))
def qp_at(k):
    A=np.zeros((5*N,nz)); X,U=W[k-1][:m].reshape(-1,4),W[k-1][m:]; up=np.r_[U,U[-1:]]; Z=np.c_[np.r_[X[1:],X[-1:]],up]; Us=np.r_[U[1:],U[-1:]]; x0=np.r_[W[k][:4],U[0]]
    f,Jx=lin(Z[:-1,:4].T,Us); H,g=stage(np.c_[Z[:-1],Us].T); He,ge=end(Z[-1]); f=np.array(f).T; Jx=np.array(Jx).T.reshape(N,5,4)
    for q in range(N): A[5*q:5*q+4,[6*q+j for j in (0,1,2,3,5)]]=Jx[q].T; A[5*q+4,6*q+5]=1; A[range(5*q,5*q+5),range(6*q+6,6*q+11)]=-1
    b=-(np.c_[f,Us]-Z[1:]).ravel(); lb=np.full(nz,-np.inf); ub=-lb; lb[:5]=ub[:5]=x0-Z[0]; lb[5::6]=-.05-Us; ub[5::6]=.05-Us
    return dict(h=ca.DM(hs,np.r_[np.array(H).ravel("F"),np.array(He).ravel("F")]),g=np.r_[np.array(g).ravel("F"),np.array(ge).ravel()],a=ca.DM(sa,A[ind[0],ind[1]]),lba=b,uba=b,lbx=lb,ubx=ub), Us
if __name__=="__main__":
    for name,value in dict(iter_max=100,alpha_min=1e-12,mu0=1.,tol_stat=1e-8,tol_eq=1e-8,tol_ineq=1e-8,tol_comp=1e-8,res_g_max=1e-8,res_b_max=1e-8,res_d_max=1e-8,res_m_max=1e-8,reg_prim=1e-12,warm_start=0,pred_corr=1,ric_alg=1,cond_pred_corr=1,mode="balance").items():
        try: make(**{name:value}); print(name,"ok",end="; ")
        except RuntimeError as e: print(name,"NO",end="; ")
    print(); qp=make(); QP=[qp_at(k) for k in range(1,600)]; bad=[]
    for i,(q,Us) in enumerate(QP):
        s=qp(**q); st=qp.stats()
        if not st["success"]: bad.append(i); print("OCP",i+1,"t=%.3f"%((i+1)*T),{k:v for k,v in st.items() if not k.startswith("t_") and not k.startswith("n_call")})
    pickle.dump([QP[i] for i in bad],open(S+"/rti/bad.pkl","wb")); print(len(bad),"of",len(QP))
