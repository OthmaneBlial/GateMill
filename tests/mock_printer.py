"""Feed real PrusaSlicer paths to an offline, millimetre-only FFF printer mock."""

import argparse
import csv
import hashlib
import math
from pathlib import Path
import re
import struct
import subprocess
import tempfile


def replay(path, height, *, base=False):
    """Model the slicer's absolute XYZ/E dialect. Never open a device."""
    pos = dict.fromkeys('XYZE', 0.0)
    modes = set()
    layers = set()
    bridges = {33: [], 187: []}  # Bearing centres on the 220 mm bed.
    deposited = moves = 0
    estimate = None
    for line in path.read_text().splitlines():
        if line.startswith('; filament used [mm]'):
            estimate = float(line.split('=')[1])
        fields = line.partition(';')[0].split()
        if not fields:
            continue
        cmd, *args = fields
        if cmd in ('G21', 'G90', 'M82'):
            modes.add(cmd)
        elif cmd == 'G28':
            for key in 'XYZ':
                if not args or key in args:
                    pos[key] = 0.0
        elif cmd in ('G1', 'G0', 'G92'):
            prev = pos.copy()
            pos.update({arg[0]: float(arg[1:]) for arg in args if arg[0] in pos})
            assert all(math.isfinite(v) for v in pos.values())
            assert all(0 <= pos[k] <= 220 for k in 'XYZ'), line
            if cmd == 'G92':
                continue
            delta = pos['E'] - prev['E']
            if delta > 0 and any(pos[k] != prev[k] for k in 'XY'):
                assert modes == {'G21', 'G90', 'M82'}, modes
                layer = round(pos['Z'] / .2)
                assert abs(pos['Z'] - layer * .2) < 1e-4 and layer >= 1
                if base and 345 < layer <= 389:
                    # Check centrelines from Z=69 to 77.6 in the axle openings,
                    # then require transverse paths on the first roof layer.
                    lo, hi = sorted((prev['X']-110, pos['X']-110))
                    if layer < 389:
                        assert hi <= -4.3 or lo >= 4.3, ('blocked axle', line)
                    elif lo <= -4.3 and hi >= 4.3 and prev['Y'] == pos['Y']:
                        for y, paths in bridges.items():
                            if abs(pos['Y']-y) <= 7:
                                paths.append(pos['Y'])
                layers.add(layer)
                moves += 1
                deposited += delta
        elif cmd not in ('M104', 'M109', 'M106', 'M107', 'M84', 'M140', 'M190'):
            raise ValueError(f'Unsupported command {line}')
    assert layers == set(range(1, round(height / .2) + 1)), (height, len(layers))
    if base:
        for y, paths in bridges.items():
            paths.sort()
            assert paths and paths[0] <= y-5.5 and paths[-1] >= y+5.5, ('missing bridge', y)
            assert all(b-a <= .5 for a, b in zip(paths, paths[1:])), ('gap in bridge', y)
            print(f'MOCK bearing at Y={y} mm: {len(paths)} transverse roof paths')
    assert estimate is not None and math.isclose(estimate, deposited, rel_tol=.01), (estimate, deposited)
    return len(layers), moves, round(deposited, 2)


def slice_one(slicer, stl, data):
    count, = struct.unpack_from('<I', data, 80)
    assert len(data) == 84 + 50 * count and count
    xyz = [p for face in struct.iter_unpack('<12x9f2x', data[84:])
           for p in (face[:3], face[3:6], face[6:])]
    bounds = [(min(axis), max(axis)) for axis in zip(*xyz)]
    assert bounds[2][0] == 0 and all(0 < hi-lo <= 220 for lo, hi in bounds), bounds
    with tempfile.TemporaryDirectory() as tmp:
        job = Path(tmp) / 'mock.gcode'
        result = subprocess.run([
            slicer, '--export-gcode', '--bed-shape', '0x0,220x0,220x220,0x220',
            '--center', '110,110', '--layer-height', '0.2', '--first-layer-height', '0.2',
            '--nozzle-diameter', '0.4', '--filament-diameter', '1.75',
            '--fill-density', '20%', '--perimeters', '3', '--skirts', '0',
            '--output', str(job), str(stl)
        ], check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if re.search(r'warning|repair|error', result.stdout, re.I):
            raise ValueError(result.stdout)
        return replay(job, bounds[2][1], base=stl.name == 'base.stl')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('machines', type=Path, nargs='+')
    parser.add_argument('--slicer', default='prusa-slicer')
    parser.add_argument('--reports', type=Path, default=Path('build/mock'))
    args = parser.parse_args()
    args.reports.mkdir(parents=True, exist_ok=True)
    cache = {}
    for folder in args.machines:
        receipts = []
        for row in csv.DictReader((folder / 'bom.csv').read_text().splitlines()):
            stl = folder / 'stl' / row['stl']
            assert stl.resolve().parent == (folder / 'stl').resolve()
            data = stl.read_bytes()
            digest = hashlib.sha256(data).hexdigest()
            if digest not in cache:
                cache[digest] = slice_one(args.slicer, stl, data)
            count = int(row['quantity'])
            assert count > 0
            receipts.append((stl.name, count, *cache[digest], digest))
            print(f'MOCK {count} × {stl.name}: {cache[digest][0]} layers each', flush=True)
        with (args.reports / f'{folder.name}.csv').open('w', newline='') as f:
            writer = csv.writer(f, lineterminator='\n')
            writer.writerow(('stl', 'copies', 'layers_each', 'extruding_moves_each',
                             'filament_mm_each', 'sha256'))
            writer.writerows(receipts)
        print(f'{folder}: {sum(r[1] for r in receipts)} simulated parts, '
              f'{sum(r[1]*r[4] for r in receipts)/1000:.1f} m filament, no hardware')


if __name__ == '__main__':
    main()
