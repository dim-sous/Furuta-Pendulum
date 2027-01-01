"""Which settings of the form do the comparison simulations set to another value than the default? Run in the
pendulum's repository:  uv run --no-sync python <this file> <comparison_simulations.json>"""
import json
import sys

from runlab import with_overrides
from runlab.record.config import flat, saved

import bench

simulations = json.load(open(sys.argv[1]))
default = flat(bench.Config, saved(bench.Config()))
changed = {name: set() for name in default}
for simulation, pairs in simulations.items():
    cfg = with_overrides(bench.Config(), [tuple(pair.split("=", 1)) for pair in pairs])   # refuses a closed condition
    held = flat(bench.Config, saved(cfg))
    for name in default:
        if held[name] != default[name]:
            changed[name].add(simulation)
never = [name for name, by in changed.items() if not by]
print(f"{len(default)} settings; {len(default) - len(never)} hold another value than the default in at least one of "
      f"{len(simulations)} simulations")
print("never another value:", never)
print("in exactly one simulation:", sum(len(by) == 1 for by in changed.values()))
