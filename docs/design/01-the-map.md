# 1. The map

How the ten Python files in the repository's root fit together, read on main at `ff77a63`, 2026-12-28. This page reads
the design that exists and changes nothing, so it has no designs compared, no choice and no specification.

Claude wrote this page on the developer's word, from the developer's answers in the session of 2026-12-28. A line that
is not from those answers says so.

## Context

Nobody could say how the ten files fit together, so nobody could redesign them. The developer's guide was four words,
"simple, minimal, modular, flexible": "that is the result, not what made the result" (2026-12-28). This page gives the
step before any redesign: the map, and how to count on it what a change costs.

## The drawing

![The developer's sketch and the map read from the code](01-the-map.drawio.svg)

- **An arrow A → B** says that file A has a line `import B`: A needs B.
- **Left:** the developer's sketch, 17 arrows among eight files. Claude laid it out in rows and added or removed no
  arrow.
- **Right:** the 27 arrows that pyreverse reads from the code.
- **The two bars:** the arrows into `model` and into `config` are written on the bars in words and not drawn.
- **Rows:** a file sits one row above the highest file it needs. Every arrow points down, so there is no cycle.
- **Colours:** an arrow has the colour of the file it leaves.

The check, from the pendulum's folder:

```
mkdir -p /tmp/map
uvx --from pylint pyreverse -o dot -p furuta -d /tmp/map *.py
grep -- '->' /tmp/map/packages_furuta.dot
```

It prints 27 arrows. The sketch's 17 are all among them. The 10 that the sketch does not have are the 6 that leave
`sysid` and the 4 that leave `tune`, which the developer left out on purpose.

## How a change's cost is read on the map

1. **A change inside a file can break the files that need it,** directly or through a chain of arrows, and never the
   files that it needs. Delete `bench.py`: none of the other nine files stops working, since none needs it. Delete
   `config.py`: all nine stop, eight that need it directly and `estimator` through `model`.
2. **The cost of a change is its reach and how often it comes.** The method is one loop: name a change that is
   expected, count the files and places it touches, find the decision that is spread over those places, give that
   decision one home, count again. The criterion is Parnas's: a module hides one decision that is likely to change
   (D. L. Parnas, "On the Criteria To Be Used in Decomposing Systems into Modules", Communications of the ACM 15(12),
   1972).

## What each file knows

A file knows X when a change of X means editing that file and no other. The developer placed each change below in its
file; the change in the first row is Claude's example.

| File | What it knows | The change that lands there |
|---|---|---|
| `config` | the value of every parameter and setting | the pendulum's mass changes |
| `model` | the equations of motion, the friction law included | the friction law gets a new term; its coefficient's value goes in `config` |
| `run` | the order of the steps inside one sampling time | that order changes |
| `estimator` | the estimator: from the measurement to the estimate | the extended Kalman filter is replaced by an unscented one, with the same inputs and outputs |
| `ocp` | the NMPC's OCP: its cost and its constraints | the stage cost gets a new term |
| `control` | each controller's control law | the PID's anti-windup rule changes |
| `viz` | how things are drawn | the pendulum's colour in the 3D scene changes |
| `bench` | the Lab's form, and what a run's record holds | the form gets a new field and the record a new chart |
| `sysid` | the method that identifies the arm's friction | linear least squares is replaced by another fit |
| `tune` | the method that tunes the PID's gains | the tuning's cost gets a new term |

Four files know more than one thing:

- **`model`:** the equations of motion, and the integration method (`rk4_step`). From the developer's answer: another
  method than RK4 is a change in `model.py`.
- **`ocp`:** the OCP, and the solvers that take it. From the file's opening description, by Claude.
- **`run`:** the loop, the energy checks and the EKF's consistency tests. From the file's opening description, by
  Claude.
- **`bench`:** the form, the record, and which controllers exist. From the file and from issue #39, by Claude.

## The two places where a change costs most

1. **`config` and `model`, by reach.** A change in `config` can break 9 of the other 9 files: 8 need it directly and
   `estimator` needs it through `model`. A change in `model` can break 8 of 9: `control`, `estimator`, `ocp`, `run`,
   `viz`, `sysid` and `tune` need it directly, and `bench` through them.
2. **`bench`, on the question "which controller is in use", by how often.** The change that the developer plans most
   is a new controller (imitation learning, then reinforcement learning). It is a new function in `control.py`, and
   `bench.py` must learn to build it. Issue #39 counted 18 places where the bench asks which controller it has, at
   commit `96f37ca`. A search on `ff77a63` found 9 lines that compare the controller's name; the other forms were not
   counted again.

`run.py` takes a new controller with no edit. Its function `simulate(x0, t_end, controller, ...)` receives the
controller as an argument, and its one line that uses it is `u[k] = controller(t[k], x)`. It is the developer's own
`rk4(f, x, h, u)` of the branch `task-1-rk4` over again: the line `k1 = f(x, u)` stays as it is whichever `f` is handed
in. So `run.py` changes only when a controller is no longer a function of (t, x) that returns the input. `bench.py`
is the file that builds the controller and the estimator and hands them to the loop; `tune.py` and `sysid.py` do the
same for their own simulations. The pattern's name is dependency injection (R. C. Martin, "The Dependency Inversion
Principle", C++ Report, 1996), and the file that does the handing in is the composition root (M. Seemann, "Dependency
Injection in .NET", Manning, 2011).

## Three ideas of the developer, read on the map

Not decided here; the code does not change in this task.

- **One file per controller.** Three files need `control`: `bench`, `sysid` and `tune`. Those are the files a split
  can touch.
- **The OCP inside the NMPC's file.** Two files need `ocp`: `control` and `bench`. The bench's arrow has one use, the
  list of solver names for the form (`ocp.SOLVERS`, `bench.py` line 126), and it has to go somewhere first.
- **The PID alone removed; imitation learning and reinforcement learning added.** Each is the second place above: a
  change in `control` and in `bench`.

## Terms

Each is tied to what the developer did on 2026-12-28. The wording of "coupling" is Claude's: the developer counted it
and did not name it.

- **Module:** one of the ten files.
- **Dependency:** one arrow: A needs B.
- **Coupling:** how much a change in one module forces changes in others. Counted here in two ways: the reach of a
  file, and the places that one change touches.
- **Cohesion:** a module is cohesive when it knows one thing. `model`, with the physics and the integration method,
  knows two.
