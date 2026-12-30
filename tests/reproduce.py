"""Rebuild into an empty directory and compare geometry, traces and print hashes."""

from hashlib import sha256
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
from tempfile import TemporaryDirectory

from check import check
from geometry import rows


def compare(reference, new):
    files = {f.relative_to(reference) for f in reference.rglob('*') if f.is_file()}
    assert files == {f.relative_to(new) for f in new.rglob('*') if f.is_file()}
    for name in sorted(files):
        assert (reference/name).read_bytes() == (new/name).read_bytes(), reference/name


def verify(tmp):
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
