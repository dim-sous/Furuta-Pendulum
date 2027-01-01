import sys, subprocess, os
from concurrent.futures import ThreadPoolExecutor
py, jobs, workers = sys.argv[1], [l.rstrip("\n").split("\t") for l in open(sys.argv[2]) if l.strip()], int(sys.argv[3])
def go(j):
    out, settings, strategy = j
    if os.path.exists(out): return
    with open(out.replace(".pkl", ".log"), "w") as f:
        subprocess.run(["timeout", "2400", py, "runcase.py", out, settings, strategy], stdout=f, stderr=subprocess.STDOUT)
with ThreadPoolExecutor(workers) as ex: list(ex.map(go, jobs))
print("pool done")
