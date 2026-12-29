"""Read back exported FBX faces. Verify 0 intrusion across Tram, staggered L2/L3 Rail, L1 Busway, and L2 Highway."""
from preflight import ROOT,one,parse_fbx
import numpy as np
for lod in ('','_LOD1','_LOD2'):
 name='WhaleBayCity'
 g=one(one(parse_fbx(ROOT/'Art'/name/(name+lod+'.fbx')),'Objects'),'Geometry')
 points=np.reshape(one(g,'Vertices')[1][0],(-1,3))/100
 index=np.reshape(one(g,'PolygonVertexIndex')[1][0],(-1,3))
 index[:,2]=~index[:,2]
 v=points[index]
 lo=v.min(1);hi=v.max(1)
 # Tram (L1 y=0, z=62) + staggered alternating rail: L2 (y=12, z=-208,-256) and L3 (y=24, z=-232,-280)
 checks=[(62,0),(-208,12),(-256,12),(-232,24),(-280,24)]
 for center,level in checks:
  for z in (center-6,center+6):
   mask=(lo[:,1]<level+5)&(hi[:,1]>level+.01)&(lo[:,2]<z+1.7)&(hi[:,2]>z-1.7)
   assert not mask.any(),(lod,'track',level,z,mask.sum(),lo[mask][:2])
 # L1 Bus Transitway (y=0, z=-188, width +-6.5m) & L2 Elevated Highway (y=12, z=-188, width +-7.2m)
 for level,hw in ((0,6.5),(12,7.2)):
  mask=(lo[:,1]<level+5)&(hi[:,1]>level+.01)&(lo[:,2]<-188+hw)&(hi[:,2]>-188-hw)
  assert not mask.any(),(lod,'road',level,mask.sum(),lo[mask][:2])
 # West L1 Bus Connector (FBX X=-184, width +-5.2m, clear of vault columns & walls outside tram underpass Z in [50,74])
 for zlo,zhi in ((-178,48),(76,160)):
  mask=(lo[:,1]<5.0)&(hi[:,1]>0.15)&(lo[:,0]<-184+5.2)&(hi[:,0]>-184-5.2)&(lo[:,2]<zhi)&(hi[:,2]>zlo)
  assert not mask.any(),(lod,'west_bus_connector',zlo,zhi,mask.sum(),lo[mask][:2])
 # West Bus Terminal lanes (FBX X in {-100,-88,-76,-64}, width +-2.6m, height < 3.8m, Z in [168,304]) — verify boundary wall does not block lanes!
 for bx in (-100,-88,-76,-64):
  mask=(lo[:,1]<3.8)&(hi[:,1]>0.22)&(lo[:,0]<bx+2.6)&(hi[:,0]>bx-2.6)&(lo[:,2]<304)&(hi[:,2]>168)
  assert not mask.any(),(lod,'west_bus_lane',bx,mask.sum(),lo[mask][:2])
 print('Track, L1 busway, West bus connector/lanes & L2 highway envelopes clear',name+lod)
