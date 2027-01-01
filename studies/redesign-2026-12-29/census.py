"""How often each setting of today's form was set off its default in the saved closed-loop simulations.
    python3 census.py <fields.json> <folder with saved *.json> [markdown]"""
import json, glob, sys, collections

fields = json.load(open(sys.argv[1]))
files = sorted(glob.glob(sys.argv[2] + "/*.json"))
saved = [json.load(open(f))["config"] for f in files]

def same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) <= 1e-12 * max(1.0, abs(a), abs(b))
    return a == b

rows = []
for f in fields:
    name, default = f["name"], f["default"]
    held = [c[name] for c in saved if name in c]
    off = [v for v in held if not same(v, default)]
    values = []
    for v in off:
        if not any(same(v, w) for w in values): values.append(v)
    rows.append(dict(name=name, group=f["group"], default=default, files=len(held), off=len(off), values=values,
                     missing=len(saved) - len(held)))

if len(sys.argv) > 3:
    print("| Setting | Group | Default | Saved simulations with another value | The other values |")
    print("|---|---|---|---|---|")
    for r in rows:
        vals = ", ".join(str(v) for v in r["values"][:6]) + (", ..." if len(r["values"]) > 6 else "")
        print(f"| `{r['name']}` | {r['group']} | {r['default']} | {r['off']} of {r['files']} | {vals} |")
else:
    by = collections.Counter(r["group"] for r in rows)
    never = [r for r in rows if r["off"] == 0]
    print(len(files), "saved simulations;", len(rows), "settings; never off default:", len(never))
    for g in by:
        n = [r["name"] for r in never if r["group"] == g]
        print(f"  {g}: {len(n)} of {by[g]} never off default: {n}")
    print("missing in some files:", {r["name"]: r["missing"] for r in rows if r["missing"]})
    print("controllers:", collections.Counter(c.get("controller") for c in saved))
    print("sees:", collections.Counter(c.get("sees") for c in saved))
    print("solver:", collections.Counter(c.get("nmpc_solver", "(no entry)") for c in saved if c.get("controller") == "NMPC"))
