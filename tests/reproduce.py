"""Rebuild into an empty directory and compare geometry, traces and print hashes."""

from hashlib import sha256
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory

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


def verify(tmp):
    printer_checks(tmp/'mock.gcode')
    for source in sorted(Path('examples').glob('*.gm')):
        name = source.stem
        out = tmp/name
        subprocess.run(['./gatemill', source, out], check=True)
        compare(Path('machines')/name, out)
        check(out, tmp/'motion')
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
    busy = tmp/'add4'
    refused = subprocess.run(['./gatemill', 'examples/and.gm', busy], capture_output=True)
    assert refused.returncode and b'destination must be empty' in refused.stderr
    compare(Path('machines/add4'), busy)


if __name__ == '__main__':
    with TemporaryDirectory() as work:
        verify(Path(work))
