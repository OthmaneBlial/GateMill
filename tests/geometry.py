"""Reconstruct rigid solids from the emitted STL files, independently of Blood."""

import csv
from collections import Counter, defaultdict
from pathlib import Path
import math
import struct

import manifold3d as m3d
import numpy as np
import trimesh


def rows(path):
    return list(csv.DictReader(Path(path).read_text().splitlines()))


def read_mesh(path, count):
    data = path.read_bytes()
    assert data.startswith(b'GateMill mm') and len(data) == 84 + 50*count
    assert struct.unpack_from('<I', data, 80)[0] == count
    records = np.frombuffer(data, dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)),
                                         ('attr', '<u2')], offset=84)
    t = records['v'].astype(float)
    normals = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    assert np.all(lengths > 1e-6) and np.allclose(normals/lengths[:, None], records['n'], atol=1e-5)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume, path
    assert mesh.bounds[0, 2] == 0 and np.all(mesh.extents <= 220), path
    body = m3d.Manifold(m3d.Mesh(mesh.vertices.astype('f'), mesh.faces.astype('I')))
    assert body.status() == m3d.Error.NoError and len(body.decompose()) == 1 and body.volume() > 0
    assert math.isclose(body.volume(), mesh.volume, rel_tol=1e-6)
    return mesh


def boxes(mesh, split=None):
    """Pair horizontal faces of each grid column, then coalesce adjacent boxes."""
    columns = defaultdict(list)
    for t, n in zip(mesh.triangles.round(4), mesh.face_normals):
        if abs(n[2]) < .5:
            continue
        x, y, z = t.min(0)
        u, v, _ = t.max(0)
        columns[x, u, y, v].append((z, round(n[2])))
    spans = []
    for xy, hits in columns.items():
        hits.sort()
        assert len(hits) % 4 == 0
        for i in range(0, len(hits), 4):
            (lo, a), p, (hi, b), q = hits[i:i+4]
            assert p == (lo, -1) and q == (hi, 1) and a == -1 and b == 1
            # Keep guide floors and pin heads continuous. Seams can produce
            # spurious deep contacts between almost parallel boxes.
            if split and lo < split < hi:
                spans.append((*xy, lo, split))
                lo = split
            spans.append((*xy, lo, hi))
    for _ in range(2):
        for k in (0, 2, 4):
            groups = defaultdict(list)
            for s in spans:
                groups[s[:k]+s[k+2:]].append(s[k:k+2])
            spans = []
            for side, pairs in groups.items():
                merged = []
                for lo, hi in sorted(pairs):
                    if merged and merged[-1][1] == lo:
                        merged[-1] = (merged[-1][0], hi)
                    else:
                        merged.append((lo, hi))
                spans.extend(side[:k]+r+side[k:] for r in merged)
    result = np.array(spans).reshape(-1, 3, 2).transpose(0, 2, 1)
    assert math.isclose(np.prod(result[:, 1]-result[:, 0], axis=1).sum(), mesh.volume,
                        rel_tol=2e-6)
    if split == 4:
        for x in (-55, 55):
            floor = np.array([[x-5, -26, 0], [x+5, 26, 4]])
            assert any(np.all(lo <= floor[0]) and np.all(hi >= floor[1]) for lo, hi in result)
    return result


def rotation(roll, yaw):
    s, c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))
    a, b = math.sin(math.radians(roll)), math.cos(math.radians(roll))
    return np.array([[c, -s*b, s*a], [s, c*b, -c*a], [0, a, b]]).round(12)


def bounds(box):
    return np.array([box[:, 0].min(0), box[:, 1].max(0)])


def envelope(box, lo, hi):
    return box + np.stack([np.broadcast_to(v, 3) for v in (lo, hi)])


def overlaps(a, b):
    # A shared face is a valid bearing or stop. Only positive volume interferes.
    gap = np.minimum(a[:, None, 1], b[:, 1]) - np.maximum(a[:, None, 0], b[:, 0])
    return np.any((gap > 1e-5).all(axis=2))


class Machine:
    def __init__(self, path):
        bom = rows(path/'bom.csv')
        self.parts = {r['id']: r for r in rows(path/'assembly.csv')}
        qty = Counter(r['part']+'.stl' for r in self.parts.values())
        assert qty == {r['stl']: int(r['quantity']) for r in bom}
        assert set(qty) == {s.name for s in (path/'stl').glob('*.stl')}
        self.meshes = {r['stl'][:-4]: read_mesh(path/'stl'/r['stl'], int(r['triangles']))
                       for r in bom}
        splits = {r['part']: 4 for k, r in self.parts.items() if k.startswith('G')}
        splits['pin'] = 8
        self.shapes = {k: boxes(m, splits.get(k)) for k, m in self.meshes.items() if k != 'cam'}
        self.rails = defaultdict(list)
        self.fixed = {}
        self.pins = {}
        self.slides = {}
        self.markers = {}
        self.inputs = {}
        self.origins = {}
        self.angles = {}
        for key, row in self.parts.items():
            pos = np.array([float(row[k+'_mm']) for k in 'xyz'])
            self.origins[key] = pos
            turn = float(row['yaw_deg'])
            roll = float(row['roll_deg'])
            self.angles[key] = roll, turn
            if key[0] in 'EJHL':
                continue
            shape = self.shapes[row['part']] @ rotation(roll, turn).T + pos
            if key[0] == 'P':
                d = int(key[1:])
                assert row['signal'] == self.inputs[d]
                self.pins[d] = np.sort(shape, axis=1)
                continue
            self.fixed[key] = np.sort(shape, axis=1)
            if key[0] in 'GR':
                d = int(key[1:].split('.')[0])
                if key[0] == 'G' and row['part'] in ('slide', 'read-slide'):
                    self.inputs[d] = row['signal']
                if key[0] == 'R':
                    self.rails[d].append(key)
                    if row['signal'].startswith('S'):
                        self.markers[key] = int(row['signal'][1:])
                if d in self.inputs:
                    self.slides[key] = d
        self.links = rows(path/'links.csv')
        self.cases = rows(path/'simulation.csv')

    def axis(self, key):
        d = self.slides.get(key)
        if d is None:
            return np.zeros(3)
        return np.array([0., 10., 0.]) if d % 2 else np.array([10., 0., 0.])
