"""Package the existing FBX exports as shared native render meshes and BC7 materials."""
from pathlib import Path
import sys,json,re,struct,shutil
import ispc_texcomp as bc, texture2ddecoder as td
from PIL import Image
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'SourceModel'))
from garden_assets import species,asset_id
native=root/'Native'
def create(folder,name,suffix):
 file=folder/(name+'_'+asset_id('file/'+name+suffix)+suffix)
 cid=asset_id(name+suffix)
 Path(str(file)+'.cid').write_text(cid)
 return file,cid
def packed(cid):
 return bytes.fromhex(''.join(cid[i:i+2][::-1] for i in range(0,32,2)))
def texture(img,key):
 header=bytearray(next(native.glob('WhaleBayCity_'+key+'_*.Texture')).read_bytes()[:18])
 assert img.size==(1024,1024)
 struct.pack_into('<HH',header,2,1024,1024);header[8]=11
 settings=bc.BC7EncSettings.from_profile('alpha_fast')
 pixels=np.asarray(img.convert('RGBA'))[::-1].copy()
 if key=='Normal':
  pixels=pixels[:,:,[3,1,3,0]].copy()
  pixels[:,:,2]=128
  pixels[:,:,1]=255-pixels[:,:,1]
 data=bytearray(header)
 for n in (1024,512,256,128,64,32,16,8,4,2,1):
  if n<1024:
   pixels=((pixels[::2,::2].astype('uint16')+pixels[::2,1::2]+pixels[1::2,::2]+pixels[1::2,1::2]+2)//4).astype('uint8')
  block=np.tile(pixels,(4//n,4//n,1)) if n<4 else pixels
  buf=bc.compress_blocks_bc7(bc.RGBASurface(block.tobytes(),max(4,n),max(4,n)),settings)
  assert len(buf)==max(4,n)**2
  if n==1024:
   dec=np.frombuffer(td.decode_bc7(buf,n,n),dtype='u1').reshape(n,n,4)[:,:,[2,1,0,3]]
   assert np.mean(abs(dec.astype(float)-pixels))<5
   if key=='BaseColor':assert np.mean((dec[:,:,3]>=128)!=(pixels[:,:,3]>=128))<.01
  data.extend(buf)
 return data
for tag in species:
 name='WhaleBayCity'+tag
 template=next((native/'WhaleBayCity').glob('WhaleBayCity_LOD2 Mesh_*.Prefab'))
 mesh,mid=create(template.parent,name+' Mesh','.Prefab')
 geo,gid=create(native,name,'.Geometry')
 surf,sid=create(native,name,'.Surface')
 if not geo.exists():shutil.copyfile(next(native.glob('WhaleBayCity_LOD2_*.Geometry')),geo)
 s=template.read_text().replace('WhaleBayCity_LOD2',name)
 for ext,cid in [('Geometry',gid),('Surface',sid)]:
  s=s.replace(next(native.glob('WhaleBayCity_LOD2_*.'+ext+'.cid')).read_text().strip(),cid)
 mesh.write_text(s,newline='\n')
 data=next(native.glob('WhaleBayCity_f*.Surface')).read_bytes()
 for key in ('BaseColor','Normal','MaskMap','ControlMask','Emissive'):
  file,cid=create(native,name+'_'+key,'.Texture')
  old=packed(next(native.glob('WhaleBayCity_'+key+'_*.Texture.cid')).read_text().strip())
  assert data.count(old)==1
  data=data.replace(old,packed(cid))
  image=Image.open(root/'SourceModel'/'Trees'/tag/(tag+'_'+key+'.png')) if key!='Emissive' else Image.new('RGBA',(1024,1024))
  file.write_bytes(texture(image,key))
 surf.write_bytes(data)
 print(tag,mid,flush=True)
