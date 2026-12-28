"""Read shipped prefabs rather than relying on the layout generator."""
from pathlib import Path
from collections import Counter,defaultdict
import re,json,csv,math,hashlib,sys,struct
root=Path(__file__).resolve().parents[1]
native=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Native'
ids={v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
cids={f.read_text().strip():f for f in native.rglob('*.cid') if 'Whale' in f.name}
assert len(cids)==58
for cid,path in cids.items():assert path.with_suffix('').is_file()
for f in native.rglob('*Whale*.Prefab'):
 for ref in re.findall(r'(?:CID:|assetdb://global/)([a-f0-9]{32})',f.read_text()):
  assert ref in cids,(ref,f)
for f in native.glob('*Whale*.Surface'):
 data=f.read_bytes()
 for attr in ['BaseColor','ControlMask','Emissive','MaskMap','Normal']:
  stem=f.name.rsplit('_',1)[0]+'_'+attr+'_'
  cid=next(k for k,v in cids.items() if v.name.startswith(stem))
  assert bytes.fromhex(cid)[::-1] in data or bytes.fromhex(''.join(cid[i:i+2][::-1] for i in range(0,32,2))) in data,(attr,f)
for f in native.glob('*Whale*.Geometry'):
 b=f.read_bytes()
 assert struct.unpack_from('<HII',b)==(1,1,3)
 count,idx=struct.unpack_from('<2I',b,86)
 assert len(b)==138+sum(struct.unpack_from('<15I',b,22))
 mesh=next((native/f.name.split('_')[0]).glob(f.name.rsplit('_',1)[0]+' Mesh_*.Prefab'))
 for key,val in [('Index',idx),('Vertex',count)]:
  assert int(re.search('"m_'+key+'Count": (\\d+)',mesh.read_text())[1])==val
print('All 58 asset IDs and geometry/texture references checked')
def pos(p):return (p['x'],p['y'],p['z'])
def name(ref):return ids[ref.split(':')[1]]
def components(n,size):
 f=next(f for f in (native/n).glob(n+'_*.Prefab') if 'Mesh' not in f.name)
 j=json.loads(f.read_text().replace('$fstrref:',''))
 seq=[];types=[]
 def check(o):
  if isinstance(o,dict):
   if '$id' in o:seq.append(o['$id'])
   if '$type' in o:
    k=o['$type']
    if isinstance(k,str):
     assert int(k.split('|')[0])==len(types)
     types.append(k)
    else:assert 0<=k<len(types)
   if '$rlength' in o:assert o['$rlength']==len(o['$rcontent'])
   for v in o.values():check(v)
  if isinstance(o,list):
   for v in o:check(v)
 check(j)
 assert seq==list(range(len(seq)))
 assert (j['m_LotWidth'],j['m_LotDepth'],j['m_AccessType'])==(*size,0)
 return {c['name'][6:]:c['m_'+c['name'][6:]]['$rcontent'] for c in j['components']['$rcontent'] if c['name'].startswith('ObjectSub')}
s=components('WhaleBayCity',(50,76));p=components('BlueWhalePavilionPark',(8,8))
assert all(name(l['m_LanePrefab'])=='Invisible Pedestrian Lane 2' for l in p['SubLanes'])
for target in [s,p]:
 props=Counter(name(o['m_Object']) for o in target['SubObjects'])
 assert all(props[item] for item in ['DeckChair01','Kiosk01','Parasol01','TableCommercial01'])
 assert not any('Tree' in k or 'Bush' in k for k in props)
 print('props',props)
nets=s['SubNets']
edges=defaultdict(set);points={}
for i,n in enumerate(nets):
 a,b=map(lambda k:pos(n['m_BezierCurve'][k]),'ad')
 u,v=(n['m_NodeIndex'][k] for k in 'xy')
 assert a!=b
 for k,t in [(u,a),(v,b)]:assert points.setdefault(k,t)==t
 if i<18:
  assert abs(a[0])==abs(b[0])==200 or abs(a[2])==abs(b[2])==304
  if i<8:assert a[2]<-180 and a[1]==12 and name(n['m_NetPrefab'])=='Twoway Train Track'
  elif i<10:assert a[2]>0 and a[1]==.18 and name(n['m_NetPrefab'])=='Oneway Tram Track'
  else:assert a[1]<0 and name(n['m_NetPrefab'])=='Twoway Subway Track'
 else:
  assert name(n['m_NetPrefab'])=='Invisible Pedestrian Path'
  assert v not in edges[u]
  assert math.dist(a[::2],b[::2])>=2*abs(a[1]-b[1])
  edges[u].add(v);edges[v].add(u)
assert sorted(points)==list(range(len(points)))
assert points[36]==(0,0,304)
assert nets[8]['m_BezierCurve']['a']['x']==-nets[9]['m_BezierCurve']['a']['x']
todo=[36];seen=set()
while todo:
 k=todo.pop();seen.add(k);todo.extend(edges[k]-seen)
assert seen==set(edges) and len(seen)==146
stops=[pos(o['m_Position']) for o in s['SubObjects'] if name(o['m_Object']).startswith('Integrated')]
assert len(stops)==18
assert len(s['SubAreas'])==10
for area in s['SubAreas'][:9]:
 a,_,b,_,close=[pos(q) for q in area['m_NodePositions']['$rcontent']]
 assert close==a
 def inside(q,tol):return a[0]<=q[0]<=b[0] and b[2]<=q[2]<=a[2] and abs(a[1]-q[1])<=tol
 assert any(inside(points[i],.02) for i in seen)
 assert sum(inside(q,1.1) for q in stops)==2
 assert any(inside(pos(o['m_Position']),.02) for o in s['SubObjects'] if name(o['m_Object'])=='Pedestrian Access Location')
print('Connected from front to all',len(seen),'nodes, 9 platforms, 18 stops. Geometry only.')
