# How the pulse travels

The input lever shifts a carriage 10 mm between hard stops. The horizontal
bars inside it remain free to move vertically. Each bar has a flat underside
and a pair of tall shoes. Its top teeth carry the program. A tooth centred
under a bar on the next deck lifts it. An offset tooth rises into empty space.
Neighbouring decks are perpendicular, so moving a receiver along its own
length keeps its underside over the contact point.

## Two experiments before addition

| Program | Printed parts | Input states | Nominal high at READ | Smallest high in the tolerance sweep |
|---|---:|---:|---:|---:|
| [AND](../examples/and.gm) | 35 | 4 | 20.4 mm | 19.8 mm |
| [AND then XOR](../examples/chain.gm) | 45 | 8 | 19.6 mm | 18.8 mm |

These are rigid-body calculations. [AND readings](../validation/motion/and.csv)
and [chain readings](../validation/motion/chain.csv) include 20 simulated
cycles per setting. The chain routes the first gate's false and true states
onto R2.0 and R2.1 respectively. At READ the selected one rises 20.4 mm.
With Z set low only R2.1 lifts R3.2. With Z set high only R2.0 lifts it.
The active tooth overlaps 56 mm² and the nearest inactive tooth has 2.5 mm
of lateral clearance at the stops.

The [two-gate contact trials](../validation/README.md#transfer-between-two-gates)
also track the two intermediate bars with gravity and friction. Across
104 model turns the raised branch always passed the 10 mm threshold and
the other branch stayed below it.

## Drive decision

Both logic values can transmit the same positive stroke. This permits one
bottom cam, with no intermediate spring, shaft or timing adjustment. The
reset depends on the weight of each bar. The 26 mm radius cam has 12 mm
eccentricity, a 1 mm park gap and a flat at 37 mm from the shaft centre.
The flat gives 22 mm of lift, with a small rise just to either side. Each
interface costs 0.8 mm of lift. Eight interfaces therefore leave 15.6 mm at
the last readout. A 10 mm threshold separates the nominal high and low.

Each simulated cycle samples a full revolution in one-degree steps. Two
cycles combine the adverse extremes of ±0.2 mm in cam height and in every
contact gap. Eighteen more use a fixed random seed inside those bounds.
These are sensitivity assumptions. The model assumes full return under
gravity, rigid parallel guides and no friction. It cannot establish physical
repeatability, required torque or resistance to binding.

## The half adder

[One-bit source](../examples/add1.gm) · [36 printed parts](../machines/add1/bom.csv) · [Four simulated settings](../validation/motion/add1.csv)

The first lever routes the crank pulse to one of two bars. The second lever
shifts both. In position 00 no flag rises. In 01 or 10 the selected bar lifts
S0. In 11 its other tooth lifts S1 instead. Read the windows on the fixed
top deck. Both high positions are 20.4 mm above their rest stops.

## Four-bit placement

Each pair of decks implements a bit slice. For each combination of carry-in
and A, the router evaluates the generated gates twice, once for each B.
Identical pairs of answers share a transverse bar. This gives two bars on
B0 and three on B1, B2 and B3. An active B tooth raises the next carry
rail, the local flag, or both. The final deck needs only S3 and S4.

The [contact list](../machines/add4/links.csv) gives every driving bar,
receiver, lever setting and point in millimetres. In the [assembly table](../machines/add4/assembly.csv),
D is the stationary deck, G the guided carriage, L the lever, P its locking
pin, K a keeper and R a moving bar. The first number is the level, counting from zero. The
number after a dot on R is its slot. All placements refer to SET with
every input at zero. Rotate a print first about X, then Z, then translate.

### Follow a carry by hand

Start at R0.0. In the contact list, follow a row if its driving bar
is up and its selector matches the listed state. Every matching row
transmits the pulse, including both branches when two teeth line up.
Here are the bars that should rise in each slice for two inputs.

| Bit | 7 + 5 | 15 + 1 |
|---|---|---|
| 0 | R1.0 → R2.1 | R1.0 → R2.1 |
| 1 | R3.2 → R4.1 | R3.2 → R4.1 |
| 2 | R5.2 → R6.1 and **R6.2** | R5.2 → R6.1 |
| 3 | R7.0 → **R8.2** | R7.2 → **R8.1** |

The bold entries are visible flags. For 7 + 5, R6.2 contributes 4 and
R8.2 contributes 8. For 15 + 1 only R8.1 rises at the display, contributing
16. If this carry is lost, check R2.1, R4.1 and R6.1 in order.

## Why the middle lane matters

A long carry can load one end of a bar while its drive point is near the
other end. We placed the propagate path in the middle slot. Before changing
the shoe shape, the peak calculated input force at an assumed friction
coefficient of 0.30 dropped from 21.81 N with the [first layout](https://github.com/OthmaneBlial/GateMill/tree/07b3f13/machines/add4)
to 9.95 N after the swap. Both calculations used all 256 settings.

[The sensitivity model](../tests/load.py) treats each STL as solid material
at 1.25 g/cm³, with a pair of opposed guide reactions separated by 41 mm.
It adds weight and downstream loads, then solves for the force required
to balance their moment and slide against both contacts. The drive force
acts at the centre of the cam flat. The coefficient, density, load points
and engagement are assumptions. This comparison guides placement. Measuring
crank torque requires real parts, the printed infill distribution, guide
friction, flex and the rotating cam contact.

## Motion budget

The first design allowed only 3.6 mm above the threshold at the furthest
flag. The current cam adds 2 mm. Shorter 46 mm shoes and taller 64 mm
guide walls retain at least 41 mm of engagement over the 23 mm checked
sweep. At that limit a shoe ends 2 mm below the next parallel frame.
The index step cut into the inner top of one shoe points toward the
positive end of its deck. Only output slots have windows. Colour the
recessed 4 mm stripe on each flag and the numerals on the housing.

## Clearance checks

The [pin](../machines/add4/stl/pin.stl) takes the sideways load that
could otherwise shift a lever during the turn. Its 5 mm square shank
passes through a 5.6 mm square hole in G. The two holes in D are 10 mm
apart. Each measures 5.8 mm along the stroke and 6.4 mm across it.
The extra transverse space accommodates the carriage's 0.3 mm of side
play. Along the stroke the two fits together allow 0.3 + 0.4 = 0.7 mm
of movement with the pin down. That leaves 0.3 mm for print error and
wear within the 1 mm drift allowance.

The shank engages 4 mm into the frame at rest. Lifting it 5 mm clears
the frame by 1 mm while leaving 3 mm in the carriage. The [mesh
test](../tests/check.py) checks this transfer, both seats, the walls at
the clearance limits and a 10 mm lift for removal from the side.

The mesh checker pairs horizontal faces of each printed grid column to
recover rectangular volumes. It verifies the volume against the STL,
checks the independent lateral sweeps with the crank parked, and checks
relative vertical travel for every input state. Closed intervals include
the endpoints. Contact is allowed. Positive overlap above 0.00001 mm on
all axes fails. The rotating cam is checked by its support height and
swept envelope. Lever checks use 51 angles in each direction and include
fork backlash.

[Hardware checks](../tests/hardware.py) put square envelopes around
the shaft, tie rods, screws, washers and nuts. These describe the specified
nominal sizes. They exclude tools, glue and printer errors. A clear
4.8 mm strip through each window lets an observer look straight at the
full path of the marker. The assembly check sweeps the bars down into
their guides, then lowers each complete deck onto four bare rods at
the zero setting. It includes the fitted lever, keepers, screws, axle
and lower decks. The cam and handle are checked separately at the base.

The lateral check moves the contact patch by up to 2.2 mm on either
axis. This budget allows 1 mm of selector drift and 0.3 mm each for
driver end play, receiver side play, transverse carriage play and
misregistration between adjacent decks. With those offsets, an active
tooth retains at least 42.4 mm² of contact and a missed tooth has at
least 0.3 mm of clearance. This calculation covers translations at the
teeth. Tilt, dimensional errors and frame distortion can consume that
margin. Align the columns before tightening the rods.
