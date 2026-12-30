"""Kinematic checks against STL surfaces, including the complete vertical sweep."""

import argparse
import csv
from itertools import combinations, product
from pathlib import Path
from math import cos, sin, radians

import numpy as np
from hardware import fixtures, sightlines, stacking
from geometry import Machine, bounds, envelope, overlaps, rotation


def polar(m, key):
    """The stationary axle is parallel to Y, with the handle down at SET."""
    origin = m.origins[key]
    assert np.array_equal(origin[[0, 2]], [0, -15])
    assert m.angles[key] == (90, 0)
    mesh = m.meshes[m.parts[key]['part']]
    return mesh.vertices @ rotation(90, 0).T


def drive(m, hardware):
    # The complete swept cylinders clear all fixed solids except the follower.
    for key in ('H', 'J0', 'J1', 'E'):
        v = polar(m, key)
        r = np.linalg.norm(v[:, [0, 2]], axis=1).max()
        hull = np.array([[-r, v[:, 1].min(), -r], [r, v[:, 1].max(), r]]) + m.origins[key]
        for k, shape in m.fixed.items():
            if key == 'E' and k == 'R0.0':
                continue
            assert not overlaps(hull[None], envelope(shape, 0, m.axis(k))), (key, k)
        for k, fixed in hardware.items():
            if k != 'shaft':
                assert not overlaps(hull[None], fixed), (key, k)
        for d, pin in m.pins.items():
            assert not overlaps(hull[None], envelope(pin, 0, m.axis(f'G{d}'))), (key, d)
    cam = polar(m, 'E')
    angles = np.radians(np.arange(0, 361))
    heights = np.cos(angles)[:, None]*cam[:, 2] - np.sin(angles)[:, None]*cam[:, 0]
    lifts = np.maximum(0, heights.max(axis=1)-15)
    assert np.isclose(heights[0].max(), 14) and np.isclose(lifts[180], 22)
    assert lifts[0] == lifts[-1] == 0 and min(lifts[179], lifts[181]) > lifts[180]
    assert 22.60 < lifts.max() < 22.75
    base = m.fixed['R0.0'][0]
    assert base[0, 0]+10 <= -38 and base[1, 0] >= 38
    assert np.allclose(base[:, 1:], [[-4, 0], [4, 8]])
    return heights.max(axis=1)-15


def mesh_links(m):
    """Read teeth from contact patches. Never use a mask number to infer motion."""
    # Allow selector drift, driver end play, receiver side play, guide play and deck registration.
    offset = 1.0 + 4*.3
    contacts = {}
    evidence = set()
    closest = float('inf')
    for d, signal in m.inputs.items():
        for low, high in product(m.rails[d], m.rails[d+1]):
            for s in (0, 1):
                lower = m.fixed[low] + s*m.axis(low)
                patches = []
                for t in (0, 1):
                    upper = m.fixed[high] + t*m.axis(high)
                    land = upper[upper[:, 0, 2].argmin()]
                    assert land[0, 2] == (d+1)*40
                    tips = lower[np.isclose(lower[:, 1, 2], land[0, 2]-.8)]
                    hits = []
                    for tip in tips:
                        xy = np.array([np.maximum(tip[0, :2], land[0, :2]),
                                       np.minimum(tip[1, :2], land[1, :2])])
                        widths = xy[1]-xy[0]
                        if min(widths) > 0:
                            assert np.isclose(widths.prod(), 56)
                            # The worst overlap on each axis occurs at one of the two extremes.
                            worst = np.minimum.reduce([
                                np.minimum(tip[1, :2]+dx, land[1, :2]) -
                                np.maximum(tip[0, :2]+dx, land[0, :2]) for dx in (-offset, offset)
                            ])
                            assert min(worst) > 0 and worst.prod() >= 42.4-1e-5, (low, high, worst)
                            hits.append((*xy.mean(0), tip[1, 2], land[0, 2]))
                        else:
                            closest = min(closest, -min(widths))
                    assert len(hits) <= 1
                    patches.append(hits)
                assert patches[0] == patches[1]
                if patches[0]:
                    x, y, tip, land = patches[0][0]
                    evidence.add((low, high, signal, s, x, y, round(tip, 2), land))
                    contacts.setdefault((low, s), []).append((high, round(land-tip, 3)))
    expected = {(r['from'], r['to'], r['selector'], int(r['state']), float(r['x_mm']),
                 float(r['y_mm']), float(r['tip_z_mm']), float(r['land_z_mm'])) for r in m.links}
    assert evidence == expected and len(evidence) == len(m.links), evidence ^ expected
    assert closest-offset >= .3-1e-5, closest
    return contacts, closest


def propagate(m, contacts, switches, stroke):
    lift = {'R0.0': stroke}
    for d in m.inputs:
        for low in m.rails[d]:
            for high, gap in contacts.get((low, switches[d]), []):
                motion = max(0, lift.get(low, 0)-gap)
                if motion:
                    assert high not in lift, (high, low)
                    lift[high] = round(motion, 4)
    return lift


def swept_pairs(m):
    """Test independent full selector travel at SET, plus static frame interfaces."""
    candidates = []
    shells = {k: bounds(b) for k, b in m.fixed.items()}
    for a, b in combinations(m.fixed, 2):
        delta = m.axis(a)
        opposite = m.axis(b)
        if m.slides.get(a) == m.slides.get(b):
            delta = opposite = 0
        reach = envelope(shells[a], -opposite, delta)
        if not overlaps(envelope(reach, [0, 0, -23], [0, 0, 23])[None], shells[b][None]):
            continue
        assert not overlaps(envelope(m.fixed[a], -opposite, delta), m.fixed[b]), ('SET', a, b)
        if 'R' in (a[0], b[0]):
            candidates.append((a, b))
    return candidates


def sweep(m, pairs, states):
    """Relative height is monotone in cam rise, even after one bar makes contact."""
    checks = 0
    for a, b in pairs:
        ranges = {}
        for switches, peak in states:
            key = tuple(switches.get(m.slides.get(k), 0) for k in (a, b))
            lo, hi = ranges.get(key, (0, 0))
            diff = peak.get(a, 0)-peak.get(b, 0)
            ranges[key] = min(lo, diff), max(hi, diff)
        for (u, v), (lo, hi) in ranges.items():
            lift = envelope(m.fixed[a]+m.axis(a)*u, [0, 0, lo], [0, 0, hi])
            assert not overlaps(lift, m.fixed[b]+m.axis(b)*v), (a, b, u, v, lo, hi)
            checks += 1
    return checks


def lever_overlap(arm, angle, blocks):
    """Separating-axis test in XY, with the pin vertical."""
    dirs = rotation(0, angle)[:2, :2]
    reach = np.abs(dirs)
    a = (arm[:, 1]-arm[:, 0])/2
    b = (blocks[:, 1]-blocks[:, 0])/2
    delta = blocks.mean(1)[None]-arm.mean(1)[:, None] @ rotation(0, angle).T
    z = abs(delta[:, :, 2]) < a[:, None, 2]+b[:, 2]-1e-6
    world = abs(delta[:, :, :2]) < (a[:, None, :2] @ reach.T)+b[:, :2]-1e-6
    local = abs(delta[:, :, :2] @ dirs) < a[:, None, :2]+(b[:, :2] @ reach)-1e-6
    return np.any(z & world.all(2) & local.all(2))


def lever_sweep(m, hardware):
    arm = m.shapes['lever']
    for d in m.inputs:
        key = f'L{d}'
        pivot = m.origins[key]
        turn = 90*(d % 2)
        limit = m.angles[key][1]-turn
        assert 9 < limit < 10
        region = np.array([[-64, -64, 0], [64, 64, 5]]) + pivot
        near = []
        for k, shape in m.fixed.items():
            if not overlaps(region[None], envelope(bounds(shape), 0, m.axis(k))[None]):
                continue
            if m.slides.get(k) == d:
                continue
            near.append(envelope(shape, 0, m.axis(k)))
        near.extend(b for b in hardware.values() if overlaps(region[None], b))
        near.append(envelope(m.pins[d], 0, m.axis(f'G{d}') + [0, 0, 10]))
        other = np.concatenate(near)-pivot
        fork = m.fixed[f'G{d}']-pivot
        for direction in (1, -1):
            dx = 0 if direction == 1 else 10
            for theta in direction*np.linspace(limit, -limit, 51):
                angle = radians(theta)
                edges = [5-y*sin(angle)/cos(angle) for y in (31.5, 35.5)]
                gap = 4.8-4/cos(angle)
                # Take up backlash against whichever fork corner leads.
                dx = min(max(dx, max(edges)-gap), min(edges)+gap)
                assert -.0001 <= dx <= 10.0001
                slide = fork + m.axis(f'G{d}')*(dx/10)
                assert not lever_overlap(arm, turn+theta, slide), (key, theta, dx)
                assert not lever_overlap(arm, turn+theta, other), (key, theta)
            assert np.isclose(dx, 10 if direction == 1 else 0)


def pin_sweep(m, hardware):
    """Lift 5 mm to change a bit, or 10 mm to remove a pin from the side."""
    assert m.pins.keys() == m.inputs.keys()
    metal = np.concatenate(list(hardware.values()))
    for d, pin in m.pins.items():
        guide, deck = f'G{d}', f'D{d}'
        axis = m.axis(guide)
        lift = np.array([0, 0, 10])
        assert np.allclose(pin[:, 1]-pin[:, 0], [[10, 10, 8], [5, 5, 8]])
        assert pin[:, 0, 2].min() == 40*d-8
        # Check the go and no-go limits of each socket on both axes.
        for k, shift in [(guide, 0), (deck, 0), (deck, axis)]:
            p = pin + shift
            gap = np.array([.3, .3, 0]) if k == guide else np.where(axis, .4, [.7, .7, 0])
            assert not overlaps(envelope(p, -gap, gap+lift), m.fixed[k])
            for u in np.eye(3)[:2]:
                for sign in (-1, 1):
                    assert overlaps(p + sign*(gap+.01)*u, m.fixed[k]), ('missing wall', k, shift, u)
        assert not overlaps(envelope(pin+lift/2, 0, axis), m.fixed[deck])
        entry = envelope(pin+lift, -4*axis, axis)
        path = envelope(pin, 0, axis+lift)
        assert not overlaps(path, metal) and not overlaps(entry, metal)
        for k, shape in m.fixed.items():
            travel = [0, 0, 23 if k.startswith('R') else 0]
            obstacle = envelope(shape, 0, m.axis(k)+travel)
            assert not overlaps(entry, obstacle), ('pin entry', d, k)
            if k not in (guide, deck):
                assert not overlaps(path, obstacle), ('pin travel', d, k)


def repeat(m, contacts, switches, travel, rng):
    """20 quasi-static cycles. Include both adverse tolerance corners."""
    minima = []
    for trial in range(20):
        if trial < 2:
            offset = .2 if trial == 0 else -.2
            errors = np.full(len(m.inputs), -offset)
        else:
            offset = rng.uniform(-.2, .2)
            errors = rng.uniform(-.2, .2, len(m.inputs))
        lift = {'R0.0': np.maximum(0, travel+offset)}
        for d in m.inputs:
            for low in m.rails[d]:
                if low not in lift:
                    continue
                for high, gap in contacts.get((low, switches[d]), []):
                    lift[high] = np.maximum(0, lift[low]-gap-errors[d])
        for k, motion in lift.items():
            assert motion[0] == motion[-1] == 0 and motion.max() <= 23
            if k in m.markers:
                assert motion[180] >= 10
                minima.append(motion[180])
    return round(min(minima), 2) if minima else 0


def check(path, reports):
    m = Machine(path)
    hardware = fixtures(m, path)
    stacking(m, hardware)
    sightlines(m)
    lifts = drive(m, hardware)
    contacts, clearance = mesh_links(m)
    pairs = swept_pairs(m)
    pin_sweep(m, hardware)
    lever_sweep(m, hardware)
    states, readings = [], []
    flags = sorted(m.markers, key=m.markers.get)
    rng = np.random.default_rng(42)
    has_z = 'z' in m.cases[0]
    controls = set()
    for case in m.cases:
        a, b = int(case['a']), int(case['b'])
        switches = {d: int(case[name[0].lower()]) >> int(name[1:]) & 1
                    for d, name in m.inputs.items()}
        controls.add(tuple(switches[d] for d in sorted(switches)))
        peak = propagate(m, contacts, switches, 23)
        read = propagate(m, contacts, switches, float(lifts[180]))
        assert not any(propagate(m, contacts, switches, 0).values())
        result = sum(1 << bit for k, bit in m.markers.items() if read.get(k, 0) >= 10)
        assert result == int(case['network']) == int(case['reference']), (case, result)
        states.append((switches, peak))
        inputs = [a, b, int(case['z'])] if has_z else [a, b]
        minimum = repeat(m, contacts, switches, lifts, rng)
        readings.append([*inputs, result, *[read.get(k, 0) for k in flags], 20, minimum])
    assert len(controls) == len(m.cases) == 2**len(m.inputs)
    checks = sweep(m, pairs, states)
    reports.mkdir(parents=True, exist_ok=True)
    with (reports/f'{path.name}.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        args = ['a', 'b', 'z'] if has_z else ['a', 'b']
        writer.writerow([*args, 'mechanical', *[f'S{m.markers[k]}_mm' for k in flags],
                         'mock_cycles', 'min_high_mm'])
        writer.writerows(readings)
    print(f'{path}: {len(m.meshes)} solids, {len(m.parts)} parts, {len(m.links)} links, '
          f'{len(states)} states, {checks} relative sweeps, {clearance:g} mm off-tooth gap')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('machines', type=Path, nargs='+')
    parser.add_argument('--reports', type=Path, default=Path('build/motion'))
    args = parser.parse_args()
    for machine in args.machines:
        check(machine, args.reports)
