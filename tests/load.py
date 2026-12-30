"""Static sensitivity at the centre of the cam flat. No measured friction data."""

import argparse
from pathlib import Path
from statistics import median

from geometry import Machine


def thrust(load, moment, offset, friction, engagement):
    # Two equal guide reactions form a couple. Solve both signs of the torque.
    k = 2*friction/engagement
    assert abs(k*offset) < 1, 'self-locking cannot be excluded'
    return max((load-sign*k*moment)/(1-sign*k*offset) for sign in (-1, 1))


def cases(m, friction):
    weights = {}
    for key in m.parts:
        if key.startswith('R'):
            mesh = m.meshes[m.parts[key]['part']]
            weights[key] = (float(mesh.volume)*1.25e-6*9.81, float(mesh.center_mass[0]))
    for row in m.cases:
        states = {d: int(row[name[0].lower()]) >> int(name[1:]) & 1
                  for d, name in m.inputs.items()}
        active = {'R0.0': 0.0}
        children = {}
        for edge in m.links:
            low, high = edge['from'], edge['to']
            d = int(low[1:].split('.')[0])
            if low not in active or states[d] != int(edge['state']):
                continue
            xy = [float(edge['x_mm']), float(edge['y_mm'])]
            children.setdefault(low, []).append((high, xy[d % 2]))
            active[high] = xy[1-d % 2]
        forces = {}
        for key in reversed(active):
            d = int(key[1:].split('.')[0])
            shift = 10*states[d]-5 if d in states else 0
            load, cog = weights[key]
            moment = load*cog
            for other, contact in children.get(key, []):
                load += forces[other]
                moment += forces[other]*(contact-shift)
            forces[key] = thrust(load, moment, active[key]-shift, friction, 41)
        yield forces['R0.0'], int(row['a']), int(row['b'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('machine', type=Path)
    machine = Machine(parser.parse_args().machine)
    assert thrust(1, 0, 0, .3, 41) == 1
    assert thrust(2, 0, 10, .25, 10) == 4
    for mu in (0, .1, .2, .3, .4):
        values = list(cases(machine, mu))
        worst, a, b = max(values)
        print(f'mu={mu:.1f} median={median(v[0] for v in values):.2f} N '
              f'max={worst:.2f} N at {a}+{b}')
