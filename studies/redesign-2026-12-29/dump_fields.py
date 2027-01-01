"""Write the list of the form's settings, as RunLab reads it, to a JSON file: one entry per setting with its name,
default, label, unit, group, description, allowed interval, choices and condition. Run inside a copy of the pendulum:
    uv run --no-sync python <this file> <out.json>"""
import json, sys
import bench
from runlab.record.config import fields_of

KEEP = ("name", "type", "default", "label", "unit", "group", "doc", "choices", "low", "high", "low_exclusive",
        "high_exclusive", "needs", "folded", "code_default", "part")
fields = [{k: f[k] for k in KEEP} for f in fields_of(bench.Config)]
json.dump(fields, open(sys.argv[1], "w"), indent=1, default=str, ensure_ascii=False)
print(len(fields), "settings written to", sys.argv[1])
