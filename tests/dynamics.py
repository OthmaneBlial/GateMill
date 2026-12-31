"""Headless contact simulation. Only the cam is driven. All bars are free bodies."""

import argparse
import csv
from itertools import product
from math import cos, pi
from pathlib import Path

import mujoco as mj
import numpy as np

from geometry import Machine, bounds, rotation


def metres(xyz):
    return ' '.join(f'{v*.001:.9g}' for v in xyz)


def box(b, hulls=None):
    pos = metres(b.mean(0))
    if hulls is not None:
        # Keep the same solid but use convex collision detection for near-parallel faces.
        name = f'block{len(hulls)}'
        corners = np.array(list(product(*(b - b.mean(0)).T)))
        hulls.append(f'<mesh name="{name}" vertex="{metres(corners.ravel())}"/>')
        return f'<geom type="mesh" mesh="{name}" pos="{pos}"/>'
    size = metres((b[1]-b[0])/2)
    return f'<geom type="box" pos="{pos}" size="{size}"/>'


def slider(xml, name, axis, shape):
    # Leave Z free. Constraining it at the floor can generate artificial friction.
    center = bounds(shape).mean(0)
    xml.append(f'<body pos="{metres(center)}"><joint name="{name}" type="slide" axis="{axis}"/>'
               f'<joint name="{name}z" type="slide" axis="0 0 1"/>')
    xml.extend(box(r-center) for r in shape)
    xml.append('</body>')


def selector(xml, m, d, state, guide, drag):
    """Only contact couples the pin, carriage, fork and pivoting lever."""
    axis = '0 1 0' if d % 2 else '1 0 0'
    slider(xml, f'G{d}', axis, guide)
    if d in m.pins:
        slider(xml, f'P{d}', axis, m.pins[d] + state*m.axis(f'G{d}'))
    pivot = f'L{d}'
    yaw = m.angles[pivot][1]
    if state:
        yaw = 180*(d % 2)-yaw
    xml.append(f'<body pos="{metres(m.origins[pivot])}" euler="0 0 {yaw*pi/180}">')
    xml.append(f'<joint name="{pivot}" type="hinge" axis="0 0 1" frictionloss="{drag}" '
               'solreffriction=".0015 1" solimpfriction=".99 .999 .0001"/>')
    xml.extend(box(r) for r in m.shapes['lever'])
    xml.append('</body>')


def model_for(m, case, friction, drag, convex_bars=False):
    state = {d: int(case[name[0].lower()]) >> int(name[1:]) & 1 for d, name in m.inputs.items()}
    cam = m.meshes['cam'].vertices @ rotation(90, 0).T
    # The follower sees only the outer convex surface, never the shaft bore.
    rim = cam[np.linalg.norm(cam[:, [0, 2]], axis=1) > 5]
    hulls = [] if convex_bars else None
    xml = [f'''<mujoco>
    <compiler angle="radian"/>
    <option timestep=".0005" cone="elliptic" impratio="5" solver="Newton"
            iterations="40" tolerance="1e-8" integrator="implicitfast"/>
    <default><geom density="1250" friction="{friction} .001 .0001"
                   solref=".0012 1" solimp=".97 .99 .0001"/></default>
    <asset><mesh name="cam" vertex="{metres(rim.flatten())}"/>''',
           f'''</asset>
    <worldbody><body name="rotor" pos="{metres(m.origins['E'])}">
    <joint type="hinge" axis="0 1 0" name="crank" armature=".00015" damping=".002"/>
    <geom type="mesh" mesh="cam"/></body>''']
    for k, shape in m.fixed.items():
        if k[0] not in 'GRD' and (k[0] != 'K' or drag is None):
            continue
        d = int(k[1:].split('.')[0])
        b = shape + state.get(d, 0)*m.axis(k)
        if drag is not None and k[0] == 'G' and d in state:
            selector(xml, m, d, state[d], b, drag)
            continue
        if k[0] in 'GDK':
            xml.extend(box(r) for r in b)
            continue
        center = bounds(b).mean(0)
        xml.append(f'<body name="{k}" pos="{metres(center)}"><freejoint/>')
        xml.extend(box(r-center, hulls) for r in b)
        if k in m.markers:
            stripe = np.zeros(3)
            stripe[2] = b[:, 0, 2].min()+4-center[2]
            stripe[d % 2] = 59
            xml.append(f'<site name="{k}" size=".0001" pos="{metres(stripe)}"/>')
        xml.append('</body>')
    xml.append('''</worldbody><actuator>
    <position name="hand" joint="crank" kp="6" kv=".06" forcerange="-.45 .45"/>
    </actuator></mujoco>''')
    if hulls:
        xml.insert(1, ''.join(hulls))
    return mj.MjModel.from_xml_string(''.join(xml))


def run(m, case, friction, reps, drag):
    return turns(m, [case]*reps, friction, drag)


def turns(m, cases, friction, drag, select=None, *, convex_bars=False, timestep=None):
    """Run on a single model, retaining all positions between revolutions."""
    model = model_for(m, cases[0], friction, drag, convex_bars)
    if timestep is not None:
        model.opt.timestep = timestep
    data = mj.MjData(model)
    mj.mj_forward(model, data)
    ids = [model.site(k).id for k in sorted(m.markers, key=m.markers.get)]
    origin = data.site_xpos[ids, 2].copy()
    # Probe both rails between the two gates independently of the final flag.
    taps = [model.body(f'R2.{i}').id for i in (0, 1)] if 'z' in cases[0] else []
    start = data.xpos[taps, 2].copy()
    vertical = model.jnt_qposadr[model.jnt_type == mj.mjtJoint.mjJNT_FREE]+2
    slides = [model.joint(f'G{d}').qposadr[0] for d in m.inputs] if drag is not None else []
    pins = [model.joint(f'P{d}z').qposadr[0] for d in m.pins] if slides else []
    levels = data.qpos[vertical].copy()
    assert len(levels) == sum(map(len, m.rails.values()))
    assert len(slides) == (0 if drag is None else len(m.inputs))
    steps = round(1.2/model.opt.timestep)
    dwell = round(.18/model.opt.timestep)
    profile = [.5-.5*cos(pi*min(i/steps, 1)) for i in range(steps+dwell)]
    for cycle, case in enumerate(cases):
        stop = select(m, model, data, case) if select else 0
        torque = error = depth = drift = withdrawal = 0
        for half in range(2):
            for f in profile:
                data.ctrl[0] = (2*cycle+half+f)*pi
                mj.mj_step(model, data)
                if slides:
                    drift = max(drift, abs(data.qpos[slides]*1000-stop).max())
                if pins:
                    withdrawal = max(withdrawal, data.qpos[pins].max()*1000)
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
        assert withdrawal < 1, (case, 'pin lift in mm', withdrawal)
        sample = [cycle+1, result, *np.round(flags, 3), round(reset, 4), round(torque, 4),
                  round(np.degrees(error), 3), round(-1000*depth, 4), *np.round(transfer, 3)]
        if drag is not None:
            sample.extend([drag, round(drift, 4), round(withdrawal, 4)])
        yield sample


def simulate(path, reports, friction, focused, drag, cycles):
    m = Machine(path)
    keys = [k for k in ('a', 'b', 'z') if k in m.cases[0]]
    targets = {(0, 0), (7, 5), (15, 1), (15, 15), (14, 15)}
    total = 0
    with (reports/f'{path.name}.csv').open('w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        extra = ['R2.0_mm', 'R2.1_mm'] if 'z' in keys else []
        if drag is not None:
            extra.extend(['pivot_drag_Nm', 'max_drift_mm', 'pin_lift_mm'])
        writer.writerow([*keys, 'friction', 'cycle', 'model_output',
                         *[f'S{i}_mm' for i in range(len(m.markers))],
                         'reset_mm', 'peak_drive_Nm', 'max_lag_deg', 'max_penetration_mm', *extra])
        for case in m.cases:
            inputs = tuple(int(case[k]) for k in keys)
            selected = len(m.cases) <= 8 or inputs in targets
            if focused and not selected:
                continue
            repeats = cycles or (3 if selected else 1)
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
    parser.add_argument('--cycles', type=int, help='override the number of turns per selected setting')
    args = parser.parse_args()
    if args.cycles is not None and args.cycles < 1:
        parser.error('--cycles must be positive')
    args.reports.mkdir(parents=True, exist_ok=True)
    for machine in args.machines:
        simulate(machine, args.reports, args.friction, args.focused, args.pivot_drag, args.cycles)
