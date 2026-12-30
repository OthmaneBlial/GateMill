"""Change the inputs by lifting pins and turning levers while the crank is parked."""

import sys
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


def trial(path):
    m = Machine(path)
    assert path.name in ('add1', 'add4') and m.inputs.keys() == m.pins.keys()
    if path.name == 'add4':
        pairs = [(0, 0), (7, 5), (15, 1), (15, 15), (0, 0)]
    else:
        pairs = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
    source = {(int(r['a']), int(r['b'])): r for r in m.cases}
    cases = [source[key] for key in pairs]
    print(f'{path.name}   friction 0.35   pivot drag 0.12 N m   no reinitialisation')
    for (a, b), row in zip(pairs, turns(m, cases, .35, .12, select), strict=True):
        cycle, result = row[:2]
        assert result == a+b
        print(f'Turn {cycle}   {a} + {b} = {result}   flags {result:0{len(m.markers)}b}'
              f'   drift {row[-2]:.4f} mm   pin lift {row[-1]:.4f} mm')


if __name__ == '__main__':
    for folder in sys.argv[1:] or ['machines/add1', 'machines/add4']:
        trial(Path(folder))
