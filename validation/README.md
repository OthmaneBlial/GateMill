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
The [workflow](../.github/workflows/verify.yml) runs these checks on Linux,
repeats the contact simulations for the three smaller machines and drives
both switching sequences on the one-bit stack. For the long four-bit run,
CI replays the saved lever changes and decodes each sum from its five
heights. Use `--sweep` below to rerun the full contact simulation.

The [web simulator](../site) reads the same flag heights as the motion
check. The test compares its data, PDF and all four ZIP kits with the
files in this checkout. To refresh the downloads after changing the
machines, stage the updated examples and machine files first, then run
the following from the repository root.

```sh
cp docs/GateMill.pdf site/
cp validation/motion/add4.csv site/
tree=$(git write-tree)
for m in and chain add1 add4; do
  git archive --format=zip -9 --prefix="GateMill-$m/" -o "site/kits/$m.zip" "$tree" "examples/$m.gm" "machines/$m"
done
python tests/reproduce.py
```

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
| [AND](printing/and.csv) | 15 | 35 | 206.8 m |
| [AND → XOR](printing/chain.csv) | 18 | 45 | 265.4 m |
| [One bit](printing/add1.csv) | 16 | 36 | 210.7 m |
| [Four bits](printing/add4.csv) | 21 | 102 | 584.3 m |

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
| [Four bits](dynamics/add4.csv) | 256 | 266 | 13.152 mm |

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
This fix did not change the print files or the penetration limit. The
corrected model passed ten consecutive 14 + 15 turns at μ = 0.20 and
five with the step halved to 0.25 ms.

### A bar against its end wall

An extended switching test started with the four examples, returned
to zero, then alternated 15 + 15 and 0 + 0 ten times. It went on to
change one lever at a time. On turn 69, changing from 3 + 14 to 3 + 10,
the original box contact model reported **7.994114 mm** of penetration
between R3.1 and G3. The turn failed. Starting from the saved state
at half the timestep gave another impossible depth of 7.998937 mm.

The recorded position and orientation put the nearest corner only
**0.000220 mm** past the face of the end wall. The [regression test](../tests/guide_contact.py)
reconstructs that pose and checks the distance with the beam represented
by its eight corners. This selects [MuJoCo's convex mesh collision
algorithm](https://mujoco.readthedocs.io/en/3.4.0/computation/index.html#convex-collisions).
It gave 0.000219 mm. The test compares all eight corners on each of
146 bar blocks against the STL geometry within 0.00001 mm.

Repeating that one turn from the saved state with convex blocks at
the original 0.5 ms timestep gave 13, a peak penetration of 0.0421 mm
and 0.0006 mm of reset error. Starting the [whole sequence](dynamics/add4-sweep.txt)
with convex blocks gave 13 on turn 69, with 0.0441 mm of peak penetration
and 0.0006 mm of reset error. The STLs and the 0.25 mm failure threshold
are unchanged. The fixed and moving selector CSVs use the box model.

### Why each input has a pin

The [first lever design](https://github.com/OthmaneBlial/GateMill/tree/5151eda)
relied on pivot drag. A longer run at μ = 0.35 read 29 for 14 + 15
but failed the penetration limit on turn eight at 0.365 mm. A separate
test tried to change a bit on the one-bit stack. With the carriage
constrained to move horizontally, applying 0.20 N·m to the lever moved
the carriage just 0.028 mm. The floor contacts were developing excessive
normal forces because the track also fixed the carriage height.

Allowing vertical movement between the deck and keepers let the lever
drive the full 10 mm. It also exposed **2.574 mm of drift** on the
first loaded 14 + 15 turn. This exceeded the 1 mm allowance. GateMill
now prints a [locking pin](../machines/add4/stl/pin.stl) for each input.
The [socket dimensions](../docs/MECHANISM.md#clearance-checks) allow
the pin to move with the carriage while raised and hold it at either
stop when seated.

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
python tests/dynamics.py --cycles 10 --friction .35 --pivot-drag .12 --reports build/moving-levers machines/chain machines/add1
```

In this test each lever turns on its pivot and pushes the carriage
through contact with the fork. Carriages and pins can move along the
track and vertically. The deck, keepers and socket walls limit travel
through contact. Pivot friction resists rotation with up to 0.12 N·m.
A carriage moving 1 mm from its selected stop or a pin lifting 1 mm
during cranking fails the test. The model assumes straight tracks and
pivots. It omits carriage yaw, pin tilt and local bending.

The last stage can only read the AND gate through two intermediate bars.
The model measures the centres of R2.0 and R2.1 at READ. For each of the
eight settings, the crank made three turns with fixed selectors and ten
with moving selectors. Exactly one of the two bars rose above the 10 mm
threshold on every turn. XOR produced the expected flag for both Z positions.

| Model | Turns | Smallest high on the AND bars | Smallest high on S0 |
|---|---:|---:|---:|
| [Fixed selectors, μ = 0.20](dynamics/chain.csv) | 24 | 19.697 mm | 17.657 mm |
| [Moving selectors, μ = 0.35](dynamics/chain-moving.csv) | 80 | 19.858 mm | 17.843 mm |

In the second run, peak carriage movement was 0.7121 mm and the largest
pin lift was 0.0474 mm. Under the same conditions the [one-bit
adder](dynamics/add1-moving.csv) passed all 40 turns. Its smallest
high was 20.331 mm and the largest pin lift was 0.0136 mm.

### Changing settings between turns

```sh
python tests/switching.py machines/add1 machines/add4
```

In the [switching test](../tests/switching.py) the machine starts at
zero. The model keeps its position and velocity from one turn to the
next. With the crank parked, a vertical force lifts a pin 5 mm. A
torque of up to 0.20 N·m turns the corresponding lever. Contact with
the fork must move the carriage the full 10 mm. The pin drops into the
new socket before the next crank turn. The test rejects a change that
misses its stop or leaves the pin raised by 0.25 mm or more.

The [two continuous runs](dynamics/switching.txt) passed. The one-bit
stack displayed 0, 1, 2, 1, 0. On the four-bit stack, 18 lever changes
took the machine from 0 + 0 through 7 + 5, 15 + 1 and 15 + 15 and
back to 0 + 0. The flags read **0, 12, 16, 30, 0**. Peak drift during
these five crank turns was 0.7127 mm. The assumed hand forces do not
measure the effort a printed machine will require.

#### Continuous sweep

```sh
python -u tests/switching.py --sweep machines/add1 machines/add4
```

These runs use the [convex bar contacts](#a-bar-against-its-end-wall).
Each starts with the five turns above, then alternates both inputs
between maximum and zero for ten pairs. The four-bit model continues
without reinitialising. The last 256 turns visit every input pair in
Gray code order, changing just one lever each time and finishing at
0 + 0. Each change includes lifting and reseating the pin. The four-bit
test can take several hours.

| Model | Correct turns | Lever changes | Smallest high | Largest low | Peak drift | Peak pin lift |
|---|---:|---:|---:|---:|---:|---:|
| [One bit](dynamics/add1-sweep.txt) | 25/25 | 44 | 20.273 mm | 0.002 mm | 0.7043 mm | 0.0073 mm |
| [Four bits](dynamics/add4-sweep.txt) | 281/281 | 434 | 13.168 mm | 0.002 mm | 0.7355 mm | 0.4168 mm |

Drift and pin lift are maxima during cranking. The four-bit run's
smallest high was S3 on 13 + 12, 3.168 mm above the threshold. Peak
contact penetration was 0.1435 mm during a lever change and 0.0653 mm
during cranking. The largest reset error was 0.0018 mm. Neither sweep
emitted a solver warning. In the logs, `flags` lists the most significant
bit first and `travel` lists S0 first. Values are rounded for display.

### Four-bit lever retention

```sh
python tests/dynamics.py --friction .35 --pivot-drag .12 --reports build/moving-levers machines/add4
python tests/dynamics.py --focused --cycles 10 --friction .35 --pivot-drag .12 --reports build/endurance machines/add4
```

All eight levers, carriages and pins can move. The [full run](dynamics/add4-moving.csv)
started a new model at each of the 256 settings. It repeated five settings
for three turns each, giving **266 correct results**. The lowest raised
stripe travelled 13.259 mm on 11 + 13. No carriage moved more than
0.7306 mm from its selected stop. Peak pin lift was 0.4493 mm. Contact
penetration stayed at or below 0.0794 mm and reset error at or below
0.0009 mm.

The [endurance run](dynamics/add4-endurance.csv) kept the model running
for ten consecutive turns at each of the five settings below. All 50
readings matched the expected flags. The first three turns per setting
match the corresponding full-run rows exactly. Drift is the largest
departure from a stop at any point in a turn, across all eight selectors.

| A + B | Flags S4…S0 | Smallest high | Peak selector drift | Peak pin lift |
|---|---|---:|---:|---:|
| 0 + 0 | `00000` | None | 0.7256 mm | 0.0376 mm |
| 7 + 5 | `01100` | 14.457 mm | 0.6564 mm | 0.0348 mm |
| 15 + 1 | `10000` | 14.197 mm | 0.7063 mm | 0.1864 mm |
| 15 + 15 | `11110` | 13.650 mm | 0.7073 mm | 0.0846 mm |
| 14 + 15 | `11101` | 13.329 mm | 0.7399 mm | 0.4252 mm |

#### Solver warnings on return

MuJoCo reported `Linesearch objective is not convex` twice at the 0.5 ms
step. Replaying those inputs located both warnings after READ, at 255.44°
for 3 + 12 and 301.82° for 11 + 0. Both turns passed the motion limits.
At 0.25 ms and 0.125 ms neither warning recurred. The five flags still
read 01111 and 01011 respectively. The exact heights vary with step size.

To repeat the finer steps, print the input pair, step in seconds, result
and S0 through S4 travel in millimetres.

```sh
PYTHONPATH=tests python - <<'PY'
from pathlib import Path
from dynamics import Machine, turns
m = Machine(Path('machines/add4'))
for case in m.cases:
    pair = (int(case['a']), int(case['b']))
    if pair in {(3, 12), (11, 0)}:
        for dt in (.00025, .000125):
            row = next(turns(m, [case], .35, .12, timestep=dt))
            print(pair, dt, row[1], *row[2:7])
PY
```

### Negative control without the pins

Removing only the pins from the final model let a carriage move
**2.563 mm** on the first 14 + 15 turn. The flags still read 29, but
the 1 mm drift limit caught the fault. The same turn with pins measured
0.7224 mm of drift. To repeat the control, use the QA environment at the
repository root. The expected outcome is a selector drift assertion.

```sh
PYTHONPATH=tests python - <<'PY'
from pathlib import Path
from dynamics import Machine, run
m = Machine(Path('machines/add4'))
m.pins.clear()
case = next(r for r in m.cases if (r['a'], r['b']) == ('14', '15'))
list(run(m, case, friction=.35, reps=1, drag=.12))
PY
```

The [solver's friction model](https://mujoco.readthedocs.io/en/3.4.0/modeling.html#preventing-slip)
allows some slip. These values depend on the assumed contact parameters.
Check the witness marks on the actual carriage at every turn.
