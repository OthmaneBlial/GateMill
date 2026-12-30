"""Headless contact simulation. Only the cam is driven. All bars are free bodies."""

import argparse
import csv
from math import cos, pi
from pathlib import Path

import mujoco as mj
import numpy as np

from geometry import Machine, bounds, rotation


def metres(xyz):
    return ' '.join(f'{v*.001:.9g}' for v in xyz)


def box(b):
    pos = metres(b.mean(0))
    size = metres((b[1]-b[0])/2)
    return f'<geom type="box" pos="{pos}" size="{size}"/>'


def selector(xml, m, d, state, guide, drag):
    """Constrain the carriage to its track. Only fork contact couples it to the lever."""
    center = bounds(guide).mean(0)
    axis = '0 1 0' if d % 2 else '1 0 0'
    xml.append(f'<body pos="{metres(center)}"><joint type="slide" axis="{axis}"/>')
    xml.extend(box(r-center) for r in guide)
    xml.append('</body>')
    pivot = f'L{d}'
    yaw = m.angles[pivot][1]
    if state:
        yaw = 180*(d % 2)-yaw
    xml.append(f'<body pos="{metres(m.origins[pivot])}" euler="0 0 {yaw*pi/180}">')
    xml.append(f'<joint type="hinge" axis="0 0 1" frictionloss="{drag}" '
               'solreffriction=".0015 1" solimpfriction=".99 .999 .0001"/>')
    xml.extend(box(r) for r in m.shapes['lever'])
    xml.append('</body>')


def model_for(m, case, friction, drag):
    state = {d: int(case[name[0].lower()]) >> int(name[1:]) & 1 for d, name in m.inputs.items()}
    cam = m.meshes['cam'].vertices @ rotation(90, 0).T
    # The follower sees only the outer convex surface, never the shaft bore.
    rim = cam[np.linalg.norm(cam[:, [0, 2]], axis=1) > 5]
    xml = [f'''<mujoco>
    <compiler angle="radian"/>
    <option timestep=".0005" cone="elliptic" impratio="5" solver="Newton"
            iterations="40" tolerance="1e-8" integrator="implicitfast"/>
    <default><geom density="1250" friction="{friction} .001 .0001"
                   solref=".0012 1" solimp=".97 .99 .0001"/></default>
    <asset><mesh name="cam" vertex="{metres(rim.flatten())}"/></asset>
    <worldbody><body name="rotor" pos="{metres(m.origins['E'])}">
    <joint type="hinge" axis="0 1 0" name="crank" armature=".00015" damping=".002"/>
    <geom type="mesh" mesh="cam"/></body>''']
    for k, shape in m.fixed.items():
        if k[0] not in 'GRD':
            continue
        d = int(k[1:].split('.')[0])
        b = shape + state.get(d, 0)*m.axis(k)
        if drag is not None and k[0] == 'G' and d in state:
            selector(xml, m, d, state[d], b, drag)
            continue
        if k[0] in 'GD':
            xml.extend(box(r) for r in b)
            continue
        center = bounds(b).mean(0)
        xml.append(f'<body name="{k}" pos="{metres(center)}"><freejoint/>')
        xml.extend(box(r-center) for r in b)
        if k in m.markers:
            stripe = np.zeros(3)
            stripe[2] = b[:, 0, 2].min()+4-center[2]
            stripe[d % 2] = 59
            xml.append(f'<site name="{k}" size=".0001" pos="{metres(stripe)}"/>')
        xml.append('</body>')
    xml.append('''</worldbody><actuator>
    <position name="hand" joint="crank" kp="6" kv=".06" forcerange="-.45 .45"/>
    </actuator></mujoco>''')
    return mj.MjModel.from_xml_string(''.join(xml))


def run(m, case, friction, reps, drag):
    model = model_for(m, case, friction, drag)
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    ids = [model.site(k).id for k in sorted(m.markers, key=m.markers.get)]
    origin = data.site_xpos[ids, 2].copy()
    # Probe both rails between the two gates independently of the final flag.
    taps = [model.body(f'R2.{i}').id for i in (0, 1)] if 'z' in case else []
    start = data.xpos[taps, 2].copy()
    vertical = model.jnt_qposadr[model.jnt_type == mj.mjtJoint.mjJNT_FREE]+2
    slides = model.jnt_qposadr[model.jnt_type == mj.mjtJoint.mjJNT_SLIDE]
    levels = data.qpos[vertical].copy()
    assert len(levels) == sum(map(len, m.rails.values()))
    assert len(slides) == (0 if drag is None else len(m.inputs))
    steps = round(1.2/model.opt.timestep)
    dwell = round(.18/model.opt.timestep)
    profile = [.5-.5*cos(pi*min(i/steps, 1)) for i in range(steps+dwell)]
    for cycle in range(reps):
        torque = error = depth = drift = 0
        for half in range(2):
            for f in profile:
                data.ctrl[0] = (2*cycle+half+f)*pi
                mj.mj_step(model, data)
                if len(slides):
                    drift = max(drift, abs(data.qpos[slides]).max()*1000)
                torque = max(torque, abs(data.actuator_force[0]))
                error = max(error, abs(data.ctrl[0]-data.qpos[0]))
                if data.ncon:
                    depth = min(depth, data.contact.dist.min())
            if half == 0:
                flags = (data.site_xpos[ids, 2]-origin)*1000
                transfer = (data.xpos[taps, 2]-start)*1000
                result = sum(1 << i for i, z in enumerate(flags) if z >= 10)
        reset = max(abs(data.qpos[vertical]-levels))*1000
        assert not data.warning.number.any(), data.warning.number
        assert result == int(case['reference']), (case, result, flags)
        assert not taps or sum(transfer >= 10) == 1, (case, transfer)
        assert reset < .25 and error < .15 and depth > -.00025, (case, reset, error, depth)
        assert drift < 1, (case, 'selector drift in mm', drift)
        sample = [cycle+1, result, *np.round(flags, 3), round(reset, 4), round(torque, 4),
                  round(np.degrees(error), 3), round(-1000*depth, 4), *np.round(transfer, 3)]
        if drag is not None:
            sample.extend([drag, round(drift, 4)])
        yield sample


def simulate(path, reports, friction, focused, drag):
    m = Machine(path)
    keys = [k for k in ('a', 'b', 'z') if k in m.cases[0]]
    targets = {(0, 0), (7, 5), (15, 1), (15, 15), (14, 15)}
    total = 0
    with (reports/f'{path.name}.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        extra = ['R2.0_mm', 'R2.1_mm'] if 'z' in keys else []
        if drag is not None:
            extra.extend(['pivot_drag_Nm', 'max_drift_mm'])
        writer.writerow([*keys, 'friction', 'cycle', 'model_output',
                         *[f'S{i}_mm' for i in range(len(m.markers))],
                         'reset_mm', 'peak_drive_Nm', 'max_lag_deg', 'max_penetration_mm', *extra])
        for case in m.cases:
            inputs = tuple(int(case[k]) for k in keys)
            repeats = 3 if len(m.cases) <= 8 or inputs in targets else 1
            if focused and repeats == 1:
                continue
            for sample in run(m, case, friction, repeats, drag):
                writer.writerow([*inputs, friction, *sample])
                total += 1
                f.flush()
            print(f'{path.name} {inputs}: {repeats} cycle(s) passed, {total} total', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('machines', type=Path, nargs='+')
    parser.add_argument('--reports', type=Path, default=Path('build/dynamics'))
    parser.add_argument('--friction', type=float, default=.2)
    parser.add_argument('--pivot-drag', type=float, help='allow selectors to move with this lever friction in N m')
    parser.add_argument('--focused', action='store_true', help='run only the repeated settings')
    args = parser.parse_args()
    args.reports.mkdir(parents=True, exist_ok=True)
    for machine in args.machines:
        simulate(machine, args.reports, args.friction, args.focused, args.pivot_drag)
