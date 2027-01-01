"""The design structure matrix of the Python files of one folder's root: row i, column j is marked when file i imports
file j. The files are ordered so that a file comes after every file it imports; a mark above the diagonal would then
be a cycle. Read-only.   python3 <this file> [folder]   prints a markdown table."""
import ast
import sys
from pathlib import Path

folder = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
files = sorted(p.stem for p in folder.glob("*.py"))
needs = {}
for name in files:
    found = set()
    for node in ast.walk(ast.parse((folder / f"{name}.py").read_text())):
        if isinstance(node, ast.Import):
            found |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module.split(".")[0])
    needs[name] = sorted(found & set(files) - {name})

order = []                                          # a file after every file it imports; ties by name
while len(order) < len(files):
    ready = [f for f in files if f not in order and set(needs[f]) <= set(order)]
    if not ready:
        raise SystemExit(f"a cycle among {sorted(set(files) - set(order))}")
    level = sorted(ready, key=lambda f: (-sum(f in needs[g] for g in files), f))   # the most used first
    order += level

print("| needs → | " + " | ".join(order) + " | files it needs |")
print("|---|" + "---|" * (len(order) + 1))
for row in order:
    cells = ["·" if row == col else ("X" if col in needs[row] else "") for col in order]
    print(f"| **{row}** | " + " | ".join(cells) + f" | {len(needs[row])} |")
print("| **files that need it** | " + " | ".join(str(sum(col in needs[r] for r in order)) for col in order)
      + f" | {sum(map(len, needs.values()))} |")
