"""Read back exported FBX faces. Ignore recessed ground paint under the running rails."""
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
 for center in (62,-202,-228,-254,-280):
  level=0 if center==62 else 12
  for z in (center-6,center+6):
   mask=(lo[:,1]<level+5)&(hi[:,1]>level+.01)&(lo[:,2]<z+1.7)&(hi[:,2]>z-1.7)
   assert not mask.any(),(lod,z,mask.sum(),lo[mask][:2])
 print('Track envelopes clear',name+lod)
