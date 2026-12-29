# Converts flat Blender corners to the native vertex layout of the included template.
import numpy as np,sys,re,struct
from pathlib import Path
root=Path(__file__).resolve().parents[1]
tmp=Path(sys.argv[1])
for lod in ('','_LOD1','_LOD2','GinkgoGold','YulanBloom','RedPlumBloom'):
 key='WhaleBayCity'+lod
 d=np.load(tmp/(key+'.npz'))
 p=d['pos']
 assert np.isfinite(p).all() and p.shape[0]%3==0
 v=p.reshape(-1,3,3);a,b,c=v.transpose(1,0,2)
 area=float(np.linalg.norm(np.cross(b-a,c-a),axis=1).sum()/2)
 mn=p.min(0);mx=p.max(0)
 # FBX importer inverts X. Reverse triangle winding to match the native asset.
 order=np.arange(len(p),dtype='<u4').reshape(-1,3)[:,[0,2,1]].ravel()
 for k in d.files:
  d[k][order].tofile(tmp/(key+'.'+k))
 header=bytearray(next((root/'Native').glob(key+'_[a-f0-9]*.Geometry')).read_bytes()[:138])
 assert struct.unpack_from('<HII',header)==(1,1,3)
 struct.pack_into('<7I6f',header,86,len(p),len(p),1,0,len(p),0,len(p),*((mn+mx)/2),*((mx-mn)/2))
 (tmp/(key+'.header')).write_bytes(header)
 f=next((root/'Native/WhaleBayCity').glob(key+' Mesh_*.Prefab'))
 s=f.read_text()
 for prop,num in [('m_SurfaceArea',area),('m_VertexCount',len(p)),('m_IndexCount',len(p))]:
  s=re.sub('"'+prop+'": [0-9.eE+-]+','"'+prop+'": '+str(num),s)
 for point,val in [('min',mn),('max',mx)]:
  for axis,coord in zip('xyz',val):
   s=re.sub('("'+point+'": \\{[^}]*?"'+axis+'": )[-0-9.eE+]+',lambda m:m[1]+str(float(coord)),s)
 f.write_text(s,newline='\n')
 print(key,len(p)//3,area,mn,mx)
