"""Check the actual serialized station against staggered L2/L3 rail routes, L2 highway, and L1 bus transitway/left bus connector."""
import csv,json,math
from collections import defaultdict
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def building(name,native=root/"Native"):
 # Directory enumeration order varies. Exclude _LOD1/2 Mesh and reject duplicates.
 files=[f for f in (native/name).glob(name+'_*.Prefab') if ' Mesh' not in f.name]
 assert len(files)==1,(name,files)
 j=json.loads(files[0].read_text(encoding='utf8').replace('$fstrref:',''))
 assert j['name']==name
 return j
def station(native=root/"Native"):
 j=building('WhaleBayCity',native)
 c={o['name']:o for o in j['components']['$rcontent']}
 return j,{t:c['ObjectSub'+t]['m_Sub'+t]['$rcontent'] for t in ['Objects','Nets','Areas']}
def point(p):return tuple(p[k] for k in 'xyz')
def check(native=root/"Native"):
 j,c=station(native)
 names={'UnityGUID:'+v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
 tracks=[e for e in c['Nets'] if 'Track' in names[e['m_NetPrefab']]]
 roads=[e for e in c['Nets'] if names[e['m_NetPrefab']] in ('Small Road','Highway Twoway - 2 lanes','Double Public Transport Lane','Oneway Public Transport Lane','Invisible Road Path - 1xOneway')]
 nodes=set()
 with (root/'Network/tracks.csv').open() as f: rows=list(csv.DictReader(f))
 assert len(rows)==18
 rail_l2_z=set(); rail_l3_z=set()
 for row in rows:
  xyz=lambda i:tuple(float(row[k+i]) for k in 'xyz')
  a,b=xyz('0'),xyz('1')
  if row['mode']=='rail':
   if a[1]==12.0:rail_l2_z.add(a[2])
   elif a[1]==24.0:rail_l3_z.add(a[2])
   else:raise AssertionError(('Unexpected rail y',a[1]))
  stop=tuple(float(row['stop'+k]) for k in 'XYZ')
  net={'rail':'Twoway Train Track','tram':'Oneway Tram Track','metro':'Twoway Subway Track'}[row['mode']]
  end=None;cross=0
  while a!=b:
   e=tracks.pop(0);curve=e['m_BezierCurve']
   assert names[e['m_NetPrefab']]==net and point(curve['a'])==a
   i,k=(e['m_NodeIndex'][axis] for axis in 'xy')
   if end is not None:assert end==i
   else:assert i not in nodes
   assert k not in nodes and i!=k
   nodes.update([i,k]);end=k
   d=point(curve['d']);length=math.dist(a,d)
   assert 24<=length<=200,(net,a,d,length)
   assert abs(math.dist(a,b)-math.dist(d,b)-length)<.001
   if abs(math.dist(a,stop)+math.dist(d,stop)-length)<.001:
    assert min(math.dist(a,stop),math.dist(d,stop))>=50
    cross+=1
   a=d
  assert cross==1
 # Verify alternating horizontally staggered L2 (-208,-256) and L3 (-232,-280) rail tracks!
 assert rail_l2_z=={-202.0,-214.0,-250.0,-262.0},('Expected L2 staggered rail z',rail_l2_z)
 assert rail_l3_z=={-226.0,-238.0,-274.0,-286.0},('Expected L3 staggered rail z',rail_l3_z)
 assert not tracks and nodes==set(range(len(nodes)))

 # Verify L2 (+12m) Elevated Highway (Highway Twoway - 2 lanes), L1 (0m) Bus Transitway + West Bus Connector + Oneway Left Bus Bays, and West Parking Loop
 l2_edges=[e for e in roads if names[e['m_NetPrefab']] in ('Small Road','Highway Twoway - 2 lanes')]
 bus_edges=[e for e in roads if names[e['m_NetPrefab']] in ('Double Public Transport Lane','Oneway Public Transport Lane')]
 park_edges=[e for e in roads if names[e['m_NetPrefab']]=='Invisible Road Path - 1xOneway']
 assert len(l2_edges)==2 and all(point(e['m_BezierCurve']['a'])[1]==12.0 and point(e['m_BezierCurve']['a'])[2]==-188.0 for e in l2_edges)
 # Verify L1 bus network forms ONE connected component linking EW busway (-200..+200, z=-188) via West connector (x=184, underpass y=-7.5) to Left bus bays (x=100 in, x=64 out, z=304)
 bus_adj=defaultdict(set); bus_pts={}
 for e in bus_edges:
  a,d=point(e['m_BezierCurve']['a']),point(e['m_BezierCurve']['d'])
  u,v=e['m_NodeIndex']['x'],e['m_NodeIndex']['y']
  assert u!=v and 10<=math.dist(a,d)<=200,('bus edge',a,d)
  for k,pt in ((u,a),(v,d)):assert bus_pts.setdefault(k,pt)==pt
  bus_adj[u].add(v);bus_adj[v].add(u)
 start_node=next(k for k,pt in bus_pts.items() if pt==(-200,0,-188))
 seen=set();q=[start_node]
 while q:
  cur=q.pop();seen.add(cur);q.extend(bus_adj[cur]-seen)
 assert seen==set(bus_pts),('Disconnected L1 bus network',len(seen),len(bus_pts))
 pts_set=set(bus_pts.values())
 for req in [(-200,0,-188),(200,0,-188),(184,0,-188),(184,-7.5,44),(184,-7.5,80),(100,0,304),(88,0,286),(76,0,286),(64,0,304)]:
  assert req in pts_set,('Missing required L1 bus junction/exit',req)
 # Verify v0.6.2 West parking lot one-way loop (123,0,304 -> 123,0,182.5 -> 145,0,182.5 -> 145,0,304)
 assert len(park_edges)==5,('Expected 5 West parking loop edges',len(park_edges))
 park_pts={point(e['m_BezierCurve'][k]) for e in park_edges for k in ('a','d')}
 for req in [(123,0,304),(123,0,182.5),(145,0,182.5),(145,0,304)]:
  assert req in park_pts,('Missing required West parking point',req)
 for e in roads:nodes.update([e['m_NodeIndex']['x'],e['m_NodeIndex']['y']])
 print('18 staggered rail/tram/metro routes + L2 highway + connected L1 bus transitway & oneway bus bays + West parking loop,',len(nodes),'nodes')
if __name__=='__main__':check()
