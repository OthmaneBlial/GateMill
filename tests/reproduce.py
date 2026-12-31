"""Rebuild into an empty directory and compare geometry, traces and print hashes."""

from hashlib import sha256
import math
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check import check
from geometry import rows
from mock_printer import replay


def compare(reference, new):
    files = {f.relative_to(reference) for f in reference.rglob('*') if f.is_file()}
    assert files == {f.relative_to(new) for f in new.rglob('*') if f.is_file()}
    for name in sorted(files):
        assert (reference/name).read_bytes() == (new/name).read_bytes(), reference/name


def printer_checks(job):
    program = 'G21\nG90\nM82\nG1 X12 Z0.2 E1\nG92 E0\nG1 Y20 Z0.4 E2\n; filament used [mm] = 3\n'
    job.write_text(program)
    assert replay(job, .4) == (2, 2, 3)
    for old, new in [('G90', 'G91'), ('X12', 'X221'), ('Z0.2', 'Z0.4'),
                     ('E2', 'E0'), ('= 3', '= 4'), ('filament', 'missing')]:
        job.write_text(program.replace(old, new))
        try:
            replay(job, .4)
        except (ValueError, AssertionError):
            continue
        raise AssertionError(f'printer accepted {old} replaced by {new}')


def contact_report(out, suffix='', focused=False, cycles=3):
    """Reconstruct each stored model answer from the recorded stripe heights."""
    truth = rows(out/'simulation.csv')
    names = [name for name in ('a', 'b', 'z') if name in truth[0]]
    targets = {(0, 0), (7, 5), (15, 1), (15, 15), (14, 15)}
    flags = {r['signal']+'_mm' for r in rows(out/'assembly.csv')
             if r['id'].startswith('R') and r['signal'].startswith('S')}
    moving = suffix in ('-moving', '-endurance')
    expected = {}
    for row in truth:
        key = tuple(int(row[n]) for n in names)
        repeat = len(truth) <= 8 or key in targets
        if repeat or not focused:
            for cycle in range(1, cycles+1 if repeat else 2):
                expected[key, cycle] = int(row['reference'])
    report = Path('validation/dynamics')/f'{out.name}{suffix}.csv'
    for row in rows(report):
        key = tuple(int(row[n]) for n in names)
        value = expected.pop((key, int(row['cycle'])))
        assert all(math.isfinite(float(v)) for v in row.values()), (report, row)
        assert float(row['friction']) == (.35 if suffix else .20)
        assert {k for k in row if k.startswith('S')} == flags
        high = sum(1 << int(k[1]) for k in flags if float(row[k]) >= 10)
        assert high == int(row['model_output']) == value, (report, row)
        assert 0 <= float(row['reset_mm']) < .25 and 0 <= float(row['max_penetration_mm']) < .25
        assert 0 <= float(row['max_lag_deg']) < math.degrees(.15)
        assert 0 < float(row['peak_drive_Nm']) <= .45
        assert ('pivot_drag_Nm' in row) == moving
        if moving:
            assert float(row['pivot_drag_Nm']) == .12
            assert 0 <= float(row['max_drift_mm']) < 1 and 0 <= float(row['pin_lift_mm']) < 1
        if out.name == 'chain':
            active = [i for i in (0, 1) if float(row[f'R2.{i}_mm']) >= 10]
            assert active == [key[0] & key[1]]
    assert not expected, (report, len(expected))


def switching_report(out):
    """Replay the recorded lever flips and read the stripes without a physics engine."""
    width = 4 if out.name == 'add4' else 1
    targets = {(int(r['a']), int(r['b'])) for r in rows(out/'simulation.csv')}
    first = [(7, 5), (15, 1), (15, 15)] if width == 4 else [(1, 0), (1, 1), (0, 1)]
    start = [(0, 0), *first, (0, 0)] + [max(targets), (0, 0)]*10
    path = Path('validation/dynamics')/f'{out.name}-sweep.txt'
    log = iter(path.read_text().splitlines())
    assert next(log).split()[0] == out.name and next(log).startswith('Convex bars')
    levers, pairs = [0, 0], []
    moves = 0
    for line in log:
        f = line.split()
        if f[0].startswith('L'):
            d, state = int(f[0][1:]), int(f[2])
            assert 0 <= d < 2*width
            levers[d % 2] ^= 1 << (d//2)
            assert (levers[d % 2] >> (d//2)) & 1 == state
            assert abs(float(f[4])-10*state) < .25 and abs(float(f[8])) < .25
            assert 0 <= float(f[-2]) < .25
            moves += 1
            continue
        a, b = levers
        assert f[:9] == f'Turn {len(pairs)+1} {a} + {b} = {a+b} flags {a+b:0{width+1}b}'.split()
        assert 0 <= float(f[10]) < 1 and 0 <= float(f[14]) < 1
        data = next(log).split()
        assert data[0] == 'travel' and data[width+2] == 'reset'
        travel = list(map(float, data[1:width+2]))
        assert all(math.isfinite(z) for z in travel)
        assert sum(1 << i for i, z in enumerate(travel) if z >= 10) == a+b
        assert 0 <= float(data[-4]) < .25 and 0 <= float(data[-1]) < .25
        pairs.append((a, b))
    assert pairs[:25] == start and pairs[-1] == (0, 0)
    assert moves == (434 if width == 4 else 44)
    assert len(pairs) == (281 if width == 4 else 25)
    if width == 4:
        assert set(pairs[25:]) == targets


def verify(tmp):
    printer_checks(tmp/'mock.gcode')
    site = Path('site')
    assert (site/'GateMill.pdf').read_bytes() == Path('docs/GateMill.pdf').read_bytes()
    for source in sorted(Path('examples').glob('*.gm')):
        name = source.stem
        out = tmp/name
        subprocess.run(['./gatemill', source, out], check=True)
        machine = Path('machines')/name
        compare(machine, out)
        with ZipFile(site/'kits'/f'{name}.zip') as kit:
            for path in [source, *machine.rglob('*')]:
                if path.is_file():
                    assert kit.read(f'GateMill-{name}/{path.as_posix()}') == path.read_bytes(), path
        check(out, tmp/'motion')
        contact_report(out)
        if name == 'add4':
            contact_report(out, '-friction-035', focused=True)
            contact_report(out, '-moving')
            contact_report(out, '-endurance', focused=True, cycles=10)
        elif name in ('chain', 'add1'):
            contact_report(out, '-moving', cycles=10)
        if name in ('add1', 'add4'):
            switching_report(out)
        plan = ET.parse(out/'plan.svg')
        for r in rows(out/'assembly.csv'):
            if r['id'].startswith('R'):
                cell = plan.find(f".//*[@id='{r['id']}']")
                assert cell is not None
                assert f"{r['id']}  ·  {r['part']}  ·  {r['signal']}" in ''.join(cell.itertext())
        actual = rows(out/'bom.csv')
        printed = rows(Path('validation/printing')/f'{name}.csv')
        assert len(actual) == len(printed)
        for part, receipt in zip(actual, printed):
            assert (part['stl'], part['quantity']) == (receipt['stl'], receipt['copies'])
            assert sha256((out/'stl'/part['stl']).read_bytes()).hexdigest() == receipt['sha256']
            assert int(receipt['layers_each']) > 0 and int(receipt['extruding_moves_each']) > 0
    compare(Path('validation/motion'), tmp/'motion')
    assert (site/'add4.csv').read_bytes() == (tmp/'motion/add4.csv').read_bytes()
    busy = tmp/'add4'
    refused = subprocess.run(['./gatemill', 'examples/and.gm', busy], capture_output=True)
    assert refused.returncode and b'destination must be empty' in refused.stderr
    compare(Path('machines/add4'), busy)


if __name__ == '__main__':
    with TemporaryDirectory() as work:
        verify(Path(work))
