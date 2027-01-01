"""For each saved closed-loop simulation given, simulate it again from its own settings with the code on PYTHONPATH and
note which compiled solvers it loads: the files' names, each the hash of its generated C program.
usage: solvers_of.py <out.json> <record.json> ..."""
import json
import os
import sys

import bench
import nmpc
from runlab.record.config import from_saved

print("bench:", bench.__file__, "; nmpc:", nmpc.__file__)
loaded, original = [], nmpc._compiled


def noting(functions):
    library = original(functions)
    loaded.append(os.path.basename(library))
    return library


nmpc._compiled = noting
out = {}
for path in sys.argv[2:]:
    cfg = from_saved(bench.Config, json.load(open(path))["config"])
    loaded.clear()
    record = bench.run(cfg)
    out[os.path.basename(path)] = dict(solvers=sorted(set(loaded)), failed_checks=record.numbers.get("failed_checks"),
                                       samples=len(record.t) if hasattr(record, "t") else None)
    print(os.path.basename(path), out[os.path.basename(path)])
json.dump(out, open(sys.argv[1], "w"), indent=1, sort_keys=True)
