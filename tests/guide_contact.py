"""Compare nearly parallel contacts with geometric bounds at two recorded poses."""

from itertools import product
from pathlib import Path

import mujoco as mj
import numpy as np

from dynamics import box, metres, model_for
from geometry import Machine

# Inactive R4.0 at 9.989 s during a 14 + 15 run with moving selectors.
m = Machine(Path('machines/add4'))
point = [50, 0, 158]
seat = next(b for b in m.fixed['G4'] if np.all(b[0] < point) and np.all(b[1] > point))
seat = seat + [9.7732126226315, 0, 0]
beam = max(m.fixed['R4.0'], key=lambda b: b[1, 0]-b[0, 0])
half = (beam[1]-beam[0])/2
model = mj.MjModel.from_xml_string(f'''<mujoco><worldbody>
  <body><joint type="slide" axis="1 0 0"/>{box(seat)}</body>
  <body><freejoint/><geom type="box" size="{metres(half)}"/></body>
</worldbody></mujoco>''')
data = mj.MjData(model)
data.qpos[1:4] = np.array([5.0729483772762505, 2.3305399815475176e-7, 164.00000207166974])*.001
data.qpos[4:] = [0.9999999999999999, 6.475561068436164e-20, 1.8794839007150783e-8, 1.4085057028058482e-18]
mj.mj_forward(model, data)

# Regardless of tilt the beam cannot extend below its lowest corner.
bottom = data.geom_xpos[1, 2]*1000 - abs(data.geom_xmat[1, 6:]) @ half
gap = bottom-seat[1, 2]
assert abs(gap) < 1e-6 and data.ncon > 0
depths = data.contact.dist*1000
assert np.all(depths >= gap-1e-6), (gap, depths)
print(f'G4 / R4.0 signed distance: bound {gap:.4g} mm, contact {min(depths):.4g} mm')

# The 69th turn of the switching sweep put R3.1 against the end wall of G3.
wall = next(b for b in m.fixed['G3'] if np.all(b[0] < [22, -67, 152]) and np.all(b[1] > [22, -67, 152]))
beam = max(m.fixed['R3.1'], key=lambda b: b[1, 1]-b[0, 1])
hulls = []
bar = box(beam-beam.mean(0), hulls)
model = mj.MjModel.from_xml_string(f'''<mujoco><asset>{''.join(hulls)}</asset><worldbody>
  <body><joint type="slide" axis="0 1 0"/>{box(wall-wall.mean(0))}</body>
  <body><freejoint/>{bar}</body>
</worldbody></mujoco>''')
data = mj.MjData(model)
data.qpos[1:4] = [0.00029314813624617745, 0.06149998156476552, -0.028002865606667343]
data.qpos[4:] = [0.9999999996826608, 2.519282711091821e-5, -6.534808041243944e-16, 1.7816181165316815e-14]
mj.mj_forward(model, data)
half = (beam[1]-beam[0])/2
gap = data.xpos[2, 1]*1000 - abs(data.xmat[2, 3:6]) @ half - (wall[1, 1]-wall[0, 1])/2
depths = data.contact.dist*1000
assert np.isclose(gap, -.0002199, atol=1e-7) and data.ncon > 0
assert abs(min(depths)-gap) < 1e-5, (gap, depths)
print(f'G3 / R3.1 signed distance: bound {gap:.4g} mm, contact {min(depths):.4g} mm')

# Every convex block must have the same corners as the original bar solid.
convex = model_for(m, m.cases[0], .35, .12, convex_bars=True)
pose = mj.MjData(convex)
mj.mj_forward(convex, pose)
count = 0
for keys in m.rails.values():
    for key in keys:
        body = convex.body(key)
        assert body.geomnum[0] == len(m.fixed[key])
        for i, block in enumerate(m.fixed[key], int(body.geomadr[0])):
            assert convex.geom_type[i] == mj.mjtGeom.mjGEOM_MESH
            mesh = convex.mesh(convex.geom_dataid[i])
            start = mesh.vertadr[0]
            assert mesh.vertnum[0] == 8
            corners = convex.mesh_vert[start:start+8] @ pose.geom_xmat[i].reshape(3, 3).T
            corners = (corners+pose.geom_xpos[i])*1000
            expected = np.array(list(product(*block.T)))
            distance = np.linalg.norm(corners[:, None]-expected, axis=2)
            assert np.all(distance.min(axis=0) < 1e-5), (key, i)
            count += 1
print(f'Checked all eight corners on {count} convex bar blocks.')
