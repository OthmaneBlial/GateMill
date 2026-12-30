# Building the crank adder

**Prototype, awaiting its first print.** Start with the short stack. All
dimensions below are in millimetres. The illustrations are CAD views of the
generated parts, with example colours, softened edges and simplified hardware.

The [ten-page A4 guide](GateMill.pdf) includes the four placement maps,
one parts list for the bench, cut-out labels and a blank trial log.

| Build in order | Illustrated bar map | Print counts | Bought parts | Placement list | Height with feet |
|---|---|---|---|---|---:|
| AND | [3 decks](../machines/and/plan.svg) | [35](../machines/and/bom.csv) | [Hardware](../machines/and/hardware.csv) | [IDs](../machines/and/assembly.csv) | 244 |
| AND → XOR | [4 decks](../machines/chain/plan.svg) | [45](../machines/chain/bom.csv) | [Hardware](../machines/chain/hardware.csv) | [IDs](../machines/chain/assembly.csv) | 284 |
| One bit | [3 decks](../machines/add1/plan.svg) | [36](../machines/add1/bom.csv) | [Hardware](../machines/add1/hardware.csv) | [IDs](../machines/add1/assembly.csv) | 244 |
| Four bits | [9 decks](../machines/add4/plan.svg) | [102](../machines/add4/bom.csv) | [Hardware](../machines/add4/hardware.csv) | [IDs](../machines/add4/assembly.csv) | 484 |

Each row describes a complete machine. You can reuse the base, crank and
matching parts between trials. Use the map for the current build. Even when
two decks look alike, the bar teeth can differ.

## 1. Print and check the fit

Download the [four-bit files](../machines/add4/stl) or open the `stl`
directory next to the chosen map. Print the quantity in `bom.csv` for
each file. Keep them in labelled bags. Print the map at actual size and
check its 50 mm scale. The silhouettes are at 1:3.

- Import at **1 unit = 1 mm**, 100% scale, in the supplied orientation.
  The largest footprint is the 182 × 168 deck. Bars lie on a broad face.
  The [offline print trial](../validation/README.md#virtual-printer) used
  a 220 × 220 bed, 0.4 nozzle, 0.2 layers and three perimeters.
- Begin with one carriage, an 8 mm thick bar, a collar, a pin and one deck. Check
  a free drop through both 8.6 wide slots, a 10 mm carriage stroke and
  shaft fit. Remove first-layer lips and stringing. Inspect the base's
  two 8.6 mm square bearing holes for sag across their roofs. In the
  slicer preview, check that the first roof layer crosses the short
  8.6 mm span between walls. Try the bare axle through both bearings
  together and check free rotation before bonding the hubs.
- Use callipers, a square, small files, spanners and drivers. Have a
  gap-filling adhesive compatible with the printed material and the axle,
  contrasting paint and removable labels. Keep paint off sliding faces.
  The [physical test sheet](../validation/PHYSICAL.md) records the fits to
  check before printing the remaining copies.

## 2. Assemble the drive

![Base at SET with the hand crank H, cam E, shaft, inner collars J0 and J1, and frame F](images/drive.jpg)

Stand at the crank. The front is −Y, right is +X and up is +Z. The shaft
runs front to back. Use the centre of the square frame as the Y datum.

1. Trial-fit the straight **8 × 220** round axle through front bearing,
   J0, E, J1 and rear bearing in that order. The axle projects 46 in front
   of F and 6 behind it. The front end sits flush with H's outer hub face.
2. Centre E between the bearings. Its faces lie at Y = −8 and +8. Put
   the two collars **inside** the bearing uprights with a 0.5 gap to
   each upright. The collar centres lie at −65.5 and +65.5.
3. Put the **flat of E down** and H straight down, with the grip pointing
   out towards you. This is SET. Mark the alignment. Centre the axle in
   each hub and bond the two collars, cam and crank to it. Mask the bearings.
   Let the adhesive cure fully before loading it. Turn a full revolution
   and check for rubbing or angular slip.
4. Insert an M5 rod through each corner with a 10 OD washer and nut
   beneath F. Leave 8 of rod below the base, including the washer and nut.
   Use 180 long rods for AND or one bit, 220 for the chain and 420 for four
   bits. The four F0–F3 cups face up around the lower nuts. Leave the feet
   removable until the stack is tight.

## 3. Build a deck on the bench

![Exploded D2 input deck with G2 carriage, K2 keepers, L2 lever, P2 locking pin, two carry bars and the orange S0 flag](images/plate.jpg)

Support the corners to leave room for the nuts below. The picture shows
D2 of the four-bit adder. Build all levels in the same order.

1. Place D flat, posts up. Put the carriage G between the stops, open slots
   upward. Its fork belongs next to the pivot tab. On the last level use
   `cap` with the fixed `guide` or `twin-guide`, windows facing the positive
   end. The cap has no lever.
2. Fit four K keepers with their long toes inward, over the edges of G.
   Use M3 × 20 screws from above, one washer on each side and a nut below.
   Keep the head, washers and nut inside a 7 mm diameter. Tighten against
   the raised pads. Check 0.4 vertical running clearance over the carriage.
3. Place a 0.6 thick M4 washer on the pivot tab. Engage the **short end**
   of L between the two fork fingers. Insert an M4 × 25 screw from above
   with a washer under its head. Add a third washer and locknut below.
   Use washers of at most 9 OD. Adjust for smooth movement with slight
   resistance. A separate pin holds the selected stop during a turn.

![The gold P2 pin is seated next to the short end of L2. The wider grip on the right is pushed inward for zero.](images/fork.jpg)

   The [moving-lever model](../validation/README.md#four-bit-lever-retention)
   assumes 0.12 N·m of resisting torque at each pivot. This corresponds
   to 2.4 N applied tangentially at 50 mm on an unloaded lever. It is
   a starting point for a drag test. Do not use it as the nut tightening
   torque. Put witness marks on each carriage and frame.

4. At the lever side, push the wide grip **towards the frame for 0**.
   Pull it **out for 1**. The carriage moves the other way. At either
   stop, drop P through the tab by the fork into D, square shank first.
   Its 10 × 10 head should sit flat on G. Lift P **5 mm** to switch,
   hold it up while moving L, then let it drop into the second hole.
   Check for free seating at both ends. Return to 0. Leave the pins out
   while stacking the decks.
5. Turn to the opposite end of the deck. Looking towards the pivot, the
   slots from left to right are **1, 0, 2**. Match the tooth pattern to
   the map. Slide each R into its two vertical grooves from above, beam
   down, teeth up and the shoe with the small inside step **towards you**.
   Leave empty slots open. Lift each bar 23 and release. It must fall
   completely under its own weight.

![A low stripe on the left and a raised stripe on the right of the top guide](images/flag.jpg)

Only bars marked S on the map are indicators. Before fitting them, darken
the stepped end face and fill the 4 mm high recess with bright paint.
Fill the engraved numerals and
ticks on G in a contrasting colour. The stripe centre at rest is 4 above
the bar seat. The tick is at 14. A rise of 10 crosses the decision line.

## 4. Stack from the bottom up

Return the crank and every lever to SET or 0. Lower each completed level
over the four rods, keeping it horizontal. Let the guide towers below
come through the opening. The corner posts set the 40 pitch. Do not add
washers between decks.

- Even levels have the pivot on the **left** of the machine. Stepped ends
  point right (+X). Odd levels have the pivot at the **front**, with stepped
  ends pointing to the back (+Y). Turn the entire module, including its bars.
- Use the top row of the map for the cap. The chain reads
  from the back. The other three machines read from the right.
- Label each lever by signal and weight. For four bits the A levers run
  1, 2, 4, 8 bottom to top on the left. B follows the same order at the front.

### Four-bit packing list by level

Numbers in the last three columns are the N in `bar-N.stl`. A dash leaves
the slot empty. For example, R2.1 is `bar-9` and R2.2 displays S0.

| Level | Signal | G part | Step | Slot 1 | Slot 0 | Slot 2 |
|---|---|---|---|---:|---:|---:|
| D0 | A0 | slide | +X | – | 18 | – |
| D1 | B0 | slide | +Y | 35 | 25 | – |
| D2 | A1 | read-slide | +X | 9 | 18 | 0 |
| D3 | B1 | slide | +Y | 35 | 25 | 44 |
| D4 | A2 | read-slide | +X | 9 | 18 | 0 |
| D5 | B2 | slide | +Y | 35 | 25 | 44 |
| D6 | A3 | read-slide | +X | 9 | 18 | 0 |
| D7 | B3 | slide | +Y | 32 | 24 | 44 |
| D8 | read | twin-guide | +X | 0 | – | 0 |

Check each new layer for free return. At SET the cam should clear R0.0 by
1 and aligned teeth should clear the next bar by 0.8. Square up all four
columns. Aim for at most 0.3 offset between adjacent frames in either
direction. Fit the top M5 washers and nuts and tighten diagonally in small
steps. Recheck the slides after clamping. Insert one pin from the side
above each input tab and lower it into the zero position. Secure the foot cups under the
corners. Support the tall stack on a level, stable work surface and leave
room for your hand around the crank.

## 5. Turn and read

1. **SET, grip down.** Lift the pin of each bit to change, move its lever
   to the stop and reseat the pin. For 7 + 5 pull out A0, A1, A2, B0
   and B2. Push the other three grips in. Check all eight pin heads are
   flat against their tabs. Leave the levers alone while turning.
2. **READ, grip up.** Turn slowly clockwise from the front through half a
   turn. Hold the cam on its flat. Look straight into the windows from
   +X. Count only the stripes above the ticks.
3. **RESET.** Complete the turn until the grip points down. Check that all
   stripes return below their ticks before changing inputs. If a bar sticks
   or the crank resists, unload the cam and find the interference. Stop
   if a pin works loose or a carriage moves 1 mm or more from its mark.

![Four-bit readout showing only S3 and S2 high for 7 plus 5](images/read.jpg)

The two top windows are S4 and S3. Continue down the right column for S2,
S1 and S0. The drawing shows `01100`, or 8 + 4 = 12. On the one-bit
machine, left is carry and right is sum. Use the
[commissioning sequence](../validation/PHYSICAL.md) before relying on a
result. If a bit is wrong, compare the last bar that moved with
[the contact list](../machines/add4/links.csv) and check the next bar's
slot, stepped end and free travel.

## Rebuild the booklet

The compiler emits the maps and quantities. The optional [booklet source](bench.typ)
reads these files from `machines`. To typeset it again with Typst 0.15.1,
Inter and Arial, run this from the repository root.

```sh
typst compile --root . --pdf-standard 2.0 docs/bench.typ docs/GateMill.pdf
```
