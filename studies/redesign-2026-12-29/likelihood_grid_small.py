"""The friction identification's likelihood grid as its script makes it (sysid.likelihood_grid: the record, the grid
points in parallel processes, the figure), but on a record of 20 s and a grid of 3 x 3. Prints what the script prints
and writes the grid's negative log-likelihoods in full, to compare the code before a step with the code after it.
Run with the code on PYTHONPATH: python <this file> <folder for the figure> <out.json>"""
import json
import sys
from pathlib import Path

import config as c
import sysid
import viz

c.LIKELIHOOD = dict(c.LIKELIHOOD, duration=20.0, points=3)
seen, original = {}, viz.likelihood_figure


def noting(path, b_grid, tau_grid, nll, *rest):
    seen.update(b=list(b_grid), tau=list(tau_grid), nll=nll.tolist())
    return original(path, b_grid, tau_grid, nll, *rest)


viz.likelihood_figure = noting
folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=True)
print("sysid:", sysid.__file__)
seen["failed_checks"] = sysid.likelihood_grid(folder)
print("failed checks:", seen["failed_checks"])
json.dump(seen, open(sys.argv[2], "w"), indent=1)
