"""Check direct Unity prefab requirements against a local CS2 1.7.0f1 resources.assets."""
from pathlib import Path
from struct import unpack_from
import sys,re
import UnityPy
root=Path(__file__).resolve().parents[1]
native=Path(sys.argv[2]) if len(sys.argv)>2 else root/'Native'
assets=UnityPy.load(sys.argv[1])
objects={o.path_id:o for o in assets.objects}
def data(i):return objects[i].get_raw_data()
def title(b):
 n=unpack_from('<I',b,28)[0]
 return b[32:32+n].decode()
def pointer(b,at):
 file,i=unpack_from('<iq',b,at)
 assert file==0 and i in objects,(file,i)
 return i
db=data(128853)
assert title(db)=='PrefabsMap','Different CS2 asset database version'
n=unpack_from('<I',db,44)[0]
pos=48+n*36
assert unpack_from('<I',db,pos)[0]==n and pos+4+12*n==len(db)
guids={db[52+36*i:84+36*i].decode():pos+4+12*i for i in range(n)}
used=set()
for folder in ('WhaleBayCity','BlueWhalePavilionPark','DroolingDragonStatue'):
 for f in (native/folder).glob('*.Prefab'):
  used.update(re.findall('UnityGUID:([0-9a-f]{32})',f.read_text()))
assert used
blocked=[]
for guid in sorted(used):
 b=data(pointer(db,guids[guid]))
 offset=32+((len(title(b).encode())+3)//4)*4+12
 for k in range(unpack_from('<I',b,offset)[0]):
  part=data(pointer(b,offset+4+k*12))
  if title(part)=='ContentPrerequisite':blocked.append(title(b))
assert not blocked, 'Content-restricted dependencies: '+str(blocked)
print(f'PASS: no direct ContentPrerequisite on {len(used)} referenced built-in prefabs')
