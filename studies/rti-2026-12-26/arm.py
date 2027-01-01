import os, pickle, numpy as np; Q=os.environ["Q"]
for s in ("IPOPT","RTI"):
    r=pickle.load(open(f"{Q}/r90_1_{s}.pkl","rb")); print(s,"arm angle [deg] at t:",{t:round(float(np.rad2deg(r["x"][min(int(t*1000),len(r["x"])-1),0])),2) for t in (0.1,0.2,0.5,1,1.5,2,2.5,3,3.5,4)}, "plan cost", {t:round(float(r["cost"][min(int(t*200),len(r["cost"])-1)]),2) for t in (0.1,0.12,0.5,1,2,3,4)})
