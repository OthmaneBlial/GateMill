"""Conservative square envelopes around the BOM's round fasteners and axle."""

from itertools import combinations, product
import numpy as np
from geometry import bounds, envelope, overlaps, rotation, rows


def stack(x, y, *sections):
    return np.array([[[x-r, y-r, lo], [x+r, y+r, hi]] for r, lo, hi in sections])


def fixtures(m, path):
    top = 40*len(m.inputs)-4
    keepers = [k for k in m.parts if k.startswith('K')]
    stock = {r['item']: int(r['quantity']) for r in rows(path/'hardware.csv')}
    assert stock == {
        '8 mm round shaft x 220 mm': 1, f'M5 threaded rod x {top+104} mm': 4,
        'M5 nut': 8, 'M5 washer OD 10 mm': 8,
        'M3 x 20 mm screw': len(keepers), 'M3 nut': len(keepers), 'M3 washer': len(keepers)*2,
        'M4 x 25 mm pivot screw': len(m.inputs), 'M4 locknut': len(m.inputs),
        'M4 flat washer 0.6 mm': 3*len(m.inputs),
    }
    hardware = {'shaft': np.array([[[-4, -130, -19], [4, 90, -11]]])}
    for i in range(4):
        x, y, _ = m.origins[f'F{i}']
        hardware[f'rod{i}'] = stack(x, y, (2.5, -96, top+8), (5, -94, -88), (5, top, top+6))
    for k in keepers:
        x, y, z = m.origins[k]
        hardware['screw'+k] = stack(x, y, (1.5, z-16.5, z+3.5),
                                     (3.5, z+3, z+6.5), (3.5, z-13, z-9.4))
    for d in m.inputs:
        x, y, z = m.origins[f'L{d}']
        hardware[f'pin{d}'] = stack(x, y, (2, z-19.4, z+5.6), (4.5, z-.6, z),
                                     (4.5, z+5, z+9.6), (4.5, z-15.6, z-9.6))
    for a, b in combinations(hardware, 2):
        assert not overlaps(hardware[a], hardware[b]), (a, b)
    all_metal = np.concatenate(list(hardware.values()))
    for k, shape in m.fixed.items():
        rise = np.array([0, 0, 23 if k.startswith('R') else 0])
        assert not overlaps(envelope(shape, 0, m.axis(k)+rise), all_metal), k
    for part in ('crank', 'collar'):
        assert not overlaps(m.shapes[part], np.array([[[-4, -4, 0], [4, 4, 12]]]))
    rim = m.meshes['cam'].vertices[:, :2]
    assert np.isclose(np.linalg.norm(rim, axis=1).min(), 4.2)
    return hardware


def stacking(m, hardware):
    """Lower each assembled deck onto the bare rods with all levers at zero."""
    up = [0, 0, np.inf]
    installed = [v for k, v in m.fixed.items() if k.startswith('F')]
    installed.append(hardware['shaft'])
    installed.extend(hardware[f'rod{i}'][:1] for i in range(4))
    for d in range(len(m.inputs)+1):
        deck = [m.fixed[f'D{d}'], m.fixed[f'G{d}']]
        for i in range(4):
            deck.extend([m.fixed[f'K{d}.{i}'], hardware[f'screwK{d}.{i}']])
        if d in m.inputs:
            lever = f'L{d}'
            corners = np.array(list(product(*bounds(m.shapes['lever']).T)))
            arm = corners @ rotation(*m.angles[lever]).T + m.origins[lever]
            deck.extend([hardware[f'pin{d}'], np.array([[arm.min(0), arm.max(0)]])])
        for key in m.rails[d]:
            bar = m.fixed[key]
            assert not overlaps(envelope(bar, 0, up), np.concatenate(deck)), key
            deck.append(bar)
        fitted = np.concatenate(deck)
        assert not overlaps(envelope(fitted, 0, up), np.concatenate(installed)), d
        installed.append(fitted)


def sightlines(m):
    """Keep 4.8 mm of each 5 mm window clear for the full travel of the stripe."""
    for k in m.markers:
        d = int(k[1:].split('.')[0])
        axis = d % 2
        center = bounds(m.fixed[k]).mean(0)
        ray = np.array([center-2.4, center+2.4])
        ray[:, axis] = [center[axis]+59, 150]
        ray[:, 2] = [40*d+2, 40*d+6+23-.8*d]
        for other, shape in m.fixed.items():
            if k == other:
                continue
            shift = m.axis(k) if m.slides.get(k) != m.slides.get(other) else 0
            rise = np.array([0, 0, 23 if other[0] == 'R' else 0])
            slide = m.axis(other) if m.slides.get(k) != m.slides.get(other) else 0
            assert not overlaps(envelope(ray, 0, shift)[None],
                                envelope(shape, 0, slide+rise)), (k, other)
