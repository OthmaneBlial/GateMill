# Physical commissioning log

**No material printed. No machine assembled. Zero physical turns.**
The following is a test plan. The [software results](README.md) are kept
separately. Enter observations here only after testing real parts.

| Assembly | Printed | Assembled | Physical turns | Result |
|---|---:|---:|---:|---|
| AND | 0 | 0 | 0 | Pending |
| AND → XOR | 0 | 0 | 0 | Pending |
| One bit with carry | 0 | 0 | 0 | Pending |
| Four bits with carry | 0 | 0 | 0 | Pending |

## Before loading the stack

Record commit, printer, material, nozzle, layer height, wall count, infill,
XY compensation and any hand finishing. Use the [assembly guide](../docs/ASSEMBLY.md).
Check both ends of a bar and both extremes of the lever travel.

| Feature | Nominal target (mm) | Measured |
|---|---|---|
| Bar thickness / guide slot | 8.0 / 8.6 | — |
| Bar length / distance between end walls | 120.0 / 120.6 | — |
| Keeper clearance above carriage | 0.4 | — |
| Carriage stroke / deck pitch | 10 / 40 | — |
| Pin shank / carriage socket | 5 × 5 / 5.6 × 5.6 | — |
| Frame socket along / across stroke | 5.8 / 6.4 | — |
| Pin engagement / lift to switch inputs | 4 / 5 | — |
| Tooth height from bar seat / gap at SET | 39.2 / 0.8 | — |
| Shaft / bearing width | 8.0 / 8.6 | — |
| Cam clearance at SET / rise at READ | 1 / 22 | — |

Lift each bar by hand and release it ten times. Watch for sticking,
especially under an off-centre load. Mark a line across crank, shaft and
cam to reveal slip. Put witness marks on each carriage at the two stops.
Lift each pin 5 mm, move the lever to the other stop and release the pin.
Repeat in both directions. Check that the head rests flat after each
change. Watch for a pin rising out of its seat or a carriage moving
1 mm or more under load. Stop and record any failed engagement.

## Order of trials

Use slow turns. Pause at READ, record the stripe centres, then finish the
revolution. Do not assist a return. Record any intervention as a failed
cycle. Check for wear and loss of alignment before moving to the next build.

1. **AND.** Try 00, 01, 10 and 11. Only 11 should raise S0.
2. **AND → XOR.** Run each of the [eight settings](../machines/chain/simulation.csv)
   at least ten times. Exactly one of R2.0 (false) and R2.1 (true) should rise.
   Expect about 20.4 mm there and 19.6 mm at a high S0. Flip Z between
   runs. Confirm the same AND state drives the opposite output.
3. **One bit.** Test 00, 01, 10 and 11, expecting 00, 01, 01 and 10
   in carry/sum order. Repeat 11 then 00 ten times to check release.
4. **Four bits.** Use the table below. Repeat each case ten times without
   changing the levers. Then alternate 15 + 15 and 0 + 0 for ten pairs,
   reseating every pin at each change.
   If these pass, try the [full input table](../machines/add4/simulation.csv).

| A | B | A3…A0 | B3…B0 | Expected S4…S0 | What to watch | Observed |
|---:|---:|---|---|---|---|---|
| 0 | 0 | 0000 | 0000 | 00000 | All indicators down | — |
| 7 | 5 | 0111 | 0101 | 01100 | Two high stripes, weights 8 and 4 | — |
| 15 | 1 | 1111 | 0001 | 10000 | Carry through all four slices | — |
| 15 | 15 | 1111 | 1111 | 11110 | Four simultaneous highs | — |
| 14 | 15 | 1110 | 1111 | 11101 | Highest estimated guide load at μ = 0.30 | — |

## Per-turn record

Copy one row per attempt. Measure travel from each stripe's own SET
position. Read a high at or above 10 mm of rise. A stripe covering the
tick is an ambiguous reading to investigate. Note the smallest high, largest
low, residual lift, selector drift, pin lift, operating force and any scuffing.

| Date / build | Inputs | Turn | Expected | Observed | Travel (mm) | Returned freely | Notes |
|---|---|---:|---|---|---|---|---|
| — | — | — | — | — | — | — | — |

If a test fails, locate the first stage that disagrees with the contact
list. Check tooth orientation, lever seating, bent bars, first-layer
bulges and frame squareness before changing a dimension. Update the
[part parameters](../src/parts.blood) or [routing](../src/route.blood),
regenerate into a fresh directory, repeat the software checks and retest
the smallest affected stack. Keep the failed measurements.

Unresolved until a build exists are printed clearances, bridge sag,
sliding friction, guide binding, gravity return, pin fit, pivot drag, shaft bonding,
frame stiffness and wear over repeated turns.
