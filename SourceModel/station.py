"""Whale Bay / metres / X right, Y rear, Z vertical. Run via Blender 4.3."""
from math import pi,sin,cos,sqrt,atan2,tau
from pathlib import Path
from collections import defaultdict
import numpy as np
import json, os, sys
ROOT=Path(__file__).resolve().parents[1]
A=ROOT/'SourceModel'/'Assets'
ATLAS=json.loads((A/'uv.json').read_text())
NAME='WhaleBayCity'
TILE=8
X,Y=200,304
class Mesh:
 def __init__(self):
  self.v=[]; self.f=[]; self.uv=[]; self.smooth=[]
 def poly(self,pts,mat,s=False):
  i=len(self.v);self.v.extend(pts)
  a,b,c,d=ATLAS[mat];coords=((a,b),(c,b),(c,d),(a,d))
  for j in range(2,len(pts)):
   self.f.append((i,i+j-1,i+j));self.smooth.append(s)
   self.uv.extend((coords[0],coords[j-1],coords[j]))
 def model(self,v,f,uv):
  start=len(self.v);self.v.extend(v.tolist())
  self.f.extend((f+start).tolist());self.uv.extend(uv.reshape(-1,2).tolist());self.smooth.extend([True]*len(f))
def group(n):
 global G
 G=meshes[n]
def face(p,m):G.poly(p,m)
def quad(a,b,c,d,m):G.poly((a,b,c,d),m)
def plan(x,y,z,w,h,m):
 a=w*.5;b=h*.5
 quad((x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z),m)
def sign(x,y,z,w,h,m,angle=0):
 a=w*.5*cos(angle);b=w*.5*sin(angle)
 quad((x-a,y-b,z-h/2),(x+a,y+b,z-h/2),(x+a,y+b,z+h/2),(x-a,y-b,z+h/2),m)
def box(x,y,z,w,d,h,m,base=True):
 a=x-w/2;b=x+w/2;c=y-d/2;e=y+d/2;k=z+h
 p=((a,c,z),(b,c,z),(b,e,z),(a,e,z)); q=((a,c,k),(b,c,k),(b,e,k),(a,e,k))
 face(q,m)
 if base:face(p[::-1],m)
 for i in range(4):quad(p[i-1],p[i],q[i],q[i-1],m)
def beam(p,q,w,h,m):
 dx,dy,dz=(q[i]-p[i] for i in range(3))
 l=sqrt(dx*dx+dy*dy);L=sqrt(l*l+dz*dz)
 if l<1e-7:return box(p[0],p[1],min(p[2],q[2]),w,h,abs(dz),m)
 u=(-dy/l,dx/l,0);v=(-dx*dz/l/L,-dy*dz/l/L,l/L)
 def points(a):
  return [tuple(a[k]+(i*u[k]*w+j*v[k]*h)*.5 for k in range(3)) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
 B=points(p);T=points(q)
 face(T,m);face(B[::-1],m)
 for i in range(4):quad(B[i-1],B[i],T[i],T[i-1],m)
def line(a,b,w,z,m):
 x,y=a;dx=b[0]-x;dy=b[1]-y;l=sqrt(dx**2+dy**2)
 u=-dy/l*w/2;v=dx/l*w/2
 quad((x-u,y-v,z),(x+dx-u,y+dy-v,z),(x+dx+u,y+dy+v,z),(x+u,y+v,z),m)
def arc(x,y,z,r,R,m,n=48,start=0,span=tau):
 def p(i,d):
  a=start+span*i/n
  return (x+d*cos(a),y+d*sin(a),z)
 for i in range(n):
  if r:quad(p(i,r),p(i,R),p(i+1,R),p(i+1,r),m)
  else:face([(x,y,z),p(i,R),p(i+1,R)],m)
def cone(x,y,z,r,R,h,m,n=16,lid=True):
 def p(i,d,k):
  a=tau*i/n
  return (x+d*cos(a),y+d*sin(a),k)
 for i in range(n):
  if R:
   quad(p(i,r,z),p(i+1,r,z),p(i+1,R,z+h),p(i,R,z+h),m)
   if lid:face([(x,y,z+h),p(i,R,z+h),p(i+1,R,z+h)],m)
  else:face([p(i,r,z),p(i+1,r,z),(x,y,z+h)],m)
def pole(x,y,h=6):
 if not near:return
 box(x,y,.13,.19,.19,h,'navy',False);box(x,y,h-.4,.29,.29,.88,'light',False)
def bench(x,y):
 if near:
  box(x,y,.16,3.5,.87,.38,'wood',False);box(x,y+.36,.54,3.5,.15,.52,'wood',False)
def logo(x,y,z,w,h,m):
 box(x,y,z-h/2,w+.24,.26,h+.24,'navy')
 sign(x,y-.14,z,w,h,m)
def bigM(x,y,z,w):
 box(x,y,z,w,.75,w,'blue')
 for side in [-1,1]:sign(x,y+side*.39,z+w*.5,w*.98,w*.98,'metro',pi if side>0 else 0)
def girl():
 group('01 • Mascot')
 dat=np.load(A/('girl%d.npz'%lod))
 v=dat['v'].astype('float64');uv=dat['uv'].astype('float64')
 v[:,2]-=min(v[:,2]);v*=46/max(v[:,2]);v[:,2]+=4.3
 uv*=1632/2048;uv[:,:,1]+=1-1632/2048
 G.model(v,dat['f'],uv)
def plaza():
 group('00 • Concourse ground')
 # Ground level and the forecourt
 # Leave both ground-level track beds exposed, including at the lot edge.
 for lo,hi in [(-160,72),(92,448)]:box(0,(lo+hi)/2,0,400,hi-lo,.10,'stone',False)
 plan(0,-80,.11,102,160,'walk')
 for s in (-1,1):
  plan(s*46,-80,.12,18,160,'paver')
  plan(s*13,-95,.126,1,130,'aqua')
  plan(s*14,-95,.126,.18,130,'cobalt')
  plan(s*9,-98,.13,.4,124,'edge')
  if near:
   for j in range(15):plan(s*6.8,-151+j*7,.132,2.7,.38,'ice')
   for j in range(28):plan(s*23,-157+j*4.4,.124,44,.07,'paver')
   for y in [-141,-116,-91,-66,-41]:
    pole(s*16,y,7);bench(s*25,y-10)
   for y in [-151,-126,-101,-76,-51]:
    plan(s*27,y,.135,18,2,'paver')
  if not far:
   for x in [72,150]:
    for y in (48,116):plan(s*x,y,.117,.5,48,'blue')
   for y in [8,32,68,94,128,149]:
    plan(s*111,y,.119,95,.38,'edge')
 group('02 • Halo and reflecting pool')
 n=[64,32,16][lod]
 arc(0,0,.144,0,37,'pearl',n)
 arc(0,0,.15,34,35.4,'cobalt',n)
 arc(0,0,.152,32.7,33.2,'aqua',n)
 cone(0,0,.14,29,29,.59,'ice',n)
 arc(0,0,.745,0,28.24,'pool',n)
 arc(0,0,.76,17.5,20,'deep',n)
 cone(0,0,.74,16,14.5,.87,'pearl',n)
 cone(0,0,1.61,14.3,13.8,1.92,'cobalt',n)
 cone(0,0,3.53,14,14.5,.33,'light',n)
 cone(0,0,3.86,14.6,14.6,.44,'snow',n)
 box(0,-14,1.05,14,2,2.7,'navy')
 sign(0,-15.02,2.48,12.5,2.36,'title')
 if far:return
 for s in [-1,1]:
  for i in range(3):
   arc(0,0,.77,21.2+i*2,21.5+i*2,'foam',20,(0 if s>0 else pi)-.95,1.9)
  for q in range(11):
   a=(q-5)*.174
   x,y=s*25*cos(a),25*sin(a)
   if near:
    h=1.5+2*cos(a*4)**2
    cone(x,y,.77,.51,.11,h,'light',7)
    arc(x,y,.78,.86,1.21,'foam',12)
  if near:
   for q in range(6):
    a=(q-2.5)*.34
    pole(s*31*cos(a),31*sin(a),4)
 for i in range(44 if near else 0):
  a=tau*i/44
  line((35.6*cos(a),35.6*sin(a)),(36.8*cos(a),36.8*sin(a)),.36,.17,'sea')
 group('09 • Avenue signs')
 # Twin wayfinding pylons leave the street-to-plaza axis open
 for s in (-1,1):
  x=s*13
  box(x,-113,.12,1.3,1.8,7.1,'marble');box(x,-113,7,2,2,.45,'goldtip')
  box(x,-114,4.5,5.2,.55,3,'rosewood')
  sign(x,-114.3,6,4.95,2.5,'bus' if s<0 else 'sub')
  if near:
   for y in [-82,-46]:
    box(17*s,y,.15,4.8,1.3,6.2,'rosewood')
    sign(17*s,y-.67,3.9,4.4,4.4,'poster');sign(17*s,y-.68,1.06,4.5,1.08,'bayname')
def festive_logo(x,y,z,w,h,mat):
 box(x,y,z-h/2,w+.52,.36,h+.52,'rosewood')
 box(x,y-.21,z-h/2+.10,w+.24,.18,h+.32,'goldtip')
 sign(x,y-.34,z,w,h,mat)
def festival_post(x,y,h=7,pendant=True):
 from architecture import lantern
 box(x,y,.15,1.08,1.08,.47,'marble')
 cone(x,y,.62,.37,.28,h-.85,'marble',8)
 box(x,y,h-.15,.95,.95,.25,'rosewood')
 if not far:
  box(x,y,h-.85,.73,.73,.21,'goldtip')
  if pendant:
   beam((x-.95,y,h),(x+.95,y,h),.18,.21,'rosewood')
   for sg in [-1,1]:lantern(x+sg*.75,y,h-1.12,.64)
def festival_gate(x,y,w,h=6.8,mat='festival'):
 from architecture import linked_roof,lantern,timber_column
 # A full red timber paifang with two outer traditional flared roofs.
 for sg in [-1,1]:
  u=x+sg*(w/2-1.3)
  timber_column(u,y,.17,h-.55,.51,True)
  if not far:
   box(u,y-.63,.93,.67,.17,min(3.8,h-1.5),'rosewood')
   sign(u,y-.73,2.65,.66,1.15,'fu' if sg<0 else 'spring')
   lantern(u-sg*.92,y-.43,h-2.55,.81)
 box(x,y,h-.93,w,1.32,.7,'rosewood')
 linked_roof(x,y,h,w+1.8,6.7,2.35,'EW',1.55)
 festive_logo(x,y-1.02,h-.68,min(w-3.4,15),1.62,mat)
def carpark():
 from architecture import linked_roof,lantern,timber_column
 group('03 • West parking')
 box(-134,-92,.103,48,126,.04,'paver',False)
 for x in [-145,-123]:plan(x,-142,.15,7,36,'track')
 for x in [-151,-139,-129,-117]:
  if not far:
   plan(x,-89,.155,5.5,84,'cut')
   for j in range(29 if near else 0):plan(x,-131+j*3,.17,5.5,.14,'ivory')
   for sg in [-1,1]:plan(x+sg*2.75,-89,.17,.12,84,'gold')
   for j in [-44,-135]:
    box(x,j,.16,5.8,5.5,.25,'marble',False);plan(x,j,.43,5.4,5.1,'grass')
 for x in [-145,-123]:
  for j in range(12 if near else 0):
   y=-126+j*7;plan(x,y,.168,.16,3,'ivory')
  if not far:
   for y in [-152,-35]:
    festival_post(x-5,y,5.8,False)
    festive_logo(x-5,y,4.85,3.5,3.6,'parking')
 # Two traditional entry bays span the existing drive aisles, never occupying a parking lane.
 for x in [-145,-123]:festival_gate(x,-152,20,6.3,'parking')
 if not far:
  for j in range(5):
   y=-124+j*20
   for x in [-156,-112]:
    festival_post(x,y,7.4)
   # Three hanging red lantern strings across the paved parking court.
   if near and j%2==0:
    beam((-156,y,8.1),(-112,y,8.1),.10,.10,'bronze')
    for k in range(1,7):lantern(-156+44*k/7,y,7.35,.67)
 # Red-gold courtyard boundary arcades and warm festival lanterns form a
 # traditional enclosure around the unchanged 112 parking stalls.
 for x in [-156.5,-111.5]:
  plan(x,-91,.17,.72,121,'rosewood')
  plan(x+.42,-91,.175,.22,121,'gold')
  for cy in [-132,-94,-56]:
   for yy in [cy-16,cy,cy+16]:
    timber_column(x,yy,.16,5.0,.23,False)
    if near:lantern(x,yy,4.1,.73)
   box(x,cy,5.12,3.54,37,.36,'rosewood')
   linked_roof(x,cy,5.48,38.0,4.65,1.85,'NS',1.05)
 group('04 • West bus terminal')
 plan(-83,-86,.133,47,144,'paver')
 for x in [-100,-88,-76,-64]:plan(x,-90,.15,7.6,139.99,'track')
 for y in [-24,-142]:plan(-82,y,.155,43.6,8,'track')
 for i,x in enumerate([-88,-76,-64]):
  box(x-6,-84,.16,4.4,103,.23,'marble',False)
  plan(x-4.25,-84,.41,.4,102,'gold')
  for j,y in enumerate([-59,-99]):
   k=i*2+j
   for off in [-9,0,9]:
    timber_column(x-6.8,y+off,.39,4.6,.27,False)
    if not far:beam((x-6.8,y+off,3.43),(x-4.45,y+off,4.7),.24,.22,'rosewood')
   if near:
    box(x-7.1,y,.46,.21,17.7,2.55,'wine')
    for d in [-6,0,6]:sign(x-7.22,y+d,2.31,5.2,2.0,'screen',pi/2)
    box(x-6.4,y,.39,.75,12,.52,'rosewood')
    for a in [-12,12]:plan(x,y+a,.17,5,.22,'ivory')
    plan(x-2.44,y,.17,.22,24,'gold')
   box(x-6,y,4.67,5.15,25,.38,'rosewood')
   linked_roof(x-6,y,5.0,25.4,6.0,2.15,'NS',1.18)
   if not far:
    festive_logo(x-6,y-13.02,4.62,3.6,1.85,'bay'+str(k+1))
    for off in [-8,8]:lantern(x-6,y+off,3.9,.72)
    plan(x,y-16,.172,4.5,3.15,'bay'+str(k+1))
 if not far:
  for x in [-100,-88,-76,-64]:
   for y in [-123,-80,-41]:
    sg=1 if x==-100 else -1
    plan(x,y,.171,.32,4.2,'ivory')
    for u in [-1,1]:line((x,y+sg*2.12),(x+u*1.52,y+sg*.4),.3,.172,'ivory')
 group('04 • West bus terminal')
 # Low palace gate entrance at the original terminal footprint.
 box(-82,-7,.14,49,9,.64,'marble')
 box(-82,-4.15,.78,49,3.4,4.12,'wine')
 for i in range(11):
  u=-105+i*4.6
  timber_column(u,-11.1,.78,4.6,.42,False)
  if near and i%2==0:lantern(u-1.45,-11.6,3.7,.92)
 box(-82,-7,5.21,51,11.2,.55,'rosewood')
 linked_roof(-82,-7,5.76,52,13.5,3.35,'EW',1.9)
 festive_logo(-82,-13.65,5.45,16,2.18,'bus')
 if not far:
  for x in [-95,-70]:
   festival_post(x,-14,7.5,True)
   festive_logo(x,-14.9,6.35,6.5,2.6,'festival')

def metro():
 from architecture import linked_roof,pagoda_storey,lantern,timber_column,cloud
 group('05 • Metro entries')
 x=111;y=-82
 plan(x,y,.131,94,136,'stone')
 if not far:
  for k in [90,132]:plan(k,y,.142,4,132,'paver')
  for k in [-50,-114]:plan(x,k,.143,94,4,'paver')
  for k in [20,22.3,25.5]:
   arc(x,y,.151,k,k+.55,'gold' if k==22.3 else 'rosewood',48)
  for j in range(4):
   a=j*pi/2+pi/4
   line((x+18*cos(a),y+18*sin(a)),(x+42*cos(a),y+42*sin(a)),.78,.163,'gold')
  for sg in (-1,1):
   for j in [-138,-35]:
    for dx in [-10,10]:
     box(x+sg*21+dx,j,.15,10,9,.45,'marble',False);plan(x+sg*21+dx,j,.61,9.5,8.5,'grass')
   for j in [-128,-102,-82,-62,-40,-23]:
    festival_post(x+sg*43,j,6.6)
 # A grand octagonal Chinese metro lantern pavilion replaces the blue drum.
 n=[32,16,12][lod]
 cone(x,y,.16,16,16,.51,'marble',n)
 cone(x,y,.67,13.4,13.4,.42,'cut',n)
 pagoda_storey(x,y,1.09,12.5,6.25,4.35,2.2)
 box(x,y,11.81,6.7,4.7,.48,'marble')
 # Recognisable gold M marker above the tiled station pavilion.
 box(x,y,12.29,7.1,1.1,6.7,'rosewood')
 for sg in [-1,1]:sign(x,y+sg*.57,15.6,6.65,6.4,'metro',pi if sg>0 else 0)
 festive_logo(x,y-13.12,4.85,11.2,2.56,'sub')
 if not far:
  for j in range(8):
   a=j*tau/8
   lantern(x+14.2*cos(a),y+14.2*sin(a),5.6,1.12)
  for sg in [-1,1]:festive_logo(x+sg*7.6,y-12.8,3.1,1.35,1.35,'fu')
 for i,(u,v) in enumerate([(90,-114),(132,-114),(90,-50),(132,-50)]):
  box(u,v,.19,11,18,1.05,'marble')
  # Steps and the entry footprint remain in their prior aligned positions.
  box(u,v+5.5,1.24,10.6,5.7,3.72,'wine')
  for sg in [-1,1]:
   box(u+sg*5.12,v+.4,1.24,.32,16.5,3.72,'rosewood')
   for yy in [v-8.1,v-.7,v+8.15]:timber_column(u+sg*5.02,yy,1.24,4.12,.35,False)
   if not far:
    box(u+sg*4.2,v-10,.15,.53,5.3,1.56,'marble',False)
    lantern(u+sg*4.15,v-8.7,4.48,.78)
  box(u,v,5.36,11.85,18.7,.47,'rosewood')
  # Four identifiable roof silhouettes around the central octagon.
  if i==0:
   linked_roof(u,v,5.83,20,14,3.38,'NS',1.88)
  elif i==1:
   linked_roof(u,v,5.83,21,15,2.8,'NS',1.42)
   box(u,v,8.18,7,11,1.85,'teal')
   linked_roof(u,v,10,14,10,3.2,'NS',1.3)
  elif i==2:
   linked_roof(u,v,5.83,19,19.6,4.5,'EW',2.1)
   if not far:linked_roof(u,v-9.6,5.95,12,6,2.0,'EW',1.2)
  else:
   cone(u,v,5.83,11.9,6.5,1.7,'tiles',8)
   cone(u,v,7.53,6.5,1,4.3,'tiles',8)
   cone(u,v,11.83,1,.18,2.2,'gold',8)
   for j in range(8):
    a=j*pi/4
    beam((u+11.9*cos(a),v+11.9*sin(a),5.88),(u+6.5*cos(a),v+6.5*sin(a),7.59),.22,.24,'gold')
    beam((u+6.5*cos(a),v+6.5*sin(a),7.59),(u+cos(a),v+sin(a),11.88),.22,.24,'gold')
  if not far:
   for side in [-1,1]:box(u+side*5.14,v-8.21,1.24,.68,.64,4.54,('lacquer','teal','ivory','gold')[i])
   box(u+(16 if u>111 else -16),v,.14,6.2,36,.035,'grass',False)
  if not far:
   for j in range(6):box(u,v-12.42+j*.64,.17,7.9,.65,.18*(j+1),'paver',False)
   festive_logo(u-1,v-9.70,5.25,7,1.85,'sub')
   festive_logo(u+3.9,v-9.76,5.25,1.73,1.74,'m'+str(i))
   festival_post(u+7.3,v-10,5.45,False)
   festive_logo(u+7.3,v-10,4.75,3.48,3.4,'metro')
   box(u,v+3.0,1.24,8.0,.32,3.36,'rosewood')
   sign(u,v+2.79,3.13,7,2.3,'screen')
   if near:
    festive_logo(u-4.05,v-8.72,2.85,1.04,1.22,'fu')
    festive_logo(u+4.05,v-8.72,2.85,1.04,1.22,'spring')
   bench(u+8,v)
 for u in [90,132]:
  for v in [-50,-114]:
   group('B1 • Metro lifts upper')
   lift(u,v,-11.13,.18,'sub')
   group('B2 • Metro lifts lower')
   lift(u,v,-23.13,-11.13,'sub')

def lift(x,y,z,k,mat):
 h=k-z
 box(x,y,z,4.25,4.25,h,'window')
 if near:
  for i in [-1,1]:
   for j in [-1,1]:box(x+i*2.14,y+j*2.14,z,.38,.38,h,'pearl')
  for s in [-1,1]:
   box(x,y+s*2.142,z,2.5,.11,3,'navy')
   box(x,y+s*2.16,z,2.26,.14,2.7,'steel')
  box(x,y,z+3,4.64,4.64,.55,'blue')
  sign(x,y-2.34,z+3.29,2.45,.52,mat)
  for j in range(4,int(h),3):box(x,y,z+j,4.42,4.42,.15,'signal')
def corridor(kind,c):
 # Local longitudinal coordinate along X, or along Y with right-handed rotation
 vertical=kind in ['L3','B2']
 z={'L2':12,'L3':24,'L1':0,'B1':-12,'B2':-24}[kind]
 under=z<0; elevated=z>=12
 mid,leng={'L2':(0,192),'L3':(64,176),'L1':(0,112),'B1':(92,128),'B2':(-80,144)}[kind]
 a=mid-leng/2;b=mid+leng/2
 title={'L2':'rail2','L3':'rail3','L1':'tram','B1':'sub','B2':'sub'}[kind]
 def pt(u,v,h=0):return (c-v,u,h+z) if vertical else (u,c+v,h+z)
 def block(u,v,h,L,W,H,m,base=True):box(*pt(u,v,h),W if vertical else L,L if vertical else W,H,m,base)
 def paint(u,v,h,L,W,m):plan(*pt(u,v,h),W if vertical else L,L if vertical else W,m)
 def strut(p,q,w,d,m):beam(pt(*p),pt(*q),w,d,m)
 def board(u,v,h,w,d,mat):sign(*pt(u,v,h),w,d,mat,pi*.5 if vertical else 0)
 basegroup=kind+' • '+('Underground' if under else 'Structure')
 group(basegroup)
 if elevated:
  block(0,0,-1.8,(608 if vertical else 400),18,.98,'ice')
  block(0,0,-.82,(608 if vertical else 400),17.6,.59,'track')
  for s in [-1,1]:
   block(0,s*8.95,-1.25,(608 if vertical else 400),.54,1.65,'gun')
   block(0,s*8.95,.4,(608 if vertical else 400),.61,.23,'gold')
   if not far:block(0,s*9.23,-.48,(608 if vertical else 400),.09,.17,'cyber')
  # Crossings supported by vertical interchange cores, no piers through service tracks
  for u in ([-148,-122,-94,-66,-38,-10,20,50,81,112,140] if vertical else [-148,-120,-92,-68,-46,-23,0,23,46,68,92,120,148]):
   core=u in (50,81,112) if vertical else abs(u)==46
   if not core:
    block(u,0,.1-z,2.1,3.6,z-1.9,'marble',False)
    if near:
     block(u,0,.1-z,3.5,5,.74,'pearl',False)
     for side in [-1,1]:
      strut((u,side*1,-6.25),(u,side*7.78,-1.98),1.82,1.12,'pearl')
      block(u,side*1.82,.83-z,.66,.12,z-5.9,'teal')
   block(u,0,-2.61,2.5,16,.83,'ice')
 if under:
  block(0,0,-1.18,(608 if vertical else 400),19,.93,'track')
  for s in [-1,1]:
   block(0,s*9.28,-.26,(608 if vertical else 400),.4,3.8,'rosewood')
   block(0,s*9.25,3.54,(608 if vertical else 400),.48,.32,'goldtip')
  block(mid,0,-.25,leng,8.5,1.12,'marble')
 if kind=='L1':
  paint(0,0,.006,400,17,'paver')
  block(mid,0,0,leng,8.45,.33,'pearl')
 if elevated:block(mid,0,-.23,leng,8.46,1.10,'pearl')
 h=.33 if kind=='L1' else .87
 if not far:
  for s in [-1,1]:
   paint(mid,3.8*s,h+.017,leng,.38,'line')
   paint(mid,3.38*s,h+.019,leng,.13,'sea')
 if under:
  for u in np.arange(a+10,b-5,20):
   block(float(u),0,1,.34,.4,3,'marble')
   block(float(u),0,3.47,5,.2,1,'rosewood')
   board(float(u),-.121,3.98,4.85,.95,'sub')
 # Rails, sleeper strips and conductors are visual guides. They are never baked into the game shell.
 group(kind+' • Guide rails')
 for s in [-1,1]:
  v=s*6
  block(0,v,-.21,(608 if vertical else 400),2.99,.10,'track')
  if near:
   for u in range(-199,200,2):block(u,v,-.11,.31,2.86,.10,'steel',False)
  for r in [-.75,.75]:block(0,v+r,-.01,(608 if vertical else 400),.153,.16,'rail')
  if not under:
   block(0,v,5.27,(608 if vertical else 400),.071,.08,'navy')
   for u in range(-199,200,24):
    # clear overhead bridges
    block(u,s*8.28,.04,.18,.18,5.86,'steel')
    strut((u,s*8.28,5.72),(u,s*5.58,5.44),.14,.16,'steel')
def walks():
 from architecture import linked_roof,lantern,timber_column
 group('07 • Covered transfers')
 for side in [-1,1]:
  west=side==-1
  stop=59 if west else 115
  span=stop-31
  x=side*(31+span/2)
  plan(x,-16,.18,span,7.25,'pearl')
  box(x,-16,4.67,span,7,.55,'rosewood',False)
  linked_roof(x,-16,5.22,span+.3,8.4,2.58,'EW',1.1)
  if near:
   for u in range(33,stop,8):
    for i in [-1,1]:timber_column(u*side,-16+3*i,.14,4.56,.28,False)
    if u%2:lantern(u*side,-16-2.6,3.6,.68)
    plan(u*side,-16,5.05,.25,6.55,'gold')
   plan(x,-16,.192,span,.3,'line')
   festive_logo(37*side,-20.1,4.61,6.4,1.76,'bus' if west else 'sub')
 if not far:
  # Crosswalks connect bus waiting islands with the transfer concourse
  for i in range(19):plan(-102+i*2.16,-28,.19,1.14,3.65,'pearl')
  for u in [-94,-82,-70]:
   plan(u,-32,.21,3.4,9.5,'ice')
  plan(-108,-16,.163,99,5.34,'pearl')
  plan(111,-40,.17,6.5,47,'pearl')
  plan(111,-40,.18,.48,47,'aqua')
  for y in [-27,-36,-45,-54]:
   box(111,y,4.68,6.9,8.96,.58,'rosewood')
   linked_roof(111,y,5.26,10,8.25,2.3,'NS',1.2)
   for s in [-1,1]:timber_column(111+s*3,y,.2,4.5,.31,False)
   if near:lantern(111-2.7,y,3.7,.73)

# All new dimensions use metres in Blender (positive Y points toward the platforms).
RAIL=(202,228,254,280)
def transform(names,scale,delta):
 for name in names:
  m=meshes[name]
  m.v=(np.array(m.v)*scale+delta).tolist()

def panel(a,b,c,d):
 # The packed Blender model uses translucent panes. The single-surface shell
 # uses narrow glints with open space between the mullions.
 global G
 old=G
 group('Crystal • Glass sheets')
 quad(a,b,c,d,'pane1')
 G=old
 def mix(p,q,t):return tuple(x+(y-x)*t for x,y in zip(p,q))
 if not far:
  quad(a,b,mix(b,c,.065),mix(a,d,.065),'pane2')
  if near:quad(mix(a,d,.72),mix(b,c,.57),mix(b,c,.59),mix(a,d,.74),'glint')
 # Sample the tinted pane by coverage for the opaque game surface. Do not
 # stack this layer over actual glass in the editable scene.
 group('Coverage • tinted glazing')
 count=[24,8,3][lod]
 for i in range(count):
  t=(i+.15)/count
  u=t+.135/count
  quad(mix(a,d,t),mix(b,c,t),mix(b,c,u),mix(a,d,u),'pane1')
 G=old

def vault(y0,y1,width,eave,rise,count,label):
 group(label)
 n=[32,24,16][lod]
 def pt(i,y):
  u=2*i/n-1
  return (width*u/2,y,eave+rise*(1-u*u)+2.7*u**12)
 for j in range(count+1):
  y=y0+(y1-y0)*j/count
  for i in range(n):
   a,b=pt(i,y),pt(i+1,y)
   beam(a,b,.94 if j%3==0 else .46,.92,'gold' if j in (0,count) else 'chrome')
   if j<count:
    yy=y0+(y1-y0)*(j+1)/count
    panel(a,b,pt(i+1,yy),pt(i,yy))
    if near and j%3==0:beam(a,pt(i+1,yy),.14,.15,'ice')
  if j%2==0:
   for s in [-1,1]:
    if width==372 and j==8:continue
    x=s*(width/2-3)
    box(x,y,.1,2.4,2.4,eave-6,'marble')
    for q in [-1,1]:beam((x,y,eave-14),(x+3*s,y+q*4,eave+2.7),1.5,1.42,'goldtip')
    if not far:box(x,y-1.23,1,.43,.14,eave-9,'teal')
 for i in range(n+1):
  beam(pt(i,y0),pt(i,y1),.43,.44,'ice' if i%4 else 'goldtip')
 for i in [0,n]:
  a=pt(i,y0);b=pt(i,y1);beam(a,b,2.2,2.25,'gold')
  beam((a[0],y0,a[2]-1.2),(b[0],y1,b[2]-1.2),.84,.41,'cyber')

def glasswalk(x,a,b,z=23):
 group('25 • Crystal bridge frames')
 w=9
 box(x,(a+b)/2,z-1.06,w,b-a,1.06,'marble')
 for s in (-1,1):
  u=x+s*w/2
  for h,m in ((-.4,'gold'),(5.5,'chrome'),(5.81,'cyber')):
   beam((u,a,z+h),(u,b,z+h),.25,.25,m)
  for y in np.arange(a,b,8):
   Y=min(y+8,b)
   opening=any(y<Y0+3 and Y>Y0-3 for Y0 in [-106,-62,-34,16,28,*RAIL])
   if opening:
    panel((u,y,z+5.5),(u,Y,z+5.5),(x,Y,z+6.42),(x,y,z+6.42))
    continue
   box(u,y,z,.22,.22,5.67,'chrome')
   panel((u,y,z),(u,Y,z),(u,Y,z+5.4),(u,y,z+5.4))
   panel((u,y,z+5.5),(u,Y,z+5.5),(x,Y,z+6.42),(x,y,z+6.42))
   beam((u,y,z+5.5),(x,y,z+6.42),.22,.23,'ice')
 for y in [-105,-86,-37,-6,24,54,84,114,144,175,189,215,241,267]:
  for s in [-1,1]:
   box(x+s*3.68,y,.1,.95,1.24,z-1.15,'marble')
   beam((x+s*3.68,y,z-6),(x+s*3.68,y+4,z-1),.55,.64,'gold')

def escalator(a,b):
 group('26 • Escalators')
 p=np.array(a);q=np.array(b);v=q-p
 L=np.linalg.norm(v[:2]);u=v[:2]/L;w=np.array([-u[1],u[0],0])
 def at(t,s=0,h=0):return tuple(p+v*t+w*s+[0,0,h])
 for side in [-1,1]:
  f=side*1.24
  beam(at(0,f,-.06),at(1,f,-.18),2.38,.23,'steel')
  if not far:
   N=int(L/(.42 if near else 1.2))
   for i in range(N):
    k=(i+.5)/N
    # Only the tread, riser and nosing are visible over the solid stringer.
    def step(t,h):return [at(t,f+j,h) for j in (-1,1)]
    a0=i/N;a1=(i+1)/N;rise=v[2]/N
    L0,R0=step(a0,.07);L1,R1=step(a1,.07-rise)
    quad(L0,L1,R1,R0,'gun')
    L2,R2=step(a1,.07)
    quad(L1,R1,R2,L2,'goldtip' if near else 'steel')
  for s in (-1,1):
   r=f+s*1.1
   beam(at(0,r,1.03),at(1,r,1.03),.17,.19,'navy')
   beam(at(0,r,.24),at(1,r,.24),.18,.18,'cyber')
   panel(at(0,r),at(1,r),at(1,r,1),at(0,r,1))
 for P in (p,q):box(P[0],P[1],P[2]-.14,4.9,4.9,.14,'steel')

def gallery(x,y,length,axis):
 from architecture import linked_roof
 group('22 • Vermilion garden cloisters')
 ns=axis=='NS'
 box(x,y,.11,7 if ns else length,length if ns else 7,.16,'ivory',False)
 linked_roof(x,y,5.4,length+1,9,2.6,axis,1.55)
 for s in [-1,1]:
  for u in np.linspace(-length/2+1,length/2-1,int(length/10)+1):
   X=x+(3*s if ns else u);Y=y+(u if ns else 3*s)
   box(X,Y,.26,.42,.42,5.25,'lacquer')
   if near:
    box(X,Y,4.3,.82,.82,.42,'gold')
    box(X,Y,.29,.67,.67,.7,'marble')

def garden():
 group('21 • Moon garden')
 plan(0,102,.116,360,158,'walk')
 for s in [-1,1]:
  for x,w in [(28,30),(102,72)]:
   for y in (66,140):
    box(x*s,y,.133,w,52,.27,'marble',False)
    plan(x*s,y,.41,w-1,51,'grass')
    # Keep the existing lawn as a base. Native surfaces and props dress it in-game.
  for y in [61,144]:
   x=s*28
   arc(x,y,.44,0,11,'pearl',36)
   arc(x,y,.46,0,9.7,'jade',36)
   cone(x,y,.49,5,3.6,.86,'cut',16)
   cone(x,y,1.35,3,0,5.7,'marble',8)
  gallery(156*s,102,152,'NS')
  gallery(s*121,1,54,'NS')
  gallery(s*121,-90,32,'NS')
  gallery(s*121,-37,26,'NS')
  gallery(s*87,-107,64,'EW')
 for y in [28,103,178]:gallery(0,y,312,'EW')
 gallery(0,103,150,'NS')
 group('23 • Garden promenades')
 for x in [-62,62]:
  plan(x,103,.19,5.6,150,'paver')



def palace_stair():
 group('30 • Palace garden staircase')
 # Two separate stairs share a central landing above the rear entrance.
 box(0,11,42.41,3,16,.8,'marble')
 for s in (-1,1):
  def landing(x,y,z,w,d):
   box(s*x,y,z-.68,w,d,.68,'marble')
   box(s*x,y,z-.71,w+.08,d+.08,.16,'gold')
  landing(45,5.5,63.42,6,7)
  landing(45,11,23,6,16)
  landing(51,16,23,6,6)
  landing(15,11,11.635,6,16)
  box(s*45,19.5,.12,6,13,.15,'marble')
  for x,y,z in [(47,2,62.74),(47.4,18.65,22.32),(13,11,10.955)]:
   box(s*x,y,.1,1.45,1.45,z-.1,'lacquer')
   box(s*x,y,z-1.25,2.6,2.6,1.25,'gold')
   box(s*x,y,.12,2.4,2.4,1.26,'marble')
  def flight(start,end,y,top,base):
   a=s*start;b=s*end
   # Taper the final soffit into the garden landing without going below grade.
   ends=sorted([(a,top),(b,base)])
   def edge(x,z,side,lower):return (x,y+3*side,max(.1,z-(.94 if lower else .025)))
   cross=[[edge(x,z,d,l) for d,l in [(-1,1),(1,1),(1,0),(-1,0)]] for x,z in ends]
   p,q=cross
   face(p[::-1],'ivory');face(q,'ivory')
   for i in range(4):quad(p[i-1],p[i],q[i],q[i-1],'ivory')
   if far:return
   n=round((top-base)/(.173 if near else .52))
   def step(i,dy,j):return (a+(b-a)*i/n,y+dy,top+(base-top)*j/n)
   for i in range(n):
    u,v=sorted([step(i,-3,i)[0],step(i+1,-3,i)[0]])
    plan((u+v)/2,y,step(i,0,i)[2],v-u,6,'ivory')
    q=[step(i+1,-3,i+1),step(i+1,3,i+1),step(i+1,3,i),step(i+1,-3,i)]
    face(q if b>a else q[::-1],'cut')
   for dy in [-2.94,2.94]:
    for h,m,width in [(.13,'rosewood',.36),(1.25,'gold',.2),(.76,'lacquer',.13)]:
     beam((a,y+dy,top+h),(b,y+dy,base+h),width,width,m)
    for t in np.linspace(0,1,round(abs(b-a)/2)+1):
     box(a+(b-a)*t,y+dy,top+(base-top)*t,.17,.17,1.25,'lacquer')
  flight(42,1.5,6,63.42,43.21)
  flight(1.5,42,16,43.21,23)
  flight(42,18,6,23,11.635)
  flight(18,42,16,11.635,.27)
  if not far:
   for x,y,z in [(45,9,63.42),(45,3,23),(45,19,23),(15,3,11.635),(15,19,11.635)]:
    for h,m in [(.6,'lacquer'),(1.25,'gold')]:box(x*s,y,z+h,6,.2,.17,m)
    for dx in [-2.9,0,2.9]:box(x*s+dx,y,z,.2,.2,1.3,'lacquer')
   for x,z,y0,y1 in [(48,63.42,2,9),(48,23,3,13),(12,11.635,3,19)]:
    for dz,m in [(.68,'lacquer'),(1.25,'gold')]:
     beam((x*s,y0,z+dz),(x*s,y1,z+dz),.21,.2,m)
    for y in np.linspace(y0,y1,6):box(x*s,y,z,.24,.24,1.28,'lacquer')
 for y in [3,19]:
  box(0,y,43.21,3,.22,1.22,'rosewood')
  box(0,y,44.43,3,.3,.14,'gold')
 for y in (6,16):box(0,y,.12,1.34,1.34,42.29,'marble')

# Intervals follow the parking gates, bus lanes, main doors, metro approaches,
# tram and rail portals. They are measured in the Blender plan, in metres.
def precinct():
 group('31 • Carved stone and iron boundary')
 def section(lo,hi,fixed,ns):
  def pt(a,b,z):return (fixed-b,a,z) if ns else (a,fixed+b,z)
  def block(x,y,z,w,d,h,m):box(*pt(x,y,z),d if ns else w,w if ns else d,h,m,False)
  n=round((hi-lo)/12) or 1
  span=(hi-lo)/n
  block((lo+hi)/2,0,.1,hi-lo,.84,.66,'cut')
  if far:
   block((lo+hi)/2,0,.76,hi-lo,.4,1.77,'steel')
   return
  for z,h,w,m in [(.76,.18,1,'marble'),(1.1,.12,.15,'gun'),(2.7,.14,.16,'gun'),(2.86,.09,.18,'bronze')]:
   block((lo+hi)/2,0,z,hi-lo,w,h,m)
  for j in range(n+1):
   u=lo+j*span
   block(u,0,.1,1.28,1.27,3.25,'ivory')
   block(u,0,3.35,1.64,1.62,.28,'cut')
   if near:
    block(u,0,.12,1.56,1.53,.85,'marble')
    block(u,0,3.63,1.23,1.21,.18,'gold')
    cone(*pt(u,0,3.81),.58,.15,.54,'marble',6)
   if j==n:continue
   c=u+span/2
   block(c,0,.94,span*.35,.62,2.12,'marble')
   block(c,0,3.06,span*.35+.34,.96,.24,'cut')
   for side in [-1,1]:
    # Raised double lozenge and central bronze boss on both faces.
    for size,m,d in [(1,'cut',.325),(.77,'ivory',.41),(.31,'bronze',.53)]:
     if not near and size!=1:continue
     rim=[pt(c+dx*size,d*side,2+dz*size) for dx,dz in [(-span*.143,0),(0,-.91),(span*.143,0),(0,.91)]]
     face(rim if side<0 else rim[::-1],m)
     if near and size==1:
      for h in range(4):face([rim[h-1],rim[h],pt(c,.59*side,2)] if side<0 else [rim[h],rim[h-1],pt(c,.59*side,2)],'cut')
    if near:
     # Faceted carved centre and a gold pin.
     block(c,side*.545,1.83,.32,.19,.34,'gold')
     # Recessed stepped scrolls flank the carved centre.
     for k in [-1,1]:
      x=c+k*span*.143
      block(x,side*.336,2.55,.052*span,.065,.08,'bronze')
      block(x+k*.023*span,side*.336,2.05,.08,.065,.51,'bronze')
      block(x+k*.013*span,side*.336,2.05,.024*span,.065,.08,'bronze')
      block(x,side*.336,1.42,.052*span,.065,.08,'bronze')
      block(x+k*.023*span,side*.336,1.5,.08,.065,.28,'bronze')
    for t in np.linspace(.205*span,.5*span-.95,7 if near else 4):
     a=c+side*t
     q=[pt(a+dx,0,z) for dx,z in [(-.062,.94),(.062,.94),(.062,3.09),(-.062,3.09)]]
     face(q,'gun');face(q[::-1],'gun')
     if near:
      q=[pt(a-.13,0,3.04),pt(a+.13,0,3.04),pt(a,0,3.33)]
      face(q,'bronze');face(q[::-1],'bronze')
 for s in [-1,1]:
  for lo,hi in [(-302,-74),(-50,21),(35,96),(110,171),(185,190),(292,302)]:
   section(lo,hi,198*s,True)
 for lo,hi in [(-198,-155),(-113,-106),(-58,-18),(18,82),(98,124),(140,198)]:
  section(lo,hi,-302,False)
 for lo,hi in [(-198,-10),(10,198)]:section(lo,hi,302,False)
 group('32 • Stone flower baskets')
 for s in [-1,1]:
  for x,y in [(s*165,v) for v in (38,54,70,86,118,134,150,166)]+[(s*v,19) for v in (74,96,138,154)]+[(s*v,185) for v in (20,39,75,94,114,134,154)]:
   cone(x,y,.13,1.38,1.94,.79,'cut',8)
   if not far:
    cone(x,y,.92,2,2,.17,'ivory',8)
    cone(x,y,1.09,1.8,1.8,.03,'hedge',8)
    if near:cone(x,y,.38,1.62,1.68,.09,'bronze',8)

def build(level):
 global meshes,lod,near,far
 import architecture as A
 lod=level;near=lod==0;far=lod==2;meshes=defaultdict(Mesh)
 girl();plaza();carpark();metro();walks()
 for c in [-114,-50]:corridor('B1',c)
 for c in [90,132]:corridor('B2',c)
 transform(list(meshes),[1,1,1],[0,-144,0])
 for name in list(meshes):
  if name.startswith('B2') and 'Guide rails' in name:transform([name],[1,1,1],[0,144,0])
 A.palace();A.polish()
 transform([n for n in meshes if n[:2] in ['10','11','12','13','14','15','16']],[1.165,1.1,1.4],[0,-144,0])
 group('20 • Clock portal')
 A.imperial_clock()
 transform(['20 • Clock portal'],[1.12,1.12,1.12],[0,-125,27])
 for s in [-1,1]:
  box(s*32,-159,.13,3.4,4.3,104,'marble')
  box(s*32,-161.2,.17,1.14,.32,104,'gold')
  for x in [19,81,120,154]:
   for y in [-51,-24,-7]:
    box(x*s,y,.12,3.9,4.4,63.33,'marble')
    box(x*s,y,56.4,6,6,6.8,'gold')
 # Rear arcade joins six elevated courts. Keep mass over the tracks clear.
 box(0,-15,62.7,321,34,.72,'cut')
 vault(-166,34,372,106,48,16,'17 • Jade vault ribs')
 vault(189,293,334,31,22,8,'18 • Rail canopy ribs')
 corridor('L1',-62)
 for y in RAIL:corridor('L2',y)
 garden();palace_stair();precinct()
 for s in [-1,1]:
  glasswalk(54*s,-106,284)
  escalator((54*s,-152,.18),(54*s,-106,23))
  escalator((4*s,-62,.33),(49.5*s,-62,23))
  escalator((62*s,74,.24),(62*s,28,23))
  box(60*s,26,22.4,10,5,.6,'marble')
  for y in RAIL:escalator((28*s,y,12.87),(49.5*s,y,23))
  escalator((66*s,-106,23),(63*s,-62,43.7))
  escalator((63*s,-62,43.7),(66*s,-106,64.57))
  group('29 • Gallery transfer towers')
  box(66*s,-70,63.99,6,72,.58,'marble')
  for u in (-1,1):
   beam((66*s+u*3,-106,65.6),(66*s+u*3,-34,65.6),.25,.25,'gold')
   panel((66*s+u*3,-106,64.57),(66*s+u*3,-34,64.57),(66*s+u*3,-34,69),(66*s+u*3,-106,69))
  panel((66*s-3,-106,69),(66*s+3,-106,69),(66*s+3,-34,69),(66*s-3,-34,69))
  for y in [-106,-34]:
   box(66*s,y,.14,6,7,64.9,'teal')
   for z in [23,64]:
    box(60*s,y,z-.53,15,6,.53,'marble')
   box(66*s,y,64,65,6,.57,'marble')
   for side in [-1,1]:beam((34*s,y+3*side,65.6),(98*s,y+3*side,65.6),.22,.28,'gold')
   for u in [-1,1]:box(66*s+u*2.8,y-3.55,.18,.3,.36,64.9,'gold')
 meshes.pop('L2 • Train projections',None)
 return dict(meshes)
def shell(name):
 return not name.startswith(('B','Crystal')) and 'Guide rails' not in name
