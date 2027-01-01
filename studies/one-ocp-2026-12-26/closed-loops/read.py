import pickle, sys, numpy as np
names = [l.split()[0] for l in open("cases.txt")]
print(f"{'case':20s} {'solver':6s} {'inputs apart':>13s} {'angles apart':>13s} {'cost today':>11s} {'new':>9s}  OCP mean ms today/new  iterations  failed checks today/new")
for name in names:
    for solver in ("IPOPT", "RTI"):
        try:
            a, b = (pickle.load(open(f"out/{w}-{solver}-{name}.pkl", "rb")) for w in ("old", "new"))
        except FileNotFoundError as e:
            print(f"{name:20s} {solver:6s} missing: {e.filename}"); continue
        if "refused" in a or "refused" in b:
            say = lambda r: "refused" if "refused" in r else ("ran: " + ("stands" if abs(np.cos(r["x"][-1, 1]) + 1) < 0.01 and not r["failed"] else f"does not stand; {str(r['failed'])[:90]}"))
            print(f"{name:20s} {solver:6s} today: {say(a)} | new: {say(b)}"); continue
        n = min(len(a["u"]), len(b["u"]))
        if n == 0:
            print(f"{name:20s} {solver:6s} no sample: today {len(a['u'])} samples, {str(a['failed'])[:110]} | new {len(b['u'])} samples, {str(b['failed'])[:110]}"); continue
        du = np.nanmax(np.abs(a["u"][:n] - b["u"][:n])); dx = np.rad2deg(np.nanmax(np.abs(a["x"][:n, :2] - b["x"][:n, :2])))
        print(f"{name:20s} {solver:6s} {du:10.1e} N m {dx:9.1e} deg {a['cost'][-1]:11.5f} {b['cost'][-1]:9.5f}  {1e3 * a['wall'][1:].mean():5.2f} / {1e3 * b['wall'][1:].mean():5.2f}   {a['it'][1:].mean():.2f} / {b['it'][1:].mean():.2f}   {len(a['failed'])} / {len(b['failed'])} {'; '.join(x[:60] for x in b['failed'])}")
