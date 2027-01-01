import pickle, numpy as np
np.set_printoptions(precision=3, suppress=True, linewidth=170)
for n in ("N","A","A2","B"):
    d = pickle.load(open(n+".pkl","rb")); X, U = d["X"], np.array(d["U"]); L = d["solves"]
    dev = np.abs(np.rad2deg(X[:,1] % (2*np.pi)) - 180); J = np.array([l["f"][0] for l in L])
    print("\n==", n, "closest to upright %.1f deg at %.3f s" % (dev.min(), dev.argmin()*.005), "| arm turned %.0f deg" % np.rad2deg(X[-1,0]))
    print("   t    from-upright  arm-vel  pend-vel   u      J*   plan ends at")
    for k in list(range(0,300,20))+[299]:
        w = L[k]["x"][:404].reshape(101,4); e = np.abs(np.rad2deg(w[:,1]%(2*np.pi))-180)
        print("  %.3f  %8.1f  %8.2f %8.2f  %7.4f %8.2f  %6.1f (closest %.1f)" % (k*.005, dev[k], X[k,2], X[k,3], U[k], J[k], e[-1], e.min()))
