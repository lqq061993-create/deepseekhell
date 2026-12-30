"""Read shipped prefabs rather than relying on the layout generator."""
from pathlib import Path
from collections import Counter,defaultdict
import re,json,csv,math,hashlib,sys,struct
root=Path(__file__).resolve().parents[1]
native=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Native'
ids={v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
cids={f.read_text().strip():f for f in native.rglob('*.cid') if ('Whale' in f.name or 'DroolingDragonStatue' in f.name)}
assert len(cids)==144 and len([p for p in native.rglob("*.cid") if ("Whale" in p.name or "DroolingDragonStatue" in p.name)])==144
for cid,path in cids.items():assert path.with_suffix('').is_file()
for f in native.rglob('*.Prefab'):
 if not ('Whale' in f.name or 'DroolingDragonStatue' in f.name): continue
 for ref in re.findall(r'(?:CID:|assetdb://global/)([a-f0-9]{32})',f.read_text()):
  assert ref in cids,(ref,f)
for f in native.glob('*.Surface'):
 if not ('Whale' in f.name or 'DroolingDragonStatue' in f.name): continue
 data=f.read_bytes()
 for attr in ['BaseColor','ControlMask','Emissive','MaskMap','Normal']:
  stem=f.name.rsplit('_',1)[0]+'_'+attr+'_'
  cid=next(k for k,v in cids.items() if v.name.startswith(stem))
  assert bytes.fromhex(cid)[::-1] in data or bytes.fromhex(''.join(cid[i:i+2][::-1] for i in range(0,32,2))) in data,(attr,f)
for f in native.glob('*.Geometry'):
 if not ('Whale' in f.name or 'DroolingDragonStatue' in f.name): continue
 b=f.read_bytes()
 assert struct.unpack_from('<HII',b)==(1,1,3)
 count,idx=struct.unpack_from('<2I',b,86)
 assert len(b)==138+sum(struct.unpack_from('<15I',b,22))
 sub_folder=next(cand for cand in ('WhaleBayCityHD','WhaleBayCity','DroolingDragonStatueHD','DroolingDragonStatue','BlueWhalePavilionParkHD','BlueWhalePavilionPark') if f.name.startswith(cand))
 mesh=next((native/sub_folder).glob(f.name.rsplit('_',1)[0]+' Mesh_*.Prefab'))
 for key,val in [('Index',idx),('Vertex',count)]:
  assert int(re.search('"m_'+key+'Count": (\\d+)',mesh.read_text())[1])==val
print('All 144 asset IDs (6 buildings) and geometry/texture references checked')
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

s=components('WhaleBayCity',(50,76));s_hd=components('WhaleBayCityHD',(50,76))
p=components('BlueWhalePavilionPark',(8,8));p_hd=components('BlueWhalePavilionParkHD',(8,8))
dr=components('DroolingDragonStatue',(10,10));dr_hd=components('DroolingDragonStatueHD',(10,10))
for x in (p,p_hd,dr,dr_hd):
 assert all(name(l['m_LanePrefab'])=='Invisible Pedestrian Lane 2' for l in x['SubLanes'])
for target in [s,s_hd,p,p_hd,dr,dr_hd]:
 props=Counter(name(o['m_Object']) for o in target['SubObjects'])
 assert all(props[item] for item in ['DeckChair01','Kiosk01','Parasol01','TableCommercial01'])
 print('props',len(target['SubObjects']),'unique',len(props))

# Verify left vs right native prop differentiation on all six buildings
for label,target in [('WhaleBayCity',s),('WhaleBayCityHD',s_hd),('BlueWhalePavilionPark',p),('BlueWhalePavilionParkHD',p_hd),('DroolingDragonStatue',dr),('DroolingDragonStatueHD',dr_hd)]:
 left=Counter(name(o['m_Object']) for o in target['SubObjects'] if o['m_Position']['x']<-1 and not name(o['m_Object']).startswith(('Pedestrian','Integrated')))
 right=Counter(name(o['m_Object']) for o in target['SubObjects'] if o['m_Position']['x']>1 and not name(o['m_Object']).startswith(('Pedestrian','Integrated')))
 assert left and right and left!=right,(label,'left/right must differ')

# Verify 100% of Pedestrian Access Location markers sit inside a Walking Area or Hangaround Area (Warn.cs flag2 && flag3)
def check_access_areas(label,target):
 nav_areas=[]
 for a in target['SubAreas']:
  an=name(a['m_AreaPrefab'])
  if an not in ('Walking Area','Hangaround Area','Park Area'):continue
  pts=[pos(q) for q in a['m_NodePositions']['$rcontent']]
  xs=[q[0] for q in pts]; ys=[q[1] for q in pts]; zs=[q[2] for q in pts]
  nav_areas.append((an,min(xs),max(xs),sum(ys)/len(ys),min(zs),max(zs)))
 acc=[o for o in target['SubObjects'] if name(o['m_Object'])=='Pedestrian Access Location']
 assert acc,(label,'must have Pedestrian Access Location')
 for o in acc:
  x,y,z=pos(o['m_Position'])
  hit=any(x0-0.05<=x<=x1+0.05 and z0-0.05<=z<=z1+0.05 and abs(y-ay)<=0.5 for _,x0,x1,ay,z0,z1 in nav_areas)
  assert hit,(label,'orphan Pedestrian Access Location outside Walking/Hangaround Area',(x,y,z))
 print(f'{label}: all {len(acc)} Pedestrian Access Locations strictly inside Walking/Hangaround Areas')
for lbl,tgt in [('WhaleBayCity',s),('WhaleBayCityHD',s_hd),('BlueWhalePavilionPark',p),('BlueWhalePavilionParkHD',p_hd),('DroolingDragonStatue',dr),('DroolingDragonStatueHD',dr_hd)]:
 check_access_areas(lbl,tgt)

from tracks import check
check(native)
nets=s['SubNets']
firstWalk=next(i for i,n in enumerate(nets) if name(n['m_NetPrefab'])=='Invisible Pedestrian Path')
edges=defaultdict(set);points={}
for i,n in enumerate(nets):
 a,b=map(lambda k:pos(n['m_BezierCurve'][k]),'ad')
 u,v=(n['m_NodeIndex'][k] for k in 'xy')
 assert a!=b
 for k,t in [(u,a),(v,b)]:assert points.setdefault(k,t)==t
 if i>=firstWalk:
  assert name(n['m_NetPrefab'])=='Invisible Pedestrian Path'
  assert v not in edges[u]
  # Strict CS2 pedestrian slope limit <= 25% (horizontal >= 4.0 * |dy|)
  assert math.dist(a[::2],b[::2])>=4.0*abs(a[1]-b[1])-1e-5,(a,b)
  edges[u].add(v);edges[v].add(u)
assert sorted(points)==list(range(len(points)))
entrance=nets[firstWalk]['m_NodeIndex']['x']
assert points[entrance]==(0,0,304)
assert min(edges)==entrance
todo=[entrance];seen=set()
while todo:
 k=todo.pop();seen.add(k);todo.extend(edges[k]-seen)
assert seen==set(edges) and len(seen)>=200,(len(seen),len(edges))
stops=[pos(o['m_Position']) for o in s['SubObjects'] if name(o['m_Object']).startswith('Integrated')]
assert len(stops)==23,('Expected 18 rail/tram/metro + 5 bus stops',len(stops))
# 9 transit platform Hangaround Areas + 1 L2 highway drop-off + 1 L1 bus transitway + 3 left bus islands + 1 street Walking Area + 52 garden surfaces = 67
assert len(s['SubAreas'])==67,len(s['SubAreas'])
for area in s['SubAreas'][:9]:
 a,_,b,_=[pos(q) for q in area['m_NodePositions']['$rcontent']]
 def inside(q,tol):return a[0]<=q[0]<=b[0] and b[2]<=q[2]<=a[2] and abs(a[1]-q[1])<=tol
 assert any(inside(points[i],.02) for i in seen)
 assert sum(inside(q,1.1) for q in stops)==2
 assert any(inside(pos(o['m_Position']),.02) for o in s['SubObjects'] if name(o['m_Object'])=='Pedestrian Access Location')
for area in s['SubAreas'][9:14]:
 a,_,b,_=[pos(q) for q in area['m_NodePositions']['$rcontent']]
 def inside(q,tol):return a[0]<=q[0]<=b[0] and b[2]<=q[2]<=a[2] and abs(a[1]-q[1])<=tol
 assert any(inside(points[i],.02) for i in seen)
 assert any(inside(pos(o['m_Position']),.02) for o in s['SubObjects'] if name(o['m_Object'])=='Pedestrian Access Location')
print('Connected from front to all',len(seen),'nodes (all slopes <= 25%), 9 rail/tram/metro platforms, 23 transit stops (incl. 5 bus), L2 drop-off & L1 bus concourse + 3 left bus islands.')
