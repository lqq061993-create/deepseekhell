from tracks import *
from collections import Counter
j,c=station()
names={'UnityGUID:'+v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
meshes=j['m_Meshes']['$rcontent'][1:]
assert len(meshes)==3, 'Only one of each upstream tree'
idmap={'CID:'+p.read_text().strip():p.name.split(' Mesh')[0] for p in (root/'Native/WhaleBayCity').glob('* Mesh_*.Prefab.cid')}
trees=[(idmap[t['m_Mesh']],*point(t['m_Position'])) for t in meshes]
props=[(names[o['m_Object']],*point(o['m_Position'])) for o in c['Objects']]
areas=Counter(names[a['m_AreaPrefab']] for a in c['Areas'])
assert areas['Grass Surface 01']>=4 and areas['Pavement Surface 01']>=4
centers={(-102,-66):'WhaleBayCityGinkgoGold',(102,-66):'WhaleBayCityYulanBloom',(-102,-140):'WhaleBayCityRedPlumBloom',(102,-140):'StonePine01'}
species={'StonePine01','AppleTree01','BirchTree01','Bamboo01','CherryBlossom01','Cypress01','PineTree01','SpruceTree01','OakTree01','NA_LondonPlaneTree01','EU_ChestnutTree01'}
profiles=set()
for (x,z),specimen in centers.items():
 local=[(n,i,k) for n,i,y,k in props+trees if abs(i-x)<36 and abs(k-z)<26]
 assert [n for n,i,k in local if i==x and k==z]==[specimen]
 count=Counter(n for n,i,k in local)
 profiles.add(tuple(sorted(count.items())))
 assert sum(1 for n,i,k in local if n in species and (abs(x-i)>=18 or abs(z-k)>=16))>=18
 assert sum(v for n,v in count.items() if n.startswith('Boulder'))>=2
 assert count['LargeFountain01']+count['LargeFountain02']==(2 if (x,z) in [(-102,-66),(102,-140)] else 1)
 assert count['DeckChair01']>=2 and count['FlowerBushCity02']>=2 and count['GreenBushCity01']>=2
 print(specimen,'perimeter trees',sum(1 for n,i,k in local if n in species and (i,k)!=(x,z)))
assert len(profiles)==4
# Verify outer side promenades (x in [+-170, +-192]) are richly planted and contrasting left vs right
east_outer=Counter(n for n,x,y,z in props if x<-168 and -170<z<-30 and n in species|{'SycamoreMaple01'})
west_outer=Counter(n for n,x,y,z in props if x>168 and -170<z<-30 and n in species|{'SycamoreMaple01'})
assert sum(east_outer.values())>=14 and sum(west_outer.values())>=14 and east_outer!=west_outer
for s in [-1,1]:
 front=Counter(n for n,x,y,z in props if 10<s*x<50 and z>180)
 assert front['SycamoreMaple01']==6 and front['Flowerbed01']>=8
for n,x,y,z in trees+[(n,x,y,z) for n,x,y,z in props if n in species or n=='SycamoreMaple01']:
 for e in c['Nets']:
  p,q=(point(e['m_BezierCurve'][k]) for k in 'ad')
  if min(p[1],q[1])>15 or max(p[1],q[1])<-1:continue
  dx,dz=q[0]-p[0],q[2]-p[2]
  t=min(1,max(0,((x-p[0])*dx+(z-p[2])*dz)/(dx*dx+dz*dz)))
  assert math.hypot(x-p[0]-dx*t,z-p[2]-dz*t)>=4,(n,x,z,p,q)
print('PASS gardens & contrasting outer promenades:',Counter(t[0] for t in trees))
