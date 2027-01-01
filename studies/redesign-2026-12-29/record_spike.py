"""Can a RunLab record keep named series it does not declare one by one? RunLab only, no CasADi."""
import dataclasses
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import param

from runlab import Number, Provenance, Quantity, Record, Series, Settings, TIME
from runlab.refly import compared


class Config(Settings):
    duration = param.Number(1.0, metadata=dict(group="Run"))


ANGLE = Quantity("angle", "Angle", "deg")


@dataclasses.dataclass(frozen=True)
class Rec(Record):
    name: str
    config: Config
    provenance: Provenance
    t: np.ndarray
    numbers: dict[str, float]
    log: dict[str, np.ndarray] = dataclasses.field(default_factory=dict)       # named series from the blocks
    clock: dict[str, np.ndarray] = dataclasses.field(default_factory=dict, metadata={"clock": True})

    def series(self):
        return tuple(Series(name=name.replace(" ", "-"), x=self.t, x_quantity=TIME, quantity=ANGLE, traces=[(name, values)]) for name, values in self.log.items())

    def number_specs(self):
        return (Number("n", "a number", ""),)


prov = Provenance(git_sha="x", git_dirty=False, date="2026-12-28T00:00:00", duration_s=0.0, versions={})

t = np.linspace(0.0, 1.0, 5)
rec = Rec(name="a", config=Config(), provenance=prov, t=t, numbers={"n": 1.0},
          log={"estimated disturbance": np.array([0.0, 1.5, np.nan, -2.0, 3.0]), "iterations": np.arange(5.0)},
          clock={"solve time": np.array([1.0, 2.0, 3.0, 4.0, 5.0])})
folder = Path(tempfile.mkdtemp())
path = rec.save(folder / "a.json")
back = Rec.load(path)
print("1. round trip, a NaN included:",
      all(np.array_equal(back.log[k], rec.log[k], equal_nan=True) for k in rec.log), type(back.log["iterations"]).__name__,
      back.log["iterations"].dtype)
print("2. the charts of a loaded record:", [s.name for s in back.series()])

raw = json.loads(path.read_text())
same = dataclasses.replace(rec, clock={"solve time": rec.clock["solve time"] * 7})
print("3. re-flight, only the clock dict changed:", compared(raw, same).differs)
moved = dataclasses.replace(rec, log={**rec.log, "iterations": np.arange(5.0) + 1e-6})
print("4. re-flight, one named series moved:", compared(raw, moved).differs)
fewer = dataclasses.replace(rec, log={"iterations": np.arange(5.0)})
print("5. re-flight, a named series gone:", compared(raw, fewer).differs)
more = dataclasses.replace(rec, log={**rec.log, "new": np.zeros(5)})
print("6. re-flight, a named series added:", compared(raw, more).differs, "| fields the file lacked:", compared(raw, more).fields)

# 7. a field that only the OLD file has is not looked at
old = dict(raw)
old["solve_time_old_name"] = [1, 2, 3]
print("7. the file has a field the record class no longer has:", compared(old, rec).differs, "(nothing: it is not compared)")
