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
 # The mitten fronts are at Y=-3.7, while the scarf reaches Y=-8.
 # Bend the scroll ends back to the palms, keeping the crossbar clear of the body.
 from architecture import rod
 n=[12,8,6][lod]
 grip_y=-3.70 if not far else -3.40
 bar_y=-9.25
 bar_z=18.7
 rod([(-5.8,bar_y,bar_z),(5.8,bar_y,bar_z)],.43,'lacquer',n)
 for side in (-1,1):
  elbow=side*(8.0 if side<0 else 8.65)
  end=elbow+side*3.0
  rod([(side*5.6,bar_y,bar_z),(side*6.9,bar_y+.48,bar_z),
       (elbow,grip_y-.35,bar_z),(elbow+side*.35,grip_y,bar_z),
       (end,grip_y,bar_z)],.39,'lacquer',n)
  for x,y,width,r in [(side*5.5,bar_y,.38,.52),(elbow+side*.3,grip_y,.32,.49),(end,grip_y,.65,.63)]:
   rod([(x-width/2,y,bar_z),(x+width/2,y,bar_z)],r,'goldtip',n)
  # Stepped end cap, closed on the outside.
  cap=end+side*.53
  rod([(end,grip_y,bar_z),(cap,grip_y,bar_z)],.42,'teal',n)
  for i in range(n):
   def rim(j):return (cap,grip_y+.42*cos(j*tau/n),bar_z+side*.42*sin(j*tau/n))
   face([(cap,grip_y,bar_z),rim(i),rim(i+1)],'gold')
 cx,cy,cz=0,-10.3,17.6
 D=5.55; thick=.52; tilt=.045
 def dpt(dx,dz,dy=0):return (cx+dx,cy+dy-dz*tilt,cz+dz)
 def diamond_plate(rad,dy0,dy1,mat):
  f=[dpt(0,rad,dy0),dpt(rad,0,dy0),dpt(0,-rad,dy0),dpt(-rad,0,dy0)]
  b=[dpt(0,rad,dy1),dpt(rad,0,dy1),dpt(0,-rad,dy1),dpt(-rad,0,dy1)]
  face(f[::-1],mat);face(b,mat)
  for i in range(4):quad(f[i-1],f[i],b[i],b[i-1],mat)
 diamond_plate(D,-thick*.5,thick*.5,'goldtip')
 diamond_plate(D*.91,-thick*.66,thick*.66,'lacquer')
 diamond_plate(D*.83,-thick*.76,thick*.76,'wine')
 # Upright square 'fu' calligraphy inset on both front & back of the diamond plaque.
 s=D*.485
 for side in (-1,1):
  dy=side*(thick*.84)
  p0=dpt(-s,-s,dy);p1=dpt(s,-s,dy);p2=dpt(s,s,dy);p3=dpt(-s,s,dy)
  quad(p0,p1,p2,p3,'fu') if side<0 else quad(p1,p0,p3,p2,'fu')
 # Twin gold clasps bridge the gap from the bar to the upper edges.
 for side in (-1,1):
  x=side*4.1
  beam((x,bar_y,bar_z),dpt(x,bar_z-cz,-.28),.43,.58,'goldtip')
 if not far:
  tip=dpt(0,-D,0)
  cone(tip[0],tip[1],tip[2]-.75,.42,.24,.82,'goldtip',8)
  for sx in (-1,1):
   tx=tip[0]+sx*.55;ty=tip[1]-.05
   beam(tip,(tx,ty,tip[2]-1.4),.22,.22,'gold')
   cone(tx,ty,tip[2]-3.2,.46,.16,1.85,'silk',8)
   cone(tx,ty,tip[2]-1.55,.32,.32,.30,'goldtip',8)
def plaza():
 group('00 • Concourse ground')
 # Ground level and the forecourt
 # Leave ground-level tram (Y in [-72,-52]) and L1 bus transitway (Y in [180,196]) beds exposed.
 for lo,hi in [(-160,72),(92,324),(340,448)]:box(0,(lo+hi)/2,0,400,hi-lo,.10,'stone',False)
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
 # Twin symmetric ceremonial entrance paifangs in symmetric_wings() frame the forecourt; keep drive aisles unobstructed.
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
  plan(x,-85,.17,.72,102,'rosewood')
  plan(x+.42,-85,.175,.22,102,'gold')
  for cy in [-118,-86,-54]:
   for yy in [cy-14,cy,cy+14]:
    timber_column(x,yy,.16,5.0,.23,False)
    if near:lantern(x,yy,4.1,.73)
   box(x,cy,5.12,3.54,30,.36,'rosewood')
   linked_roof(x,cy,5.48,31.0,4.65,1.85,'NS',1.05)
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
 # Low palace gate entrance strictly clear of X=-60 west forecourt escalator and 07 transfer roof.
 box(-86,-7,.14,42,9,.64,'marble')
 box(-86,-4.15,.78,42,3.4,4.12,'wine')
 for i in range(9):
  u=-105+i*4.75
  timber_column(u,-11.1,.78,4.6,.42,False)
  if near and i%2==0:lantern(u-1.2,-11.6,3.7,.92)
 box(-86,-7,5.21,44,11.2,.55,'rosewood')
 linked_roof(-86,-7,5.76,45,13.5,3.35,'EW',1.9)
 festive_logo(-86,-13.65,5.45,16,2.18,'bus')
 if not far:
  for x in [-97,-75]:
   festival_post(x,-14,7.5,True)
   festive_logo(x,-14.9,6.35,6.5,2.6,'festival')

def metro_tower(x,y):
 """Three octagonal galleries. Heights are absolute, before the plaza shift."""
 from architecture import oct_frustum,oct_ring,cloud_column,lantern,rod
 cone(x,y,.13,16,16,.16,'marble',[32,16,12][lod])
 oct_frustum(x,y,.29,15.6,15.3,.57,'cut')
 oct_frustum(x,y,.86,13.7,13.4,.54,'marble')
 for side in (-1,1):
  for j in range(6):
   d=side*(15.95-.58*j)
   h=.22*(j+1)
   box(x+d,y,.10,.62,6,h,'ivory',False)
   box(x,y+d,.10,6,.62,h,'ivory',False)

 def roof(eave,r,top,neck,curl):
  # Concave tiles wrap the next storey's supporting drum. Close the underside
  # all the way to the column ring, including the eight raised corners.
  U,V=[(6,4),(4,3),(2,2)][lod]
  for i in range(8):
   a=pi/8+i*pi/4;b=a+pi/4
   def point(t,q,dz=0):
    R=r+(neck-r)*q
    z=eave+(top-eave)*(.3*q+.7*q*q)+curl*abs(2*t-1)**3*(1-q)**2
    return (x+R*((1-t)*cos(a)+t*cos(b)),y+R*((1-t)*sin(a)+t*sin(b)),z+dz)
   for j in range(U):
    t=j/U;u=(j+1)/U
    for k in range(V):
     q=k/V;p=(k+1)/V
     quad(point(t,q),point(u,q),point(u,p),point(t,p),'tiles' if near else 'clay')
    quad(point(t,0,-.52),point(u,0,-.52),point(u,0),point(t,0),'goldtip')
    def soffit(t):
     px,py,_=point(t,0)
     return (x+(px-x)*.62,y+(py-y)*.62,eave-1)
    quad(point(u,0,-.52),point(t,0,-.52),soffit(t),soffit(u),'wine')
   if not far:
    ridge=[point(0,q/V,.08) for q in range(V+1)]
    tip=point(0,0,.08)
    ridge.insert(0,(tip[0]+.58*cos(a),tip[1]+.58*sin(a),tip[2]+.72))
    rod(ridge,.16,'goldtip',5,axis=(0,0,1))
  oct_frustum(x,y,top-.3,neck+.22,neck,.32,'gold')

 # Floor, column radius, column thickness, eave height/radius, next floor, roof neck.
 levels=[(1.4,11.4,.62,8.6,14.2,12.2,8.3),
         (12.2,8.8,.50,18.2,11.4,21.6,5.8),
         (21.6,6.2,.42,26.4,8.8,29.8,2.9)]
 for level,(floor,r,width,eave,outer,top,neck) in enumerate(levels):
  if level:
   oct_frustum(x,y,floor-.68,r+.65,r+1.5,.52,'cut')
   oct_frustum(x,y,floor-.16,r+1.5,r+1.5,.16,'ivory')
   if not far:
    rail=oct_ring(x,y,floor,r+1.15)
    for a,b in zip(rail,rail[1:]+rail[:1]):
     for h,mat in [(.22,'marble'),(1.05,'gold')]:
      beam((a[0],a[1],floor+h),(b[0],b[1],floor+h),.23,.19,mat)
     for k in range(3 if near else 1):
      box(a[0]+(b[0]-a[0])*k/3,a[1]+(b[1]-a[1])*k/3,floor,.23,.23,1.22,'ivory',False)
  h=eave-floor-1.2
  inner=r-1.65
  oct_frustum(x,y,floor,inner,inner,h,'teal' if level==2 else 'rosewood')
  oct_frustum(x,y,eave-1.2,r+.78,r+1,.56,'lacquer')
  oct_frustum(x,y,eave-.64,r+1,r+1.2,.24,'gold')
  for i,(u,v,_) in enumerate(oct_ring(x,y,floor,r)):
   cloud_column(u,v,floor,h,width,'teal' if level==2 else 'lacquer',level<2,'X',False)
   angle=i*pi/4
   # The sign normal points out of the flat octagon side.
   offset=inner*cos(pi/8)+.025
   sign(x+offset*sin(angle),y-offset*cos(angle),floor+h/2,inner*.67,h*.82,'screen',angle)
   if level<2 and not far:
    a=pi/8+angle
    lantern(x+(outer-.45)*cos(a),y+(outer-.45)*sin(a),eave-.48,.94)
  roof(eave,outer,top,neck,[1.26,1.14,.96][level])
 # The nameboard is attached to the south pair of columns.
 front=y-11.4*cos(pi/8)
 festive_logo(x,front-.64,6.08,10.5,2.08,'sub')
 if not far:
  for side in (-1,1):festive_logo(x+side*4.36,front-.64,3.55,1.25,1.25,'fu')
 # Four illuminated atlas signs and a stepped gilt finial.
 box(x,y,29.76,4.38,4.38,3.64,'rosewood')
 for j in range(4):
  a=j*pi/2
  sign(x+2.22*sin(a),y-2.22*cos(a),31.58,3.54,3.54,'metro',a)
 box(x,y,33.4,4.72,4.72,.26,'goldtip')
 for z,r,R,h,mat in [(33.66,2.32,1.04,.75,'teal'),(34.41,.86,1.06,.55,'gold'),
                     (34.96,1.06,.53,.62,'goldtip'),(35.58,.51,.13,1.22,'gold')]:
  cone(x,y,z,r,R,h,mat,8)


def metro():
 from architecture import linked_roof,lantern,timber_column,cloud,cloud_column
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
    festival_post(x+sg*40,j,6.6)
 metro_tower(x,y)

 # Four completely distinct standalone metro buildings, EACH with a real open portal doorway and visible sunken stairwell.
 for i,(u,v) in enumerate([(90,-114),(132,-114),(90,-50),(132,-50)]):
  # Open-front perimeter plinth leaving the central stairwell well unobstructed.
  for sg in (-1,1):
   box(u+sg*4.9,v,.16,2.8,19.2,.62,'marble',False)
   box(u+sg*3.9,v+1.5,.78,.42,15.5,1.05,'cut',False)
  box(u,v+8.6,.16,12.6,2.2,.62,'marble',False)
  # Recessed dark stairwell floor & descending entrance steps inside the open doorway.
  plan(u,v+1.2,.18,7.4,14.0,'obsidian')
  if not far:
   for step_i in range(7):
    sy=v-6.2+step_i*1.65
    sz=max(.19,.72-step_i*.085)
    box(u,sy,.18,6.8,1.55,sz-.17,'paver',False)
   for sg in (-1,1):
    beam((u+sg*3.1,v-6.8,1.45),(u+sg*3.1,v+4.5,.92),.16,.16,'gold')
  # Rear backdrop wall with transit info display (sized cleanly inside Building 2's curved barrel vault).
  box(u,v+8.4,.78,8.8 if i==1 else 10.6,.9,4.0 if i==1 else 4.6,'wine' if i!=1 else 'navy')
  if not far:sign(u,v+7.88,3.0 if i==1 else 3.2,6.8,2.0,'screen')

  if i==0:
   # Building 1: Vermilion Xieshan Moon-Gate Hall (朱红歇山月洞门楼) with true circular arch cutout.
   for sg in (-1,1):
    box(u+sg*5.3,v+1.0,.78,.85,15.2,4.85,'lacquer')
    cloud_column(u+sg*5.2,v-7.4,.78,5.1,.52,'lacquer',True,'X',False)
    # Front marble flank walls framing a true 6.3m circular moon-gate opening
    box(u+sg*4.6,v-7.4,.78,2.2,1.1,5.0,'marble')
   box(u,v-7.4,5.1,11.6,1.15,.95,'marble')
   # Sculpted arch spandrels shaping the circular moon-gate portal opening (crown 5.10 meets lintel cleanly)
   for k in range(6):
    a0=pi*k/6;a1=pi*(k+1)/6
    r_in=3.15; cz_m=1.95
    x0=u+r_in*cos(a0); z0=cz_m+r_in*sin(a0)
    x1=u+r_in*cos(a1); z1=cz_m+r_in*sin(a1)
    quad((x0,v-7.96,z0),(x1,v-7.96,z1),(x1,v-7.96,5.12),(x0,v-7.96,5.12),'ivory')
    quad((x1,v-6.84,z1),(x0,v-6.84,z0),(x0,v-6.84,5.12),(x1,v-6.84,5.12),'ivory')
   box(u,v+.4,5.78,12.8,19.4,.58,'rosewood')
   linked_roof(u,v+.4,6.36,21.5,15.6,3.8,'NS',2.1)
   if not far:
    for sg in (-1,1):lantern(u+sg*4.3,v-8.5,4.9,.86)
  elif i==1:
   # Building 2: Modern Whale-Fin Curved Glass Arch Pavilion (蓝白鲸鳍玻璃弧顶亭) with wide glazed archway.
   for sg in (-1,1):
    box(u+sg*5.6,v+.4,.78,.55,17.8,2.6,'pearl')
    cloud_column(u+sg*5.5,v-8.2,.78,4.6,.46,'pearl',False,'X',False)
    cloud_column(u+sg*5.5,v+8.2,.78,4.6,.46,'pearl',False,'X',False)
   # Sweeping curved blue-glass barrel-arch vault (completely open front portal!)
   n_arch=10 if not far else 6
   for y_rib in np.linspace(v-8.6,v+8.6,6 if not far else 4):
    for k in range(n_arch):
     a0=pi*k/n_arch;a1=pi*(k+1)/n_arch
     p0=(u+5.8*cos(a0),y_rib,3.2+4.8*sin(a0))
     p1=(u+5.8*cos(a1),y_rib,3.2+4.8*sin(a1))
     beam(p0,p1,.28,.34,'chrome' if y_rib>v-8.2 else 'cyber')
   for k in range(n_arch):
    a0=pi*k/n_arch;a1=pi*(k+1)/n_arch
    q0=(u+5.75*cos(a0),v-8.6,3.2+4.75*sin(a0))
    q1=(u+5.75*cos(a1),v-8.6,3.2+4.75*sin(a1))
    q2=(u+5.75*cos(a1),v+8.6,3.2+4.75*sin(a1))
    q3=(u+5.75*cos(a0),v+8.6,3.2+4.75*sin(a0))
    panel(q0,q1,q2,q3)
   # Sculpted whale-tail dorsal fin crest crowning the glass pavilion
   beam((u,v-8.8,8.1),(u,v+8.8,9.6),.55,1.2,'cobalt')
   beam((u,v-8.8,9.0),(u,v+8.8,10.5),.24,.32,'cyber')
  elif i==2:
   # Building 3: Double-Eave Square Cloud-Ear Pavilion (重檐四角飞檐阁) open on 3 sides.
   for sx in (-1,1):
    for sy in (-1,1):
     cloud_column(u+sx*5.2,v+sy*7.8,.78,5.4,.54,'lacquer',True,'XY',False)
    box(u+sx*5.2,v+4.2,.78,.42,7.2,2.2,'rosewood')
   box(u,v,6.05,12.8,19.0,.52,'rosewood')
   linked_roof(u,v,6.57,21.0,15.8,2.9,'NS',1.55)
   box(u,v,9.1,8.2,11.6,2.1,'teal')
   for sx in (-1,1):
    for sy in (-1,1):box(u+sx*3.9,v+sy*5.6,9.1,.34,.34,2.1,'gold')
   linked_roof(u,v,11.2,15.2,11.6,3.5,'NS',1.55)
   if not far:
    for sg in (-1,1):lantern(u+sg*4.9,v-8.5,5.1,.84)
  else:
   # Building 4: Octagonal Glazed Spire Jade Pavilion (八角攒尖玉雕亭) with wide open front portico & grounded columns.
   for j in range(8):
    if j in (5,6):continue
    a=j*pi/4+pi/8
    px=u+7.8*cos(a);py=v+7.8*sin(a)
    cloud_column(px,py,.16,5.92,.46,'jade' if j%2==0 else 'marble',True,'XY',False)
   for sg in (-1,1):
    cloud_column(u+sg*4.8,v-7.2,.78,5.30,.46,'jade',True,'X',False)
   box(u,v-7.2,5.55,10.6,2.4,.55,'rosewood')
   cone(u,v,6.0,12.2,6.8,1.9,'tiles',8)
   cone(u,v,7.9,6.8,1.1,4.6,'tiles',8)
   cone(u,v,12.5,1.1,.18,2.5,'gold',8)
   if not far:
    for j in range(8):
     a=j*pi/4
     beam((u+12.2*cos(a),v+12.2*sin(a),6.05),(u+6.8*cos(a),v+6.8*sin(a),7.95),.24,.26,'gold')
     beam((u+6.8*cos(a),v+6.8*sin(a),7.95),(u+1.1*cos(a),v+1.1*sin(a),12.55),.24,.26,'gold')
     lantern(u+10.5*cos(a),v+10.5*sin(a),5.2,.76)

  if not far:
   festive_logo(u-1.1,v-9.6,5.55,7.0,1.78,'sub')
   festive_logo(u+3.8,v-9.65,5.55,1.72,1.72,'m'+str(i))
   festival_post(u+7.8,v-10.2,5.45,False)
   festive_logo(u+7.8,v-10.2,4.75,3.3,3.2,'metro')
   box(u+(16 if u>111 else -16),v,.14,6.2,36,.035,'grass',False)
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
 vertical=kind=='B2'
 z={'L2':12,'L3':24,'L1':0,'B1':-12,'B2':-24}[kind]
 under=z<0; elevated=z>=12
 mid,leng={'L2':(0,192),'L3':(0,192),'L1':(0,112),'B1':(92,128),'B2':(-80,144)}[kind]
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
  from architecture import cloud_column
  slab_lo=-1.45 if kind=='L3' else -1.8
  block(0,0,slab_lo,(608 if vertical else 400),18,.63 if kind=='L3' else .98,'ice')
  block(0,0,-.82,(608 if vertical else 400),17.6,.59,'track')
  for s in [-1,1]:
   block(0,s*8.95,-1.25,(608 if vertical else 400),.54,1.65,'gun')
   block(0,s*8.95,.4,(608 if vertical else 400),.61,.23,'gold')
   if not far:block(0,s*9.23,-.48,(608 if vertical else 400),.09,.17,'cyber')
  # Horizontally staggered L2 & L3 corridors: BOTH rest directly on grounded cylindrical cloud-ear columns (Z=0.0)!
  # Pier X positions strictly avoid the L2 concourse (X=+-38) and L3 concourse (X=+-60).
  for u in [-156,-124,-92,-76,-22,0,22,76,92,124,156]:
   px,py,_=pt(u,0,0)
   cloud_column(px,py,.0,z+slab_lo,1.15,'marble',True,'X',False)
   if near and abs(u)>44:
    for side in [-1,1]:
     strut((u,side*1.0,slab_lo-2.1),(u,side*7.6,slab_lo-.05),1.25,.85,'pearl')
   block(u,0,slab_lo-.55,2.2,16,.55,'ice')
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
  stop=54 if west else 115
  span=stop-31
  x=side*(31+span/2)
  yw=-18.5
  plan(x,yw,.18,span,7.25,'pearl')
  box(x,yw,4.67,span,7,.55,'rosewood',False)
  linked_roof(x,yw,5.22,span+.3,8.4,2.58,'EW',1.1)
  if near:
   for u in range(33,stop,8):
    for i in [-1,1]:timber_column(u*side,yw+3*i,.14,4.56,.28,False)
    if u%2:lantern(u*side,yw-2.6,3.6,.68)
    plan(u*side,yw,5.05,.25,6.55,'gold')
   plan(x,yw,.192,span,.3,'line')
   festive_logo(37*side,yw-4.1,4.61,6.4,1.76,'bus' if west else 'sub')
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

# Alternating horizontally staggered L2 (+12m) & L3 (+24m) rail islands, plus L1 bus / L2 highway at Y=188.
RAIL_L2=(208,256)
RAIL_L3=(232,280)
RAIL=(208,232,256,280)
ROAD_Y=188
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
 count=[8,3,1][lod]
 for i in range(count):
  t=(i+.15)/count
  u=t+.135/count
  quad(mix(a,d,t),mix(b,c,t),mix(b,c,u),mix(a,d,u),'pane1')
 G=old

def vault(y0,y1,width,eave,rise,count,label,col_ys=None):
 from architecture import cloud_column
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
  if col_ys is None and j%2==0:
   for s in [-1,1]:
    if width==372 and j==8:continue
    # Place vault columns at X=+-194.5 (strictly outside West L1 busway X=-184+-6.5 and inside boundary wall X=+-198!)
    x=s*194.5
    cloud_column(x,y,.0,eave-5.5,1.15,'marble',True,'Y',False)
    for q in [-1,1]:beam((x,y,eave-11),(s*(width/2),y+q*3.5,eave+2.7),1.4,1.3,'goldtip')
 if col_ys is not None:
  for y in col_ys:
   for s in [-1,1]:
    x=s*194.5
    cloud_column(x,y,.0,eave-5.5,1.10,'marble',True,'Y',False)
    for q in [-1,1]:beam((x,y,eave-9.5),(s*(width/2),y+q*3.0,eave+2.7),1.3,1.2,'goldtip')
 for i in range(n+1):
  beam(pt(i,y0),pt(i,y1),.43,.44,'ice' if i%4 else 'goldtip')
 for i in [0,n]:
  a=pt(i,y0);b=pt(i,y1);beam(a,b,2.2,2.25,'gold')
  beam((a[0],y0,a[2]-1.2),(b[0],y1,b[2]-1.2),.84,.41,'cyber')

def glasswalk(x,a,b,z=23,piers=None,w=8.0,h_roof=5.5,open_ys=None,open_roof_range=None):
 from architecture import cloud_column
 group('25 • Crystal bridge frames')
 slab_t=.52 if h_roof<4.5 else 1.06
 box(x,(a+b)/2,z-slab_t,w,b-a,slab_t,'marble')
 olist=open_ys if open_ys is not None else [-106,-62,-34,16,28,ROAD_Y-10,*RAIL]
 for s in (-1,1):
  u=x+s*w/2
  for h,m in ((-.32,'gold'),(h_roof,'chrome'),(h_roof+.28,'cyber')):
   if open_roof_range and h>0:
    r0,r1=open_roof_range
    if a<r0:beam((u,a,z+h),(u,r0,z+h),.22,.22,m)
    if b>r1:beam((u,r1,z+h),(u,b,z+h),.22,.22,m)
   else:
    beam((u,a,z+h),(u,b,z+h),.22,.22,m)
  step=[8,16,32][lod]
  for y in np.arange(a,b,step):
   Y=min(y+step,b)
   if open_roof_range and Y>open_roof_range[0] and y<open_roof_range[1]:
    continue
   opening=any(y<Y0+3 and Y>Y0-3 for Y0 in olist)
   if opening:
    panel((u,y,z+h_roof),(u,Y,z+h_roof),(x,Y,z+h_roof+.75),(x,y,z+h_roof+.75))
    continue
   box(u,y,z,.20,.20,h_roof+.12,'chrome')
   panel((u,y,z),(u,Y,z),(u,Y,z+h_roof-.1),(u,y,z+h_roof-.1))
   panel((u,y,z+h_roof),(u,Y,z+h_roof),(x,Y,z+h_roof+.75),(x,y,z+h_roof+.75))
   if not far:beam((u,y,z+h_roof),(x,y,z+h_roof+.75),.20,.20,'ice')
 pier_list=piers if piers is not None else [-100.5,-86,-37,-6,21.5,56,86,114,134]
 for y in pier_list:
  if y<a-1 or y>b+1:continue
  for s in [-1,1]:
   cloud_column(x+s*(w/2-.75),y,.0,z-slab_t,.48,'marble',False,'X',False)

def glasswalk_ramp(x,y0,z0,y1,z1,w=8.0):
 from architecture import cloud_column
 group('25 • Crystal bridge frames')
 beam((x,y0,z0-.53),(x,y1,z1-.53),w,1.06,'marble')
 for s in (-1,1):
  u=x+s*w/2
  for h,m in ((-.36,'gold'),(5.5,'chrome'),(5.81,'cyber')):
   beam((u,y0,z0+h),(u,y1,z1+h),.22,.22,m)
  panel((u,y0,z0),(u,y1,z1),(u,y1,z1+5.4),(u,y0,z0+5.4))
  panel((u,y0,z0+5.5),(u,y1,z1+5.5),(x,y1,z1+6.35),(x,y0,z0+6.35))
  for t in (.25,.5,.75):
   ym=y0+(y1-y0)*t;zm=z0+(z1-z0)*t
   box(u,ym,zm,.20,.20,5.65,'chrome')
   beam((u,ym,zm+5.5),(x,ym,zm+6.35),.20,.20,'ice')
   cloud_column(x+s*(w/2-.75),ym,.0,zm-1.06,.48,'marble',False,'X',False)

def elevated_roads():
 # L2 (+12m) elevated bidirectional highway at Y=188 over L1 (0m) sheltered ground bus transitway at Y=188.
 # All structural slabs stay strictly outside [0.01..5.0] (L1 bus) and [12.01..17.0] (L2 road) vehicle headroom.
 from architecture import lantern,cloud_column
 group('27 • L1 bus transitway and L2 elevated highway')
 z=12
 # L2 elevated highway deck soffit & balustrades (grounded on cylindrical cloud-ear piers)
 box(0,ROAD_Y,z-1.55,400,17.6,.72,'marble')
 box(0,ROAD_Y,z-1.78,400,14.8,.25,'ice')
 for s in (-1,1):
  yb=ROAD_Y+s*8.8
  box(0,yb,z-.85,400,.52,1.95,'marble')
  box(0,yb,z+1.10,400,.62,.22,'gold')
  if not far:box(0,yb+s*.28,z+.25,400,.10,.18,'cyber')
 # South-side L2 drop-off concourse terrace (Y=176.5..179.0) with canopy split cleanly around L2 concourse (|X| in [33.5..42.5])!
 box(0,ROAD_Y-10.2,z-.42,312,2.8,.56,'pearl')
 box(0,ROAD_Y-11.5,z+.14,312,.26,1.15,'rosewood')
 box(0,ROAD_Y-11.5,z+1.29,312,.32,.16,'gold')
 if not far:
  for cx,cw in ((-99,114),(0,67),(99,114)):
   box(cx,ROAD_Y-10.2,z+5.45,cw,3.4,.32,'rosewood')
   box(cx,ROAD_Y-10.2,z+5.77,cw,3.6,.18,'goldtip')
  for u in range(-150,151,18):
   if 33<=abs(u)<=43:continue
   box(u,ROAD_Y-11.3,z+.14,.34,.34,5.32,'lacquer')
   if near:lantern(u,ROAD_Y-10.6,z+4.45,.66)
 # Grounded cylindrical cloud-ear viaduct piers strictly outside L2 highway (16m), L1 bus (14m), and portal frames!
 for u in [-156,-120,-84,-48,-16,16,48,84,120,156]:
  for yp in (ROAD_Y-11.1,ROAD_Y+9.2):
   cloud_column(u,yp,.0,z-1.55,.85,'marble',True,'X',False)
 # Monumental east/west portal arch frames at X=+-195 for L1 bus + L2 highway (X-only ears: zero intrusion into road/rail!)
 for sx in (-1,1):
  px=sx*195
  box(px,ROAD_Y,z+5.65,2.4,20.2,.95,'rosewood')
  box(px,ROAD_Y,z+6.60,2.8,20.8,.38,'gold')
  for s in (-1,1):
   cloud_column(px,ROAD_Y+s*9.4,.0,z+5.65,.95,'marble',False,'X',False)
 # West L1 Bus Connector sunken underpass parapet curbs (X=-184+-6.5, split strictly clear of tram Y in [-72, -52])
 for s in (-1,1):
  for yc,dy in ((-96,48),(-28,48)):
   box(-184+s*6.5,yc,.10,.65,dy,.95,'marble',False)
   box(-184+s*6.5,yc,1.05,.78,dy,.18,'gold',False)

def palace_supports():
 # Grounded imperial podiums and cylindrical cloud-ear colonnades under the 63.4m rear palace compounds (14/15/16),
 # eliminating ALL floating overhangs (including 14's 70.22m rear pavilions!) while preserving tram, skywalks, and rear stairs.
 from architecture import cloud_column
 group('19 • Grounded palace podiums and cloud-ear colonnade')
 # 1. Central rear palace (14: X in [-49.9, 49.8], Y in [-59.9, 20.5], Z_base = 63.42, rear pavilions Z_base = 70.22)
 box(0,-19,61.6,98,80,1.82,'cut')
 box(0,-19,61.2,99,81,.42,'gold')
 # Stepped masonry sub-podiums closing the 6.80m gap under 14's two rear pavilions (Z=63.42 -> 70.22m)
 for sg in (-1,1):
  box(sg*25.63,2.3,63.42,34,28,6.80,'cut')
  box(sg*25.63,2.3,69.82,34.8,28.8,.40,'gold')
 # Grounded lower vermilion hall podium north of tram (Y in [-50, -4])
 box(0,-27,.0,88,44,18.0,'wine',False)
 box(0,-27,18.0,91,46,1.2,'marble',False)
 box(0,-27,19.2,92,47,.38,'gold',False)
 if not far:
  for u in range(-38,39,12):
   box(u,-49.2,1.8,4.2,.35,13.5,'window',False)
 for x in (-46,-26,0,26,46):
  for y in (-48,-27,-6):
   cloud_column(x,y,19.2,42.4,1.45,'marble',True,'X',False)
 # Perimeter full-height columns framing the rear staircase court (strictly outside stair flights & 30's columns!)
 for sx in (-1,1):
  cloud_column(sx*50.5,-2.0,.0,61.6,1.25,'marble',False,'X',False)
  cloud_column(sx*50.5,22.0,.0,61.6,1.25,'marble',False,'X',False)
  cloud_column(sx*20,21.0,.0,61.6,1.10,'marble',False,'X',False)

 # 2. Western pagoda (15) & Eastern pavilion (16) rear compounds (|X| in [73..169], Y in [-95..-4], Z_base = 63.42)
 for s in (-1,1):
  cx=s*121
  box(cx,-49,61.6,96,90,1.82,'cut')
  box(cx,-49,61.2,97,91,.42,'gold')
  # Grounded podium north of tram (Y in [-50, -6]; south of tram uses open full-height colonnade clear of 12!)
  box(cx,-28,.0,90,44,18.0,'wine',False)
  box(cx,-28,18.0,93,46,1.2,'marble',False)
  box(cx,-28,19.2,94,47,.38,'gold',False)
  # Grand high-span transfer beams bridging across the tram corridor (Y=-76..-48, Z=15.2..19.2, 10m clear above tram!)
  for u in (78,106,134,164):
   box(s*u,-62,15.2,3.4,28,4.0,'marble')
   box(s*u,-62,14.8,3.8,28,.45,'gold')
  # Single clean non-overlapping grid of grounded cylindrical cloud-ear columns (no duplicate +-75/+-167!)
  for u in (78,106,134,164):
   for y in (-92,-75):
    cloud_column(s*u,y,.0,61.6,1.45,'marble',False,'X',False)
   for y in (-48,-28,-6):
    cloud_column(s*u,y,19.2,42.4,1.45,'marble',True,'X',False)

def main_gate_paifang():
 # Integrated Five-Bay Six-Column Vermilion & Gold Cloud-Ear Paifang at the main street entrance (X=0, Y=-296).
 # Anchored directly into the front carved stone boundary walls at X=+-27.5, Y=-302 via solid stone return walls.
 from architecture import linked_roof,lantern,cloud_column,cloud
 group('28 • Symmetric wing cloisters and pavilions')
 y0=-296.0
 # Carved marble gateway threshold plinths & stone return walls linking flush into front boundary wall (X=+-28.5, Y=-302)
 for s in (-1,1):
  box(s*19.5,y0,.10,15.5,4.2,.95,'marble',False)
  box(s*26,y0,.10,4.2,4.6,3.4,'cut',False)
  box(s*27.5,-299.0,.10,1.6,6.0,3.25,'cut',False)
  box(s*27.5,-299.0,3.35,2.0,6.2,.28,'marble',False)
 # Six grounded cylindrical cloud-ear columns: central bay 18m wide (X=+-9), flanking bays +-16 & +-26
 col_spec=[(9,12.2,1.05),(16,10.2,.88),(26,8.4,.82)]
 for s in (-1,1):
  for cx,ch,cr in col_spec:
   cloud_column(s*cx,y0,.10,ch,cr,'lacquer',True,'X',True)
 # Central grand lintel, plaque & ascending 5-bay glazed-tile roofs (central clear headroom > 10.2m!)
 box(0,y0,11.6,19.8,2.2,1.15,'rosewood')
 box(0,y0,12.75,20.2,2.4,.36,'gold')
 festive_logo(0,y0-1.35,12.15,15.2,2.1,'plaque')
 linked_roof(0,y0,13.1,23.5,8.2,3.6,'EW',2.1)
 for s in (-1,1):
  # Inner flanking bay beams & roofs (X=+-12.5)
  box(s*12.5,y0,9.7,8.4,1.8,.88,'rosewood')
  linked_roof(s*12.5,y0,10.6,10.2,6.8,2.5,'EW',1.45)
  # Outer flanking bay beams & roofs (X=+-21) joining directly to the boundary wall piers at X=+-26
  box(s*21.0,y0,8.0,11.2,1.6,.80,'rosewood')
  linked_roof(s*21.0,y0,8.8,12.8,6.0,2.2,'EW',1.3)
  if not far:
   for lx in (9,16,25):lantern(s*lx,y0-1.55,8.8 if lx==9 else (7.6 if lx==16 else 6.4),.88)
   cloud(s*9.8,y0-1.1,11.4,3.8,2.2,s,'gold')

def symmetric_wings():
 # Strictly axially symmetric outer architectural frame at X=+-166 (leaving West X=-184 clear for the L1 bus avenue!).
 from architecture import linked_roof,pagoda_storey,lantern,cloud_column
 group('28 • Symmetric wing cloisters and pavilions')
 for s in (-1,1):
  # 1. Mirrored outer forecourt cloisters at X=+-166, Y=-276..-172.
  wx=s*166
  box(wx,-224,.11,7.6,104,.22,'marble',False)
  plan(wx,-224,.34,6.2,102,'paver')
  linked_roof(wx,-224,5.55,106,9.4,2.8,'NS',1.55)
  for y in range(-272,-174,16):
   for d in (-1,1):
    cloud_column(wx+d*3.0,y,.33,5.2,.32,'lacquer',False,'X',False)
   if near and (y//16)%2==0:lantern(wx,y,4.25,.82)
  # 2. Four symmetric corner octagonal belvedere pavilions at (+-166, -286) and (+-166, -162) — sleek & strictly clear of 03, 05 & 31!
  for cy in (-286,-162):
   n=[8,8,6][lod]
   cone(wx,cy,.12,7.8,7.4,.65,'marble',n)
   cone(wx,cy,.77,6.6,6.6,.28,'cut',n)
   for j in range(8 if not far else 4):
    a=j*tau/(8 if not far else 4)+pi/8
    cloud_column(wx+5.6*cos(a),cy+5.6*sin(a),1.05,4.6,.34,'lacquer',False,'X',False)
   cone(wx,cy,5.65,8.4,5.4,1.8,'tiles',n)
   if not far:
    cone(wx,cy,7.45,4.2,4.2,2.1,'teal',n)
    cone(wx,cy,9.55,6.2,.9,3.0,'tiles',n)
    cone(wx,cy,12.55,.9,.16,2.0,'gold',n)
    for j in range(4):
     a=j*tau/4+pi/4
     lantern(wx+6.2*cos(a),cy+6.2*sin(a),4.6,.74)
  # 3. Symmetric arrival avenue marble border strips & lantern plinths (X=+-46, Y=-286..-186).
  for y in range(-286,-186,25):
   box(s*46,y,.13,4.2,4.2,.38,'marble',False)
   if not far:festival_post(s*46,y,6.8,True)
 main_gate_paifang()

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
  gstep=[12,18,36][lod]
  for u in np.linspace(-length/2+1,length/2-1,max(2,int(length/gstep)+1)):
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
  gallery(156*s,96.5,138,'NS')
  gallery(s*121,11,34,'NS')
 for y in [28,103,165]:gallery(0,y,312,'EW')
 gallery(0,96.5,138,'NS')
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
  landing(52.25,16,23,8.5,6)
  landing(15,11,11.635,6,16)
  box(s*45,18.0,.12,6,10,.15,'marble')
  from architecture import cloud_column
  for x,y,z in [(47,2,62.74),(47.4,18.65,22.32),(13,11,10.955)]:
   cloud_column(s*x,y,.1,z-.1,.74,'lacquer',True,'X',False)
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
 from architecture import cloud_column
 for y in (6,16):cloud_column(0,y,.12,42.29,.70,'marble',True,'X',False)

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
     # Bronze inlay sits on the stone face. The old 65 mm boxes had
     # hidden backs and a duplicate vertical stroke inside each scroll.
     for k in [-1,1]:
      x=c+k*span*.143
      def inlay(a,z,w,h):
       q=[pt(a+dx,side*.336,z+dz) for dx,dz in [(-w/2,0),(w/2,0),(w/2,h),(-w/2,h)]]
       face(q if side<0 else q[::-1],'bronze')
      for z,h in [(2.55,.50),(1.42,.28)]:
       inlay(x,z,.052*span,.08)
       inlay(x+k*.023*span,z-h if z>2 else z+.08,.08,h)
    for t in np.linspace(.205*span,.5*span-.95,7 if near else 4):
     a=c+side*t
     q=[pt(a+dx,0,z) for dx,z in [(-.062,.94),(.062,.94),(.062,3.09),(-.062,3.09)]]
     face(q,'gun');face(q[::-1],'gun')
     if near:
      q=[pt(a-.13,0,3.04),pt(a+.13,0,3.04),pt(a,0,3.33)]
      face(q,'bronze');face(q[::-1],'bronze')
 for s in [-1,1]:
  for lo,hi in [(-302,-74),(-50,21),(35,96),(110,171),(292,302)]:
   section(lo,hi,198*s,True)
 for lo,hi in [(-198,-192),(-174,-156),(-138,-128),(-58,-28.5),(28.5,60),(84,96),(126,138),(156,174),(192,198)]:
  section(lo,hi,-302,False)
 for lo,hi in [(-198,-10),(10,198)]:section(lo,hi,302,False)
 group('32 • Stone flower baskets')
 for s in [-1,1]:
  for x,y in [(s*165,v) for v in (38,54,70,86,118,134,150,162)]+[(s*v,19) for v in (74,96,138,154)]+[(s*v,157) for v in (20,39,75,94,114,134,154)]:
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
 # Mount the grand marble clock & station plaque directly onto the main Vermilion Palace upper facade (ZERO standalone columns, strictly clear of 13 skybridges!).
 group('20 • Clock portal')
 A.imperial_clock()
 transform(['20 • Clock portal'],[.95,.95,.95],[0,-88.2,12])
 # Solid carved masonry anchor bracket tying the integrated clock & plaque seamlessly into the main hall upper wall.
 group('20 • Clock masonry')
 box(0,-112.85,76.5,34,8.7,11.2,'marble')
 box(0,-112.85,87.5,22,8.7,15,'cut')
 palace_supports()
 vault(-166,34,372,106,48,16,'17 • Jade vault ribs')
 vault(175,296,368,43,26,10,'18 • Rail canopy ribs',col_ys=[174,220,244,268,292])
 corridor('L1',-62)
 # Alternating horizontally staggered L2 (+12m) & L3 (+24m) rail corridors
 for y in RAIL_L2:corridor('L2',y)
 for y in RAIL_L3:corridor('L3',y)
 elevated_roads()
 garden();palace_stair();precinct();symmetric_wings()
 # Anti-clipping skywalks strictly inside the open |X| in [52..70] canyon, plus dedicated separate L2 (X=+-38) & L3 (X=+-60) concourses!
 for s in [-1,1]:
  # Main skywalk from palace canyon to garden (X=+-60, Z=23m; open-topped in transfer bay Y in [-106,-56]) + grounded ramp up to L3 concourse (Z=32m)
  glasswalk(60*s,-106,134,23,piers=[-100.5,-86,-42,-6,21.5,56,86,114,134],w=8.0,h_roof=5.5,open_ys=[-106,-62,-34,16,28],open_roof_range=(-106,-56))
  glasswalk_ramp(60*s,134,23,174,32,w=8.0)
  # Dedicated L3 Glass Concourse (X=+-60, Z=32.0m, flush with 60*s ramp!) serving L3 staggered islands (Y=232, 280)
  glasswalk(60*s,174,291.5,32,piers=[174.5,197.9,220,244,268,290.5],w=8.0,h_roof=5.5,open_ys=[178,*RAIL_L3])
  # Dedicated L2 Glass Concourse (X=+-38, Z=17.6m, slab_t=0.52 -> soffit 17.08m > 17.0m!) serving L2 staggered islands (Y=208, 256)
  glasswalk(38*s,174,267.5,17.6,piers=[174.5,197.9,220,244,266.5],w=7.0,h_roof=3.4,open_ys=[178,*RAIL_L2])
  # Dedicated access escalator from Moon Garden up to L2 Glass Concourse (clears Y=165 cloister at Z=13.5m!)
  escalator((38*s,136,.24),(38*s,174,17.6))
  # Escalators cleanly aligned in open bays (zero clipping with 04 gate, 07 roof, or skywalk piers!)
  escalator((60*s,-151.5,.18),(60*s,-108.5,23))
  box(60*s,-107.2,22.4,8.0,4.5,.6,'marble')
  escalator((4*s,-62,.33),(55.5*s,-62,23))
  escalator((66.8*s,74,.24),(66.8*s,28,23))
  box(64.5*s,26,22.4,7.5,5.0,.6,'marble')
  # Dedicated L2 concourse -> L2 platforms (Y=208, 256)
  for y in RAIL_L2:escalator((12*s,y,12.87),(34.5*s,y,17.6))
  # Dedicated L3 concourse -> L3 platforms (Y=232, 280)
  for y in RAIL_L3:escalator((24*s,y,24.87),(56.0*s,y,32.0))
  # Side-by-side non-overlapping switchback escalators strictly inside open canyon (|X| in [54.75..65.25])
  escalator((57.2*s,-103,23),(57.2*s,-62,43.7))
  box(60*s,-59.5,43.1,10.8,5.8,.6,'marble')
  escalator((62.8*s,-62,43.7),(62.8*s,-103,64.57))
  group('29 • Gallery transfer towers')
  box(60*s,-70,63.99,9.6,72,.58,'marble')
  for u in (-1,1):
   beam((60*s+u*4.6,-106,65.6),(60*s+u*4.6,-34,65.6),.25,.25,'gold')
   panel((60*s+u*4.6,-106,64.57),(60*s+u*4.6,-34,64.57),(60*s+u*4.6,-34,69),(60*s+u*4.6,-106,69))
  panel((60*s-4.6,-106,69),(60*s+4.6,-106,69),(60*s+4.6,-34,69),(60*s-4.6,-34,69))
  for y in [-106,-34]:
   # Twin flanking portal columns strictly outside the X=+-60 skywalk & escalators (|X| = 54.8 & 65.2!)
   for dx in (-5.2,5.2):
    A.cloud_column(60*s+dx,y,.0,64.0,.80,'teal',False,'X',False)
   for z in [23,64]:
    box(60*s,y,z-.53,12.2,6,.53,'marble')
   box(56.25*s,y,64,44.5,6,.57,'marble')
   for side in [-1,1]:beam((34.0*s,y+3*side,65.6),(78.5*s,y+3*side,65.6),.22,.28,'gold')
 meshes.pop('L2 • Train projections',None)
 meshes.pop('L3 • Train projections',None)
 return dict(meshes)
def shell(name):
 return not name.startswith(('B','Crystal')) and 'Guide rails' not in name
