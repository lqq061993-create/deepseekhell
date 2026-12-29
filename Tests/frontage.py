"""Check the actual frontage, not just internal reachability. No simulated game."""
from tracks import *
import unittest
ids=json.loads((root/'Network/vanilla.json').read_text())
def check_front(name):
 f=next((root/'Native'/name).glob(name+'_*.Prefab'))
 j=json.loads(f.read_text().replace('$fstrref:',''))
 front=j['m_LotDepth']*4
 assert '|Game.Prefabs.ObjectMeshInfo, Game' in j['m_Meshes']['$rcontent'][0]['$type']

 parts={k['name']:k for k in j['components']['$rcontent']}
 def rows(t):return parts['ObjectSub'+t]['m_Sub'+t]['$rcontent']
 def ref(n):return 'UnityGUID:'+ids[n]
 assert '|Game.Prefabs.ObjectSubObjectInfo, Game' in rows('Objects')[0]['$type']
 entries=[o for o in rows('Objects') if o['m_Object']==ref('Pedestrian Access Location') and point(o['m_Position'])==(0,0,front-.5)]
 assert len(entries)==1 and entries[0]['m_ParentMesh']==-1,'Street access is attached to the building mesh'
 areas=[a for a in rows('Areas') if a['m_AreaPrefab']==ref('Walking Area')]
 assert len(areas)==1
 a=areas[0]
 pos=[point(q) for q in a['m_NodePositions']['$rcontent']]
 assert all(v==-1 for v in a['m_ParentMeshes']['$pcontent'])
 assert len([p for p in pos if p[2]==front])==2 and all(p[1]==0 for p in pos)
 assert min(x for x,y,z in pos)<0<max(x for x,y,z in pos)
 assert min(z for x,y,z in pos)<=front-8
 lanes=rows('Lanes' if front==32 else 'Nets')
 ends=[l['m_ParentMesh'][ax] for l in lanes for k,ax in [('a','x'),('d','y')] if point(l['m_BezierCurve'][k])==(0,0,front)]
 assert ends==[-1],ends
class Entrance(unittest.TestCase):
 def test_pavilion(self):check_front('BlueWhalePavilionPark')
 def test_station(self):check_front('WhaleBayCity')
if __name__=='__main__':unittest.main()
