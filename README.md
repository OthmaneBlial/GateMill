# Compile code into a 3D-printable machine

Generate the [hand-cranked four-bit adder](machines/add4)
with [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27).

```sh
blood run -- examples/add4.gm build/add4
```

[A4 workshop guide](docs/GateMill.pdf) · [Illustrated steps](docs/ASSEMBLY.md) · [STL files](machines/add4/stl) ·
[Physical test plan](validation/PHYSICAL.md)

```text
fn add(a: u4, b: u4) -> u5 {
    a + b
}
```

A file declares one combinational function. Both inputs have the same unsigned
width, `u1` through `u4`. Use both names once, in either order. Addition
returns one extra bit for carry. Bitwise `&`, `|` and `^` preserve the width.

The compiler writes STL files, a [printable assembly sheet](machines/add4/plan.svg),
part counts, hardware, placements, contacts,
the netlist and a simulation table to a new directory. The four-bit example produces 17 gates. Its 256 simulated
results agree with integer addition. Run `blood test` to repeat the checks.

## First mechanism

```sh
blood run -- examples/and.gm build/and
```

The [AND fixture](machines/and) uses two perpendicular sliding carriages and
a vertical follower. The cam lifts the bottom bar. Each lever selects which
teeth align with the next bar. Release the cam and gravity should reset the
stack. [All four ideal positions](validation/motion/and.csv) matched AND.
[Virtual printing](validation/printing/and.csv) replayed PrusaSlicer paths
without sending anything to a printer. Hardware remains untested.

[Chain two gates](examples/chain.gm) with three one-bit inputs and
`(a & b) ^ z`. The [mechanism notes](docs/MECHANISM.md) describe the two
carry paths and why the stack uses one eccentric cam.

## Four-bit results

All [256 gate simulations](machines/add4/simulation.csv) and [256 rigid
mechanism settings](validation/motion/add4.csv) passed. The [printer
mock](validation/printing/add4.csv) replayed paths for 20 distinct STL
files covering 94 printed pieces. No parts have been physically tested.
