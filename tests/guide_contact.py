"""Replay a nearly parallel shoe contact that gave a false 8.766 mm penetration."""

from pathlib import Path

import mujoco as mj
import numpy as np

from dynamics import box, metres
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
