"""Run inside Blender Python: verify grounding of all structural groups, zero freestanding clock columns,
integrated facade clock, mascot diamond Fu plaque, and anti-clipping canyon alignment."""
import sys, numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'SourceModel'))
import station as S
M=S.build(0)

# 1. Grounded podium & structural support check: all main structural groups must reach ground Z <= 0.25m
must_ground=[
 '19 • Grounded palace podiums and cloud-ear colonnade',
 '17 • Jade vault ribs',
 '18 • Rail canopy ribs',
 '25 • Crystal bridge frames',
 '27 • L1 bus transitway and L2 elevated highway',
 '28 • Symmetric wing cloisters and pavilions',
 '29 • Gallery transfer towers',
 '30 • Palace garden staircase',
 'L2 • Structure',
 'L3 • Structure',
]
for k in must_ground:
 assert k in M,('missing group',k)
 v=np.asarray(M[k].v,dtype=np.float64)
 assert v[:,2].min()<=0.25,(k,'floats above ground',v[:,2].min())

# 2. Clock portal must be integrated on the main hall facade (Y in [-126, -104]), NOT freestanding at Y=-159!
vc=np.asarray(M['20 • Clock portal'].v,dtype=np.float64)
assert vc[:,1].min()>-126.0 and vc[:,1].max()<-104.0,('clock portal not mounted on main hall facade',vc[:,1].min(),vc[:,1].max())
assert vc[:,2].min()>68.0,('clock portal must not have standalone ground columns',vc[:,2].min())

# 3. Gallery transfer towers must sit cleanly inside the open |X| in [50..72] canyon (no wall clipping with 14 or 15/16)
vt=np.asarray(M['29 • Gallery transfer towers'].v,dtype=np.float64)
# Lower shaft (Z < 60) must stay strictly inside |X| in [52, 70]
low=vt[vt[:,2]<60.0]
assert (np.abs(low[:,0])>=51.5).all() and (np.abs(low[:,0])<=70.5).all(),('transfer tower shaft outside open canyon',np.abs(low[:,0]).min(),np.abs(low[:,0]).max())

# Test the actual source triangles at every LOD, including the coarse mittens.
sys.path.insert(0,str(root/'Tests'))
from landmarks import check_grips, check_clock, check_tower
for level in range(3):
 parts=M if level==0 else S.build(level)
 check_grips(parts, level)
 check_clock(parts, level)
 check_tower(parts, level)
print('PASS: structural grounding, facade clock, canyon, mascot palm contacts and three-tier metro tower')
