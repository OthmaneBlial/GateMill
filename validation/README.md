# Test bench

All results in this directory come from software. The [physical test
log](PHYSICAL.md) has **zero completed trials**. Successful slicing does
not establish that parts fit after printing.

## Repeat from a clean checkout

Use Blood 0.0.27. The compiler has no Python or CAD dependency. For the
independent mesh checks, use Python 3.13 with the pinned test dependencies.
Keep the virtual environment outside the Blood package.

```sh
blood check --frozen
blood lint --frozen
blood test --frozen --release
blood build --frozen --release
python3.13 -m venv ../gatemill-qa
. ../gatemill-qa/bin/activate
python -m pip install -r tests/requirements.txt
python tests/reproduce.py
```

The check regenerates each build in an empty temporary directory and
compares every file byte for byte. It checks mesh integrity, motion,
hardware clearances and consistency with the slicer receipts. It also
checks the stored model readings against the generated reference and
verifies that the compiler refuses to overwrite a populated directory.
The [workflow](../.github/workflows/verify.yml) runs these checks on Linux
and repeats the contact simulations for the three smaller machines.

## Logic and geometry

[Gate outputs](../machines/add4/simulation.csv) come from topological
evaluation of the netlist. The reference column uses unsigned arithmetic.
[Motion results](motion/add4.csv) come from a second computation on the
actual STL surfaces. The checker reads the upward faces and finds which
ones overlap the next bar, then verifies this against the routing file.
It derives each output from the travel of its stripe at 180 degrees.
The first five displacement columns give the nominal S0 through S4
travel in mm. The last column gives the smallest raised flag during the
20 tolerance trials, or zero when no flag rises. See [the mechanism
notes](../docs/MECHANISM.md) for assumptions.

## Virtual printer

Run [PrusaSlicer 2.9.8](https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.8)
in command-line mode. Set the path to its executable in the following
command, or omit the option if `prusa-slicer` is on PATH.

```sh
python tests/mock_printer.py --slicer /path/to/PrusaSlicer machines/and machines/chain machines/add1 machines/add4
```

[Print receipts](printing) record each STL digest, quantity, layers,
extruding moves and estimated filament length. The mock slices one
example per unique mesh. It replays the resulting absolute XYZ/E
instructions offline, checks the 220 mm build volume and deposition on
every 0.2 mm layer, then accounts for all copies. The profile uses a
0.4 mm nozzle, 1.75 mm filament, three perimeters, 20% infill and no
skirt. It discards the temporary G-code. No printer connection or
firmware is involved.

The base has two 8.6 mm square holes for the axle. The mock checked
that no extrusion centreline entered either hole between Z = 69 and
77.6 mm. On the first layer above them, **26 paths crossed each opening**
from wall to wall. The test requires at least 11 mm of coverage across
the 14 mm depth, with at most 0.5 mm between adjacent paths. It checks
the bridge direction and spacing. Only a print can reveal sag, bed
adhesion, dimensional error and strength. Reslice with a calibrated profile.

| Build | Distinct models | Copies | Estimated 1.75 mm filament |
|---|---:|---:|---:|
| [AND](printing/and.csv) | 14 | 33 | 205.5 m |
| [AND → XOR](printing/chain.csv) | 17 | 42 | 263.4 m |
| [One bit](printing/add1.csv) | 15 | 34 | 209.4 m |
| [Four bits](printing/add4.csv) | 20 | 94 | 578.7 m |

## Contact dynamics

```sh
python -m pip install mujoco==3.4.0
python tests/guide_contact.py
python tests/dynamics.py machines/and machines/chain machines/add1
python tests/dynamics.py --focused machines/add4
```

Remove `--focused` for the full input sweep. Each setting starts with
the carriages fixed at the prescribed stops. The [MuJoCo model](../tests/dynamics.py)
reconstructs the bars and frame from the actual mesh files. The drive
has one controlled hinge. Each bar can move and rotate about all three
axes. Gravity, inertia and contacts determine its motion. The logical
answers enter only at the comparison step.

The assumed material is uniform at 1,250 kg/m³. Sliding friction is 0.20.
The cam uses its convex outer surface. The solver advances in 0.5 ms steps,
taking 1.2 s per half turn and dwelling for 0.18 s. Repeated turns use the
same running simulation. The CSV records flag heights, the largest residual
vertical offset at reset, model drive torque, tracking lag and contact
penetration. The checks require the reference result, less than 0.25 mm
of reset error and penetration, and less than 0.15 radian of lag.

| Fixture | Settings | Model cycles | Smallest high |
|---|---:|---:|---:|
| [AND](dynamics/and.csv) | 4 | 12 | 20.555 mm |
| [AND → XOR](dynamics/chain.csv) | 8 | 24 | 17.657 mm |
| [Half adder](dynamics/add1.csv) | 4 | 12 | 20.196 mm |

These numbers are solver outputs. The model omits play in the clamped
frame and axle, changes to selector positions under load, infill, elastic
deformation, wear and surface texture. The torque column cannot predict
how the crank will feel in a printed assembly.

### A contact regression

On turn four of a longer 14 + 15 run at μ = 0.20, a contact between
the idle R4.0 bar and G4 appeared to penetrate by **8.766 mm**. The
run failed its 0.25 mm limit. Replaying the two bodies at the recorded
pose showed that the bar's lowest corner was only 0.000000184 mm below
the top of the guide floor. The reported depth was geometrically
impossible. The [small reproducer](../tests/guide_contact.py) compares
the contact distances with this bound.

The original conversion of the STL to contact boxes divided the solid
floor into narrow pads under each slot. The checker now splits the guide
at the top of its 4 mm base before merging columns. This produces a
continuous bearing surface across the slots. The same pose now agrees
with the corner bound. Grid occupancy matched for all four guide types.
The print files and penetration limit are unchanged. The corrected
model passed ten consecutive 14 + 15 turns at μ = 0.20. The archived
[266-turn sweep](dynamics/add4.csv) was run with the original contact
boxes and the selectors fixed.

### Friction sensitivity

```sh
python tests/load.py machines/add4
python tests/dynamics.py --focused --friction .35 --reports build/high-friction machines/add4
```

In the static guide model, 14 + 15 requires the highest thrust at both
0.20 and 0.30 friction, rising from 5.74 to 9.63 N. This is why the
focused run includes 14 + 15 alongside 0 + 0, 7 + 5, 15 + 1 and 15 + 15.
At 0.35 friction, [all 15 simulated turns](dynamics/add4-friction-035.csv)
returned the expected sums. The smallest high was 13.419 mm, compared
with a 10 mm read threshold. This tests five settings under one more
assumption about the surfaces. The actual coefficient is unknown.

### Transfer between two gates

```sh
python tests/dynamics.py --friction .35 --pivot-drag .12 --reports build/moving-levers machines/chain
```

In this test each input carriage moves along its track, each lever turns
on its pivot and the two interact through contact at the fork. The assumed
pivot friction resists rotation with up to 0.12 N·m. The solver rejects a
carriage that moves 1 mm or more from its selected stop. The model still
constrains the tracks and the pivot axes to be straight.

The last stage can only read the AND gate through two intermediate bars.
The model measures the centres of R2.0 and R2.1 at READ. All eight inputs
were tried three times per model. The false and true bars were mutually
exclusive in every turn, and XOR produced the expected flag for both Z
positions.

| Model | Turns | Smallest high on the AND bars | Smallest high on S0 |
|---|---:|---:|---:|
| [Fixed selectors, μ = 0.20](dynamics/chain.csv) | 24 | 19.697 mm | 17.657 mm |
| [Moving selectors, μ = 0.35](dynamics/chain-moving.csv) | 24 | 19.833 mm | 17.817 mm |

The largest simulated carriage movement in the second run was 0.1262 mm.

### Four-bit lever retention

```sh
python tests/dynamics.py --focused --friction .35 --pivot-drag .12 --reports build/moving-levers machines/add4
```

All eight levers and carriages can move in this run. Each row summarises
three consecutive full turns starting from one setting. [The per-turn
record](dynamics/add4-moving.csv) retains all five individual heights.
Drift is the largest departure from an initial stop at any point in a
turn, across all eight selectors.

| A + B | Flags S4…S0 | Smallest high | Peak selector drift |
|---|---|---:|---:|
| 0 + 0 | `00000` | None | 0.0311 mm |
| 7 + 5 | `01100` | 14.477 mm | 0.4017 mm |
| 15 + 1 | `10000` | 14.208 mm | 0.4508 mm |
| 15 + 15 | `11110` | 13.670 mm | 0.4553 mm |
| 14 + 15 | `11101` | 13.388 mm | 0.5181 mm |

A **negative control** with zero pivot drag on 14 + 15 still read 29
on the first turn but failed the 1 mm limit. A selector moved 4.18 mm.
To reproduce that failure, run the following from the root with the QA
environment active. The expected outcome is a selector drift assertion.

```sh
PYTHONPATH=tests python - <<'PY'
from pathlib import Path
from dynamics import Machine, run
m = Machine(Path('machines/add4'))
case = next(r for r in m.cases if (r['a'], r['b']) == ('14', '15'))
list(run(m, case, friction=.35, reps=1, drag=0))
PY
```

The [solver's friction model](https://mujoco.readthedocs.io/en/3.4.0/modeling.html#preventing-slip)
allows some slip. These values depend on the assumed contact parameters.
Check the witness marks on the actual carriage at every turn.
