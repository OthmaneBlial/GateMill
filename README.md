# Compile code into a 3D-printable machine

With [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27),
run this from the repository root. Choose a new or empty output directory.

```sh
blood run -- examples/add4.gm build/add4
```

**256 of 256 sums passed** in the [gate network](machines/add4/simulation.csv)
and the [STL motion check](validation/motion/add4.csv). Two contact
simulations also produced every sum correctly, each over 266 crank turns.
One [held the selectors at their stops](validation/dynamics/add4.csv).
The other [let the levers, carriages and pins move](validation/README.md#four-bit-lever-retention).
Five settings also passed [ten turns each](validation/dynamics/add4-endurance.csv).
A [continuous simulation](validation/dynamics/switching.txt) lifted pins,
moved levers and turned the crank through the four examples below, then
returned to zero.

The [printer mock](validation/printing/add4.csv) replayed slicer paths for
21 distinct models covering 102 parts. **No machine has been printed or
tested on a bench.**

[Try the adder online](https://othmaneblial.github.io/GateMill/#simulator) ·
[Four-bit STL kit](https://othmaneblial.github.io/GateMill/kits/add4.zip) ·
[A4 assembly guide](docs/GateMill.pdf) · [Parts list](machines/add4/bom.csv) ·
[Hardware](machines/add4/hardware.csv)

![CAD rendering of the one-bit adder in an exploded view next to the four-bit crank adder at 7 plus 5](docs/images/compare.jpg)

The one-bit adder is shown open at left. The four-bit machine at right
uses eight levers, a hand crank and five rising flags. Both are CAD views
of the generated parts.

## From a function to a crank

[The source](examples/add4.gm) declares two unsigned four-bit inputs and
a five-bit result. The extra bit holds the final carry.

```text
fn add(a: u4, b: u4) -> u5 {
    a + b
}
```

GateMill lowers the function to [17 XOR, AND and OR gates](machines/add4/netlist.txt).
The router groups inputs that produce the same response and cuts that
logic into the teeth of 23 bars on nine decks. The crank lifts one bar.
Each lever sets which teeth line up with the bars above. A pair of
separate paths transmits either a zero or a one to the next bit.

The [Blood compiler](src) generates the meshes, [bar map](machines/add4/plan.svg),
[part positions](machines/add4/assembly.csv) and [44 contacts](machines/add4/links.csv).
It needs no external CAD tool. The [mechanism notes](docs/MECHANISM.md)
explain the drive, stroke and clearances.

## Set, turn, read

With the crank down, lift an input's square pin 5 mm. Push its lever in
for 0 or pull it out for 1. Drop the pin back in to hold the setting.
Set A on the left and B at the front. Weights run 1, 2, 4, 8 from bottom
to top. Check that all eight pins are seated. Turn the crank half a turn
and read the stripes above their ticks. Complete the turn to reset before
changing the inputs.

| Inputs | A3…A0 | B3…B0 | Simulated S4…S0 | Sum |
|---|---|---|---|---:|
| 0 + 0 | `0000` | `0000` | `00000` | 0 |
| 7 + 5 | `0111` | `0101` | `01100` | 12 |
| 15 + 1 | `1111` | `0001` | `10000` | 16 |
| 15 + 15 | `1111` | `1111` | `11110` | 30 |

## Build in stages

Follow the [illustrated assembly steps](docs/ASSEMBLY.md). Start with
the short stack to check free return and pin fit. Each build directory
contains a complete set of parts, maps and simulation results.

| Program | Machine | Settings | Printed pieces needed |
|---|---|---:|---:|
| [and.gm](examples/and.gm) | [AND gate](machines/and) | 4 | 35 |
| [chain.gm](examples/chain.gm) | [AND driving XOR](machines/chain) | 8 | 45 |
| [add1.gm](examples/add1.gm) | [One bit with carry](machines/add1) | 4 | 36 |
| [add4.gm](examples/add4.gm) | [Four bits with carry](machines/add4) | 256 | 102 |

A source file defines one function. Use two distinct inputs of equal
width from `u1` through `u4`, each used once. Addition widens the result
by one bit. Bitwise `&`, `|` and `^` preserve the width. A third `u1` input
is allowed for chains such as `(a & b) ^ z`.

## Repeat the checks

```sh
blood test --frozen --release
blood run -- examples/add4.gm
```

Omitting the destination runs the gate simulation alone. The
[test bench](validation/README.md) covers byte-for-byte regeneration,
mesh integrity, clearance sweeps, contact dynamics and offline printing.
The [physical log](validation/PHYSICAL.md) lists the measurements, repeat
trials and mechanical risks still to be checked.
