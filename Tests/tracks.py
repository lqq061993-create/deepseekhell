"""Check the actual serialized station against the intended track routes."""
import csv,json,math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def station(native=root/"Native"):
 j=json.loads(next((native/'WhaleBayCity').glob('WhaleBayCity_578*.Prefab')).read_text().replace('$fstrref:',''))
 c={o['name']:o for o in j['components']['$rcontent']}
 return j,{t:c['ObjectSub'+t]['m_Sub'+t]['$rcontent'] for t in ['Objects','Nets','Areas']}
def point(p):return tuple(p[k] for k in 'xyz')
def check(native=root/"Native"):
 j,c=station(native)
 names={'UnityGUID:'+v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
 tracks=[e for e in c['Nets'] if 'Track' in names[e['m_NetPrefab']]]
 nodes=set()
 with (root/'Network/tracks.csv').open() as f: rows=list(csv.DictReader(f))
 assert len(rows)==18
 for row in rows:
  xyz=lambda i:tuple(float(row[k+i]) for k in 'xyz')
  a,b=xyz('0'),xyz('1')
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
 assert not tracks and nodes==set(range(len(nodes)))
 print('18 routes, shared joints, platform centers clear, max 200m,',len(nodes),'track nodes')
if __name__=='__main__':check()
