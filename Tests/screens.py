"""Regression cases from the in-game screenshots and v0.4.0 upgrades. No running game required."""
from tracks import *
import unittest
names={'UnityGUID:'+v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
j,c=station()
props=[(names[o['m_Object']],*point(o['m_Position'])) for o in c['Objects']]
class Screens(unittest.TestCase):
 def test_area(self):
  for a in c['Areas']:
   pts=[point(p) for p in a['m_NodePositions']['$rcontent']]
   self.assertEqual(len(pts),4)
   self.assertEqual(len(set(pts)),4)
   self.assertEqual(a['m_ParentMeshes']['$plength'],4)
   self.assertGreater(sum(x*v-z*u for (x,y,z),(u,h,v) in zip(pts,pts[1:]+pts[:1])),0)
 def test_tram(self):
  tram=[n for n in c['Nets'] if names[n['m_NetPrefab']]=='Oneway Tram Track']
  self.assertEqual(len(tram),6)
  for n in tram:
   for k in 'abcd':
    x,y,z=point(n['m_BezierCurve'][k])
    self.assertEqual(y,0)
    self.assertIn(z,(56,68))
  self.assertEqual(sorted(y for n,x,y,z in props if n=='Integrated Tram Stop'),[0,0])
 def test_park(self):
  p=json.loads(next((root/'Native/BlueWhalePavilionPark').glob('BlueWhalePavilionPark_*.Prefab')).read_text().replace('$fstrref:',''))
  data={t['name']:t for t in p['components']['$rcontent']}
  edges={}
  for l in data['ObjectSubLanes']['m_SubLanes']['$rcontent']:
   a,b=(point(l['m_BezierCurve'][k]) for k in 'ad')
   for u,v in ((a,b),(b,a)):edges.setdefault(u,set()).add(v)
  todo=[(0,0,32)];seen=set()
  while todo:
   q=todo.pop();seen.add(q);todo.extend(edges[q]-seen)
  self.assertEqual(set(edges),seen)
  for o in data['ObjectSubObjects']['m_SubObjects']['$rcontent']:
   x,y,z=point(o['m_Position'])
   self.assertLess(min(math.hypot(x-i,z-k) for i,j,k in seen),11.5,(x,z))
 def test_gates(self):
  for x in (-90,-132):
   for z in (194,258):
    local=[n for n,i,y,k in props if abs(x-i)<21 and abs(z-k)<31 and y>=0]
    self.assertTrue(any(n.startswith('Flowerbed') for n in local))
    self.assertTrue(any(n in ('Cypress01','CherryBlossom01','BirchTree01','AppleTree01') for n in local))
 def test_stairs(self):
  pts={point(n['m_BezierCurve'][k]) for n in c['Nets'] for k in 'ad'}
  for s in (-1,1):
   for pt in [(s*42,63.42,-6),(s*54,23,-16),(s*42,.27,-28)]:self.assertTrue(pt in pts,str(pt))
 def test_stone(self):
  for s in (-1,1):
   self.assertGreaterEqual(sum(n.startswith('Rock') and s*x>156 and -178<z<-28 for n,x,y,z in props),6)
if __name__=='__main__':unittest.main()
