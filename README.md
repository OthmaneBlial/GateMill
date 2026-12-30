# Compile code into a 3D-printable machine

GateMill targets a hand-cranked adder. Check the [input](examples/add4.gm)
with [Blood 0.0.27](https://github.com/anomalyco/blood/releases/tag/v0.0.27).

```sh
blood run -- examples/add4.gm
```

```text
fn add(a: u4, b: u4) -> u5 {
    a + b
}
```

A file declares one combinational function. Both inputs have the same unsigned
width, `u1` through `u4`. Use both names once, in either order. Addition
returns one extra bit for carry. Bitwise `&`, `|` and `^` preserve the width.

Pass a new directory as the second argument to write `netlist.txt` and
`simulation.csv`. The four-bit example produces 17 gates. Its 256 simulated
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
