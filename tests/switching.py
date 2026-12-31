"""Change the inputs by lifting pins and turning levers while the crank is parked."""

import argparse
from pathlib import Path

import mujoco as mj
import numpy as np

from dynamics import Machine, turns


def change(model, data, d, state):
    lever = model.joint(f'L{d}').dofadr[0]
    pin = model.joint(f'P{d}z')
    lift = pin.dofadr[0]
    z = pin.qposadr[0]
    weight = 9.81*model.body_mass[pin.bodyid[0]]
    dt = model.opt.timestep
    depth = 0
    for i in range(round(.7/dt)):
        t = i*dt
        # The hand supports the pin vertically. Only the lever pushes sideways.
        goal = .005*max(0, min(t/.08, 1, (.60-t)/.08))
        model.dof_damping[lift] = 1.8 if t < .6 else 0
        force = weight+640*(goal-data.qpos[z])
        data.qfrc_applied[lift] = np.clip(force, 0, 2) if t < .6 else 0
        grip = max(0, min((t-.1)/.05, 1, (.5-t)/.05))
        model.dof_damping[lever] = .055 if grip else 0
        data.qfrc_applied[lever] = (.20 if not state else -.20)*grip
        mj.mj_step(model, data)
        if data.ncon:
            depth = max(depth, -data.contact.dist.min()*1000)
        if .1 < t < .5:
            assert .0045 < data.qpos[z] < .0055, (d, t, data.qpos[z])
    pos = data.joint(f'G{d}').qpos[0]*1000
    assert depth < .25 and abs(pos-10*state) < .25 and abs(data.qpos[z]) < .00025
    assert not data.warning.number.any() and not data.qfrc_applied.any()
    print(f'  L{d} to {state}   carriage {pos:.4f} mm   pin Z {data.qpos[z]*1000:.4f} mm'
          f'   peak penetration {depth:.4f} mm')


def select(m, model, data, case):
    stops = []
    for d, name in m.inputs.items():
        state = int(case[name[0].lower()]) >> int(name[1:]) & 1
        if abs(data.joint(f'G{d}').qpos[0]*1000-10*state) > 5:
            change(model, data, d, state)
        stops.append(10*state)
    return np.array(stops)


def trial(path, sweep=False):
    m = Machine(path)
    assert path.name in ('add1', 'add4') and m.inputs.keys() == m.pins.keys()
    if path.name == 'add4':
        pairs = [(0, 0), (7, 5), (15, 1), (15, 15), (0, 0)]
    else:
        pairs = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
    source = {(int(r['a']), int(r['b'])): r for r in m.cases}
    if sweep:
        # Alternate all levers ten times, then visit the four-bit settings in Gray order.
        pairs += [max(source), (0, 0)] * 10
        if path.name == 'add4':
            for n in range(1, 257):
                k = n % 256
                pairs.append(divmod(k ^ (k >> 1), 16))
        assert set(pairs) == source.keys() and pairs[-1] == (0, 0)
    cases = [source[key] for key in pairs]
    print(f'{path.name}   friction 0.35   pivot drag 0.12 N m   no reinitialisation')
    if sweep:
        print('Convex bars    S0 first    all distances in mm')
    for (a, b), row in zip(pairs, turns(m, cases, .35, .12, select, convex_bars=sweep), strict=True):
        cycle, result = row[:2]
        assert result == a+b
        print(f'Turn {cycle}   {a} + {b} = {result}   flags {result:0{len(m.markers)}b}'
              f'   drift {row[-2]:.4f} mm   pin lift {row[-1]:.4f} mm')
        if sweep:
            heights = ' '.join(f'{v:.3f}' for v in row[2:2+len(m.markers)])
            print(f'  travel {heights}   reset {row[-7]:.4f}   peak penetration {row[-4]:.4f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sweep', action='store_true', help='alternate extremes and visit all four-bit settings')
    parser.add_argument('machines', type=Path, nargs='*', default=[Path('machines/add1'), Path('machines/add4')])
    args = parser.parse_args()
    for folder in args.machines:
        trial(folder, args.sweep)
