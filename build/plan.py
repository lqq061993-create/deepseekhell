from pathlib import Path
import math,json,sys,random
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Tests'))
from tracks import station,root,point
j,c=station()
names={'UnityGUID:'+v:k for k,v in json.loads((root/'Network/vanilla.json').read_text()).items()}
for f in (root/'Native/WhaleBayCity').glob('* Mesh_*.Prefab.cid'):names['CID:'+f.read_text().strip()]=f.name.split(' Mesh')[0]
entries=[(names[e['m_Object']],*point(e['m_Position'])) for e in c['Objects']]+[(names[e['m_Mesh']],*point(e['m_Position'])) for e in j['m_Meshes']['$rcontent'][1:]]
s=['<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="1140" viewBox="0 0 1280 1140"><rect width="1280" height="1140" fill="#f7f5ee"/>']
def text(x,y,t,size=19,color='#153e36',bold=0,anchor='start'):
 s.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" fill="{color}" font-weight="{700 if bold else 400}" font-size="{size}" font-family="Microsoft YaHei">{t}</text>')
def box(x,y,w,h,color,r=0):
 s.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" fill="{color}" rx="{r}"/>')
def circle(x,y,r,color,stroke='none',lw=.13):
 s.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="{lw}"/>')
def canopy(x,y,r,color,seed):
 rnd=random.Random(seed)
 circle(x+.55,y+.65,r,'#40604344')
 circle(x,y,r*.91,color,'#f3f3d9',.11)
 for k in range(10):
  a=math.pi*k*.2;q=.69*r
  circle(x+math.cos(a)*q,y+math.sin(a)*q,r*rnd.uniform(.24,.37),color)
 for k in range(14):
  u=rnd.uniform(-.77,.39);v=rnd.uniform(-.7,.4)
  circle(x+u*r,y+v*r,r*rnd.uniform(.04,.15),'#ffffff34')
 circle(x,y,r*.11,'#173e36')
text(50,58,'新春宫城    /    四庭种植图',36,bold=1)
text(1230,55,'0.3.1     •     靠铁路侧',19,anchor='end')
text(50,94,'依据车站预制件坐标绘制，四块大花园等比例展示。省略中轴小景和回廊，树冠为示意。',18,'#49645a')
colors={'BirchTree01':'#72a55d','AppleTree01':'#859e43','SpruceTree01':'#315e57','PineTree01':'#366650','Bamboo01':'#5d9b67','Cypress01':'#497249','CherryBlossom01':'#ea9db0','StonePine01':'#23624e','WhaleBayCityYulanBloom':'#fffaf0','WhaleBayCityRedPlumBloom':'#c64755','WhaleBayCityGinkgoGold':'#e5ac28'}
for i,(x,z,title,sub) in enumerate([(102,-140,'石松庭','倒影池、喷泉与错落的景石'),(-102,-140,'红梅庭','竹林、石组与一方静水'),(102,-66,'玉兰庭','樱花、喷泉与日光躺椅'),(-102,-66,'银杏庭','双池、花坛与对称林荫道')]):
 X=330+i%2*620;Y=380+i//2*452
 text(X-279,Y-214,title,26,bold=1)
 text(X-174,Y-215,sub,18,'#49645a')
 s.append(f'<g transform="translate({X} {Y}) scale(7.85)">')
 box(0,0,72,52,'#e9e4da')
 for area in c['Areas']:
  if 'Surface' not in names[area['m_AreaPrefab']]:continue
  a,_,b=map(point,area['m_NodePositions']['$rcontent'][:3]);u=x-(a[0]+b[0])/2;v=(a[2]+b[2])/2-z
  if abs(u)<36 and abs(v)<26:box(u,v,b[0]-a[0],a[2]-b[2],'#bfd3a6' if 'Grass' in names[area['m_AreaPrefab']] else '#fff8e7')
 for n,a,h,b in entries:
  u=x-a;v=b-z
  if abs(u)>35 or abs(v)>25:continue
  if n=='ParkReflectionPond01':
   box(u,v,7,14,'#e5e3d6',.5);box(u,v,6.2,13.2,'#55a9b7',.45)
   for t in [-2,1,4]:box(u+.4,v+t,3,.13,'#a3d9d5')
  elif n=='LargeFountain01':
   circle(u,v,4.45,'#55a9b7','#fff9ea',.55)
   for k in [1,2.6]:circle(u,v,k,'none','#bfedea',.23)
  elif n in colors:canopy(u,v,7.1 if (u,v)==(0,0) else 2.55 if n in ('Bamboo01','Cypress01') else 3.65,colors[n],a*100+b)
  elif 'Rock' in n or 'Boulder' in n:
   r=2.3 if 'Boulder' in n else .53
   circle(u,v,r,'#737b76');circle(u-r*.14,v-r*.24,r*.75,'#99a199')
  elif n=='DeckChair01':box(u,v,2.35,1.02,'#b37846',.28)
  elif n=='GardenBench03':box(u,v,.7,2.2,'#754830')
  elif n=='Parasol01':circle(u,v,1.32,'#fff6d4','#be9050')
  elif 'Bush' in n or 'Flowerbed' in n:
   circle(u,v,1.02,'#558248')
   if 'Flower' in n:
    for k in [-.5,0,.5]:circle(u+k,v+k*k-.14,.32,'#f9ac8a' if '02' in n else '#ffefc8')
 s.append('</g>')
box(640,1062,1180,1,'#cad1bf')
for i,(color,t) in enumerate([('#497249','外围树木和竹林'),('#55a9b7','水池'),('#838e87','景石'),('#b37846','休息设施'),('#eadcc2','步道')]):
 u=[60,270,410,550,720][i];circle(u,1100,8,color);text(u+18,1106,t,18)
text(1230,1106,'靠站厅侧',19,anchor='end')
s.append('</svg>')
(root/'Docs'/'GardenPlan.svg').write_text('\n'.join(s),encoding='utf8')
