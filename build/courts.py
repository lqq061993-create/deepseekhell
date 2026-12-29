"""Plan drawn from shipped native props and pavilion lane coordinates."""
from plan import *
s[:]=['<svg xmlns="http://www.w3.org/2000/svg" width="1420" height="960" viewBox="0 0 1420 960"><rect width="1420" height="960" fill="#faf7ef"/>']
text(55,68,'地铁庭园与蓝鲸馆步道',36,bold=1)
text(1365,62,'0.3.3    /    预制件平面图',20,anchor='end')
box(710,101,1310,2,'#ced5c6')
text(56,150,'新春宫城  ·  四座入口',24,bold=1)
text(716,150,'蓝鲸幻想馆  ·  18 段人行道',24,bold=1)
s.append('<g transform="translate(353 511) scale(5.45)">')
box(0,0,105,122,'#eae6da',3)
for x in (-21,21):
 box(x,0,4,122,'#fffdf7')
 for z in (-32,32):
  box(0,z,104,4,'#fffdf7')
  box(x*37/21,z,6,36,'#c2d4ab',2)
  for d in (-10,10):box(x+d,z+(24 if z>0 else -15),10,9,'#c2d4ab',1)
for r in [25,22,19]:circle(0,0,r,'none','#be9865',.28)
for r,m in [(16,'#f7e9ca'),(13,'#bb4831'),(9,'#8b3227')]:circle(0,0,r,m,'#d89d4b',.4)
text(0,2,'M',6,'#ffefce',1,'middle')
for x,z,n in [(-21,-32,'横檐'),(21,-32,'八角'),(-21,32,'单檐'),(21,32,'重檐')]:
 if n=='八角':circle(x,z,10,'#b94931','#dcaa60',.6)
 else:
  box(x,z,20 if n=='横檐' else 15,20,'#bf5134',2)
  if n=='重檐':box(x,z,12,15,'#8c3025',1)
 text(x,z+1.5,n,3.7,'#fff7db',1,'middle')
for n,a,h,b in entries:
 x=-a-111;z=b-226
 if abs(x)>50 or abs(z)>60 or h<0:continue
 if n in colors:canopy(x,z,3.6,colors[n],x+z*77)
 if n.startswith('Flowerbed'):box(x,z,2.3,4.4,'#c87545',.6)
 if n.startswith('FlowerBush'):circle(x,z,1.15,'#cc7086','#fff0c5',.18)
s.append('</g>')
p=json.loads(next((root/'Native/BlueWhalePavilionPark').glob('BlueWhalePavilionPark_*.Prefab')).read_text().replace('$fstrref:',''))
c={t['name']:t for t in p['components']['$rcontent']}
s.append('<g transform="translate(1041 511) scale(10.38)">')
box(0,0,64,64,'#eae6da',1.6)
box(0,-6,38,29,'#b2c3be',7)
box(0,-6,35,26,'#678782',6)
text(0,-5,'蓝鲸幻想馆',2.5,'#ffffff',1,'middle')
for side in (-1,1):box(side*15,21.5,20,11,'#81c9c6',5)
box(0,31,64,2,'#adaeaa')
pts=set()
for l in c['ObjectSubLanes']['m_SubLanes']['$rcontent']:
 (x,y,z),(u,h,v)=(point(l['m_BezierCurve'][t]) for t in 'ad')
 pts.update([(-x,z),(-u,v)])
 s.append(f'<path d="M{-x} {z} L{-u} {v}" fill="none" stroke="#19725c" stroke-width=".55"/>')
for x,z in pts:circle(x,z,.52,'#faf7ef','#19725c',.26)
for o in c['ObjectSubObjects']['m_SubObjects']['$rcontent']:
 n=names[o['m_Object']];x,y,z=point(o['m_Position'])
 if n=='Kiosk01':box(-x,z,3.4,4,'#b47039',.45)
 elif n=='GardenBench03':box(-x,z,2.5,.8,'#b47039')
 elif not n.startswith('Pedestrian'):circle(-x,z,.64,'#c38344')
text(0,5.8,'正门',1.5,'#ffffff',1,'middle')
text(3,30,'临街',1.5,'#285349')
s.append('</g>')
for x,m,t in [(74,'#669750','乔木'),(210,'#c87545','花坛'),(350,'#cc7086','花灌木'),(735,'#19725c','步行路线'),(924,'#b47039','休闲设施'),(1120,'#81c9c6','水池')]:
 circle(x,886,7,m);text(x+18,893,t,19)
text(55,936,'两图比例不同。树木、设施及建筑轮廓均为示意，步行线表示预制件中的连接关系。',17,'#677b73')
s.append('</svg>')
(root/'Docs'/'Courts.svg').write_text('\n'.join(s),encoding='utf8')
