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
def tiled_plan(x,y,z,w,h,m,tile=16.0):
 # Subdivide large paving slabs into repeating tiled quads so 216px procedural paving textures & normal maps read crisply!
 t=tile*(2.0 if far else (1.35 if not near else 1.0))
 nx=max(1,int(round(w/t))); ny=max(1,int(round(h/t)))
 dx=w/nx; dy=h/ny
 x0=x-w*.5; y0=y-h*.5
 for ix in range(nx):
  xa=x0+ix*dx; xb=xa+dx
  for iy in range(ny):
   ya=y0+iy*dy; yb=ya+dy
   quad((xa,ya,z),(xb,ya,z),(xb,yb,z),(xa,yb,z),m)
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
 uv*=1408/2048;uv[:,:,1]+=1-1408/2048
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
 # Ground level and the forecourt with crisp multi-pattern stone paving tiles
 # Leave ground-level tram (Y in [-72,-52]) and L1 bus transitway (Y in [180,196]) beds exposed.
 for lo,hi in [(-160,72),(92,324),(340,448)]:
  box(0,(lo+hi)/2,0,400,hi-lo,.10,'stone',False)
  tiled_plan(0,(lo+hi)/2,.105,400,hi-lo,'tile_granite',18.0)
 tiled_plan(0,-80,.11,102,160,'tile_promenade',14.0)
 for s in (-1,1):
  tiled_plan(s*46,-80,.12,18,160,'tile_granite',12.0)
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
def festival_post(x,y,h=7,pendant=True,lstyle='red'):
 from architecture import lantern
 box(x,y,.15,1.08,1.08,.47,'marble')
 cone(x,y,.62,.37,.28,h-.85,'marble',8)
 box(x,y,h-.15,.95,.95,.25,'rosewood')
 if not far:
  box(x,y,h-.85,.73,.73,.21,'goldtip')
  if pendant:
   beam((x-.95,y,h),(x+.95,y,h),.18,.21,'rosewood')
   for sg in [-1,1]:lantern(x+sg*.75,y,h-1.12,.64,lstyle)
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
 from architecture import linked_roof,lantern,lantern_string,timber_column,wind_chime
 group('03 • West parking')
 box(-134,-92,.103,48,126,.04,'paver',False)
 tiled_plan(-134,-92,.145,48,126,'tile_transit',14.0)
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
    festival_post(x,y,7.4,True,'red')
   # Festive catenary red lantern strings draped gracefully across the paved parking court!
   if j%2==0:
    lantern_string((-156,y,8.1),(-112,y,8.1),9,1.35,'red',.70)
 # Bashu dark-cedar & slate courtyard boundary arcades around the 112 parking stalls.
 for x in [-156.5,-111.5]:
  plan(x,-85,.17,.72,102,'wood_bashu')
  plan(x+.42,-85,.175,.22,102,'gold')
  for cy in [-118,-86,-54]:
   for yy in [cy-14,cy,cy+14]:
    timber_column(x,yy,.16,5.0,.23,False)
    if near:lantern(x,yy,4.1,.73,'red')
   box(x,cy,5.12,3.54,30,.36,'wood_bashu')
   linked_roof(x,cy,5.48,31.0,4.65,1.85,'NS',1.05,tiles='tile_daiwa',trim='bronze',soffit='wood_bashu',ridge='edge',tip='gold')
 group('04 • West bus terminal')
 tiled_plan(-83,-86,.133,47,144,'tile_transit',14.0)
 for x in [-100,-88,-76,-64]:plan(x,-90,.15,7.6,139.99,'track')
 for y in [-24,-142]:plan(-82,y,.155,43.6,8,'track')
 # Festive catenary lantern strings spanning across the West Bus Terminal bays!
 if not far:
  for y_str in (-130,-79,-30):
   lantern_string((-105,y_str,7.6),(-62,y_str,7.6),7,1.25,'red',.66)
 for i,x in enumerate([-88,-76,-64]):
  box(x-6,-84,.16,4.4,103,.23,'marble',False)
  plan(x-4.25,-84,.41,.4,102,'gold')
  # Distinct Warm Amber-Terracotta & Ivory Coach-Bay Landmark Totem at south head of each bus island!
  if not far:
   tx,ty=x-6,-134.5
   box(tx,ty,.39,1.35,1.35,1.15,'edge',False)
   box(tx,ty,1.54,.78,.78,4.65,'wall_minnan',False)
   box(tx,ty,6.19,1.55,1.15,.36,'gold')
   # Double-sided illuminated amber coach-station landmark beacon & bay identifier
   box(tx,ty,4.65,2.75,.52,1.65,'wall_minnan')
   sign(tx,ty-.28,5.48,2.45,1.25,'bus',0)
   sign(tx,ty+.28,5.48,2.45,1.25,'bus',pi)
   box(tx,ty,3.10,2.35,.46,1.18,'rosewood')
   sign(tx,ty-.25,3.69,2.10,.95,'bay'+str(i*2+1),0)
   if near:lantern(tx,ty,6.95,.62,'palace')
  for j,y in enumerate([-59,-99]):
   k=i*2+j
   for off in [-9,0,9]:
    timber_column(x-6.8,y+off,.39,4.6,.27,False)
    if not far:beam((x-6.8,y+off,3.43),(x-4.45,y+off,4.7),.24,.22,'wood_bashu')
   if near:
    box(x-7.1,y,.46,.21,17.7,2.55,'wood_bashu')
    for d in [-6,0,6]:sign(x-7.22,y+d,2.31,5.2,2.0,'screen',pi/2)
    box(x-6.4,y,.39,.75,12,.52,'wood_bashu')
    for a in [-12,12]:plan(x,y+a,.17,5,.22,'ivory')
    plan(x-2.44,y,.17,.22,24,'gold')
   box(x-6,y,4.67,5.15,25,.38,'wood_bashu')
   linked_roof(x-6,y,5.0,25.4,6.0,2.15,'NS',1.18,tiles='tile_daiwa',trim='bronze',soffit='wood_bashu',ridge='edge',tip='gold')
   if not far:
    festive_logo(x-6,y-13.02,4.62,3.6,1.85,'bay'+str(k+1))
    for off in [-8,8]:lantern(x-6,y+off,3.9,.72,'red')
    plan(x,y-16,.172,4.5,3.15,'bay'+str(k+1))
 if not far:
  for x in [-100,-88,-76,-64]:
   for y in [-123,-80,-41]:
    sg=1 if x==-100 else -1
    plan(x,y,.171,.32,4.2,'ivory')
    for u in [-1,1]:line((x,y+sg*2.12),(x+u*1.52,y+sg*.4),.3,.172,'ivory')
 group('04 • West bus terminal')
 # Bashu dark-cedar & slate bus terminal entrance gate strictly clear of X=-60 escalator and 07 transfer roof.
 box(-86,-7,.14,42,9,.64,'marble')
 box(-86,-4.15,.78,42,3.4,4.12,'wood_bashu')
 for i in range(9):
  u=-105+i*4.75
  timber_column(u,-11.1,.78,4.6,.42,False)
  if near and i%2==0:lantern(u-1.2,-11.6,3.7,.92,'red')
 box(-86,-7,5.21,44,11.2,.55,'wood_bashu')
 linked_roof(-86,-7,5.76,45,13.5,3.35,'EW',1.9,tiles='tile_daiwa',trim='bronze',soffit='wood_bashu',ridge='edge',tip='gold')
 if near:
  for sx in (-1,1):wind_chime(-86+sx*21.8,-13.0,5.3,1.0)
 festive_logo(-86,-13.65,5.45,16,2.18,'bus')
 if not far:
  for x in [-97,-75]:
   festival_post(x,-14,7.5,True,'palace')
   festive_logo(x,-14.9,6.35,6.5,2.6,'festival')

def metro_tower(x,y):
 """Three octagonal Lingnan emerald-jade galleries crowned with golden '福' emblem + eave wind chimes."""
 from architecture import oct_frustum,oct_ring,cloud_column,lantern,rod,wind_chime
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
  # Lingnan emerald-jade concave tiles wrapping the octagonal gallery drum.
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
     quad(point(t,q),point(u,q),point(u,p),point(t,p),'tile_jade_roof')
    quad(point(t,0,-.52),point(u,0,-.52),point(u,0),point(t,0),'celadon')
    def soffit(t):
     px,py,_=point(t,0)
     return (x+(px-x)*.62,y+(py-y)*.62,eave-1)
    quad(point(u,0,-.52),point(t,0,-.52),soffit(t),soffit(u),'agate')
   if not far:
    ridge=[point(0,q/V,.08) for q in range(V+1)]
    tip=point(0,0,.08)
    ridge.insert(0,(tip[0]+.58*cos(a),tip[1]+.58*sin(a),tip[2]+.72))
    rod(ridge,.16,'goldtip',5,axis=(0,0,1))
    if near and i%2==0:
     wind_chime(tip[0]+.38*cos(a),tip[1]+.38*sin(a),tip[2]-.32,1.0)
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
  oct_frustum(x,y,floor,inner,inner,h,'wall_qingzhuan' if level<2 else 'teal')
  oct_frustum(x,y,eave-1.2,r+.78,r+1,.56,'agate')
  oct_frustum(x,y,eave-.64,r+1,r+1.2,.24,'gold')
  for i,(u,v,_) in enumerate(oct_ring(x,y,floor,r)):
   cloud_column(u,v,floor,h,width,'celadon' if level==2 else 'wood_bashu',level<2,'X',False)
   angle=i*pi/4
   # The sign normal points out of the flat octagon side.
   offset=inner*cos(pi/8)+.025
   sign(x+offset*sin(angle),y-offset*cos(angle),floor+h/2,inner*.67,h*.82,'screen',angle)
   if level<2 and not far:
    a=pi/8+angle
    lantern(x+(outer-.45)*cos(a),y+(outer-.45)*sin(a),eave-.48,.94,'lotus')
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
 from architecture import linked_roof,lantern,lantern_string,timber_column,cloud,cloud_column,matouqiang,guoerqiang,wind_chime
 group('05 • Metro entries')
 x=111;y=-82
 tiled_plan(x,y,.131,94,136,'tile_garden',14.0)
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
    festival_post(x+sg*40,j,6.6,True,'jiangnan' if sg<0 else 'lotus')
 metro_tower(x,y)
 # Four radial catenary lotus & Jiangnan lantern strings radiating from the 3-story '福' Pagoda to the 4 metro pavilions!
 if not far:
  for idx_m,(u_m,v_m) in enumerate([(90,-114),(132,-114),(90,-50),(132,-50)]):
   dx_m=u_m-x; dy_m=v_m-y; d_m=sqrt(dx_m*dx_m+dy_m*dy_m)
   p_start=(x+dx_m/d_m*13.0, y+dy_m/d_m*13.0, 9.2)
   p_end=(u_m-dx_m/d_m*6.5, v_m-dy_m/d_m*6.5, 6.6)
   lantern_string(p_start,p_end,5,1.0,'lotus' if idx_m%2==0 else 'jiangnan',.66)

 # Four distinct regional standalone metro buildings, EACH with a real open portal doorway and visible sunken stairwell.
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
  box(u,v+8.4,.78,8.8 if i==1 else 10.6,.9,4.0 if i==1 else 4.6,'wall_huizhou' if i==0 else ('navy' if i==1 else ('wall_qingzhuan' if i==2 else 'wall_minnan')))
  if not far:sign(u,v+7.88,3.0 if i==1 else 3.2,6.8,2.0,'screen')

  if i==0:
   # Building 1: Jiangnan Huizhou White-Plaster Moon-Gate Hall (徽派粉墙黛瓦马头墙月洞门楼)
   for sg in (-1,1):
    matouqiang(u+sg*5.5,v+0.4,.78,16.8,6.8,sg)
    cloud_column(u+sg*5.2,v-7.4,.78,5.1,.52,'wood_bashu',True,'X',False)
    box(u+sg*4.6,v-7.4,.78,2.2,1.1,5.0,'wall_huizhou')
   box(u,v-7.4,5.1,11.6,1.15,.95,'wall_huizhou')
   for k in range(6):
    a0=pi*k/6;a1=pi*(k+1)/6
    r_in=3.15; cz_m=1.95
    x0=u+r_in*cos(a0); z0=cz_m+r_in*sin(a0)
    x1=u+r_in*cos(a1); z1=cz_m+r_in*sin(a1)
    quad((x0,v-7.96,z0),(x1,v-7.96,z1),(x1,v-7.96,5.12),(x0,v-7.96,5.12),'wall_huizhou')
    quad((x1,v-6.84,z1),(x0,v-6.84,z0),(x0,v-6.84,5.12),(x1,v-6.84,5.12),'wall_huizhou')
   box(u,v+.4,5.78,12.8,19.4,.58,'wood_bashu')
   linked_roof(u,v+.4,6.36,21.5,15.6,3.8,'NS',2.1,tiles='tile_daiwa',trim='edge',soffit='wood_bashu',ridge='edge',tip='ivory')
   if not far:
    for sg in (-1,1):
     lantern(u+sg*4.3,v-8.5,4.9,.86,'jiangnan')
     if near:wind_chime(u+sg*7.4,v-9.8,6.0,.95)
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
   # Building 3: Lingnan Wok-Ear Double-Eave Emerald Pavilion (岭南镬耳重檐琉璃阁)
   for sx in (-1,1):
    guoerqiang(u+sx*5.5,v+1.5,.78,14.8,6.8)
    for sy in (-1,1):
     cloud_column(u+sx*5.2,v+sy*7.8,.78,5.4,.54,'wood_bashu',True,'XY',False)
   box(u,v,6.05,12.8,19.0,.52,'agate')
   linked_roof(u,v,6.57,21.0,15.8,2.9,'NS',1.55,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
   box(u,v,9.1,8.2,11.6,2.1,'wall_qingzhuan')
   for sx in (-1,1):
    for sy in (-1,1):box(u+sx*3.9,v+sy*5.6,9.1,.34,.34,2.1,'celadon')
   linked_roof(u,v,11.2,15.2,11.6,3.5,'NS',1.55,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
   if not far:
    for sg in (-1,1):
     lantern(u+sg*4.9,v-8.5,5.1,.84,'lotus')
     if near:wind_chime(u+sg*7.6,v-9.6,6.1,.95)
  else:
   # Building 4: Minnan Red-Brick & Terracotta Octagonal Swallowtail Pavilion (闽南红砖燕尾八角亭)
   for j in range(8):
    if j in (5,6):continue
    a=j*pi/4+pi/8
    px=u+7.8*cos(a);py=v+7.8*sin(a)
    cloud_column(px,py,.16,5.92,.46,'wall_minnan' if j%2==0 else 'marble',True,'XY',False)
   for sg in (-1,1):
    cloud_column(u+sg*4.8,v-7.2,.78,5.30,.46,'wall_minnan',True,'X',False)
   box(u,v-7.2,5.55,10.6,2.4,.55,'rosewood')
   cone(u,v,6.0,12.2,6.8,1.9,'tile_minnan',8)
   cone(u,v,7.9,6.8,1.1,4.6,'tile_minnan',8)
   cone(u,v,12.5,1.1,.18,2.5,'gold',8)
   if not far:
    for j in range(8):
     a=j*pi/4
     beam((u+12.2*cos(a),v+12.2*sin(a),6.05),(u+6.8*cos(a),v+6.8*sin(a),7.95),.24,.26,'ivory')
     beam((u+6.8*cos(a),v+6.8*sin(a),7.95),(u+1.1*cos(a),v+1.1*sin(a),12.55),.24,.26,'gold')
     lantern(u+10.5*cos(a),v+10.5*sin(a),5.2,.76,'lotus')
     if near and j%2==0:wind_chime(u+11.6*cos(a),v+11.6*sin(a),5.9,.9)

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
  from architecture import linked_roof,lantern,wind_chime
  paint(0,0,.006,400,17,'paver')
  # Dedicated L1 Raised Island Tram Platform with tiled granite paving, stone curb & celadon-jade canopies!
  block(mid,0,0,leng,8.45,.42,'edge')
  tiled_plan(mid,c,.43,leng-1.2,7.6,'tile_granite',12.0)
  # Twin curved celadon-jade tram waiting shelters strictly in clear zones (|X| in [22..54], well under high escalators!)
  for sx in (-1,1):
   cx_s=sx*38.0
   for u_p in (25,38,51):
    for sy in (-1,1):
     box(sx*u_p,c+sy*2.55,.42,.34,.34,3.85,'wood_bashu',False)
    if near:
     box(sx*u_p,c,.42,3.4,.95,.46,'wood',False)
   box(cx_s,c,4.25,30.0,6.2,.28,'agate')
   linked_roof(cx_s,c,4.53,31.2,7.0,1.35,'EW',.85,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
   if not far:
    for u_l in (26,38,50):
     lantern(sx*u_l,c-2.6,3.55,.55,'jiangnan')
     lantern(sx*u_l,c+2.6,3.55,.55,'jiangnan')
    if near:
     for dx_c in (-15.2,15.2):wind_chime(cx_s+dx_c,c-3.1,4.3,.75)
   # Distinct Emerald-Teal Tram Landmark Totems & Hanging Signs at platform ends (X = +-52, +-21)!
   if not far:
    for u_t in (21.5, 53.5):
     tx=sx*u_t
     box(tx,c-2.85,.42,.72,.72,4.35,'teal',False)
     box(tx,c+2.85,.42,.72,.72,4.35,'teal',False)
     box(tx,c,4.45,.68,6.5,.42,'celadon')
     box(tx,c,4.87,.58,4.6,1.15,'teal')
     sign(tx-.32,c,5.44,4.2,1.02,'tram',-pi/2)
     sign(tx+.32,c,5.44,4.2,1.02,'tram',pi/2)
     sign(tx,c-3.25,3.25,2.4,1.05,'tram',0)
     sign(tx,c+3.25,3.25,2.4,1.05,'tram',pi)
    # Central plaza tram landmark totems flanking the central access landing (X = +-2.0, Y = c +- 3.1)
    box(sx*1.8,c-3.15,.42,.62,.62,3.6,'teal',False)
    box(sx*1.8,c-3.15,3.65,2.4,.38,1.05,'celadon')
    sign(sx*1.8,c-3.36,4.18,2.2,.88,'tram',0)
 if elevated:
  from architecture import lantern
  block(mid,0,-.23,leng,8.46,1.10,'pearl')
  tiled_plan(mid,c,z+.88,leng-1.2,7.2,'tile_granite',14.0)
  # Distinct Royal-Blue & Gold Railway Platform Landmark Gantries at 100% clear spans (u in -82, 0, 82)!
  if not far:
   for u_r in (-82, 0, 82):
    # Twin cobalt-steel & gold gantry piers strictly inside platform edges, clear of 5.27m catenary & L2 concourse!
    for sy in (-1,1):
     box(u_r,c+sy*2.55,z+.87,.48,.48,3.65,'navy',False)
     box(u_r,c+sy*2.55,z+4.52,.64,.64,.24,'gold')
    box(u_r,c,z+4.38,.52,5.8,.42,'cobalt')
    box(u_r,c,z+4.72,.44,4.8,.22,'goldtip')
    # Double-sided illuminated Railway Landmark Signboard (rail2 / rail3)
    box(u_r,c,z+3.35,.34,4.6,1.15,'navy')
    sign(u_r-.19,c,z+3.92,4.3,.98,title,-pi/2)
    sign(u_r+.19,c,z+3.92,4.3,.98,title,pi/2)
    sign(u_r,c-2.82,z+3.65,3.4,.95,title,0)
    sign(u_r,c+2.82,z+3.65,3.4,.95,title,pi)
    if near:
     lantern(u_r,c-2.1,z+3.95,.52,'palace')
     lantern(u_r,c+2.1,z+3.95,.52,'palace')
     box(u_r+4.5,c,z+.87,3.8,.95,.46,'wood',False)
 h=.42 if kind=='L1' else .87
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
 from architecture import linked_roof,lantern,lantern_string,timber_column
 group('07 • Covered transfers')
 for side in [-1,1]:
  west=side==-1
  # Extend west transfer flush to West Bus Gate (X=-64) and style each wing to match its regional district!
  stop=65 if west else 115
  span=stop-31
  x=side*(31+span/2)
  yw=-18.5
  r_tiles='tile_daiwa' if west else 'tile_jade_roof'
  r_trim='bronze' if west else 'celadon'
  r_soff='wood_bashu' if west else 'agate'
  r_wood='wood_bashu' if west else 'agate'
  l_st='red' if west else 'lotus'
  plan(x,yw,.18,span,7.25,'pearl')
  box(x,yw,4.67,span,7,.55,r_wood,False)
  linked_roof(x,yw,5.22,span+1.4,8.6,2.58,'EW',1.1,tiles=r_tiles,trim=r_trim,soffit=r_soff,ridge='edge',tip='gold')
  if not far:
   lantern_string((side*33,yw-3.6,4.9),(side*(stop-2),yw-3.6,4.9),max(4,int(span/7.5)),.75,l_st,.64)
  if near:
   for u in range(33,stop,8):
    for i in [-1,1]:timber_column(u*side,yw+3*i,.14,4.56,.28,False)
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
   box(111,y,4.68,6.9,8.96,.58,'agate')
   linked_roof(111,y,5.26,10,8.25,2.3,'NS',1.2,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
   for s in [-1,1]:timber_column(111+s*3,y,.2,4.5,.31,False)
   if near:lantern(111-2.7,y,3.7,.73,'lotus')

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
 from architecture import grand_column
 group(label)
 n=[32,24,16][lod]
 def pt(i,y):
  u=2*i/n-1
  return (width*u/2,y,eave+rise*(1-u*u)+2.7*u**12)
 # Fewer, thicker, monumental asymmetric columns (West = 青龙祥云高浮雕, East = 金凤牡丹莲纹高浮雕)!
 sparse_j={0, 3, 6, 10, 13, 16}
 for j in range(count+1):
  y=y0+(y1-y0)*j/count
  for i in range(n):
   a,b=pt(i,y),pt(i+1,y)
   beam(a,b,.94 if j%3==0 else .46,.92,'gold' if j in (0,count) else 'chrome')
   if j<count:
    yy=y0+(y1-y0)*(j+1)/count
    panel(a,b,pt(i+1,yy),pt(i,yy))
    if near and j%3==0:beam(a,pt(i+1,yy),.14,.15,'ice')
  if col_ys is None and j in sparse_j:
   for s in [-1,1]:
    # Colossal r=2.25m (4.5m dia) carved high-relief columns at X=+-194.0 (strictly inside +-200m & clear of West busway!)
    x=s*194.0
    grand_column(x,y,.0,eave-5.5,2.25,side=s)
    for q in [-1,1]:beam((x,y,eave-11),(s*(width/2),y+q*4.2,eave+2.7),1.8,1.6,'goldtip')
 if col_ys is not None:
  for y in col_ys:
   for s in [-1,1]:
    x=s*194.0
    grand_column(x,y,.0,eave-5.5,2.20,side=s)
    for q in [-1,1]:beam((x,y,eave-9.5),(s*(width/2),y+q*3.6,eave+2.7),1.6,1.5,'goldtip')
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
  for h,m in ((-.32,'gold'),(h_roof,'wood_bashu'),(h_roof+.28,'goldtip')):
   if open_roof_range and h>0:
    r0,r1=open_roof_range
    if a<r0:beam((u,a,z+h),(u,r0,z+h),.24,.24,m)
    if b>r1:beam((u,r1,z+h),(u,b,z+h),.24,.24,m)
   else:
    beam((u,a,z+h),(u,b,z+h),.24,.24,m)
  step=[8,16,32][lod]
  for y in np.arange(a,b,step):
   Y=min(y+step,b)
   if open_roof_range and Y>open_roof_range[0] and y<open_roof_range[1]:
    continue
   opening=any(y<Y0+3 and Y>Y0-3 for Y0 in olist)
   if opening:
    panel((u,y,z+h_roof),(u,Y,z+h_roof),(x,Y,z+h_roof+.75),(x,y,z+h_roof+.75))
    continue
   box(u,y,z,.24,.24,h_roof+.12,'wood_bashu')
   panel((u,y,z),(u,Y,z),(u,Y,z+h_roof-.1),(u,y,z+h_roof-.1))
   panel((u,y,z+h_roof),(u,Y,z+h_roof),(x,Y,z+h_roof+.75),(x,y,z+h_roof+.75))
   if not far:beam((u,y,z+h_roof),(x,y,z+h_roof+.75),.22,.22,'gold')
 pier_list=piers if piers is not None else [-100.5,-86,-37,-6,21.5,56,86,114,134]
 for y in pier_list:
  if y<a-1 or y>b+1:continue
  for s in [-1,1]:
   cloud_column(x+s*(w/2-.75),y,.0,z-slab_t,.52,'marble',False,'X',False)

def glasswalk_ramp(x,y0,z0,y1,z1,w=8.0):
 from architecture import cloud_column
 group('25 • Crystal bridge frames')
 beam((x,y0,z0-.53),(x,y1,z1-.53),w,1.06,'marble')
 for s in (-1,1):
  u=x+s*w/2
  for h,m in ((-.36,'gold'),(5.5,'wood_bashu'),(5.81,'goldtip')):
   beam((u,y0,z0+h),(u,y1,z1+h),.24,.24,m)
  panel((u,y0,z0),(u,y1,z1),(u,y1,z1+5.4),(u,y0,z0+5.4))
  panel((u,y0,z0+5.5),(u,y1,z1+5.5),(x,y1,z1+6.35),(x,y0,z0+6.35))
  for t in (.25,.5,.75):
   ym=y0+(y1-y0)*t;zm=z0+(z1-z0)*t
   box(u,ym,zm,.24,.24,5.65,'wood_bashu')
   beam((u,ym,zm+5.5),(x,ym,zm+6.35),.22,.22,'gold')
   cloud_column(x+s*(w/2-.75),ym,.0,zm-1.06,.52,'marble',False,'X',False)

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
 # L1 Bus Transitway Warm Amber-Terracotta Landmark Totems along south curb (Y = ROAD_Y - 8.4, Z = 0..5.2m)
 if not far:
  for bx in (-140, -68, 68, 140):
   by=ROAD_Y-8.4
   box(bx,by,.10,1.1,1.1,.85,'edge',False)
   box(bx,by,.95,.65,.65,3.85,'wall_minnan',False)
   box(bx,by,3.45,3.2,.42,1.25,'wall_minnan')
   sign(bx,by-.23,4.08,2.95,1.02,'bus',0)
   sign(bx,by+.23,4.08,2.95,1.02,'bus',pi)
   box(bx,by,4.80,1.2,1.0,.26,'gold')

def palace_supports():
 # Grounded imperial podiums and FEWER, THICKER monumental asymmetric high-relief columns under rear palace compounds (14/15/16).
 # West (X < 0) = 青龙祥云高浮雕巨柱; East (X > 0) = 金凤牡丹莲纹高浮雕巨柱!
 from architecture import grand_column
 group('19 • Grounded palace podiums and cloud-ear colonnade')
 # 1. Central rear palace (14: X in [-49.9, 49.8], Y in [-59.9, 20.5], Z_base = 63.42, rear pavilions Z_base = 70.22)
 box(0,-19,61.6,98,82,1.82,'cut')
 box(0,-19,61.2,99,83,.42,'gold')
 # Stepped masonry sub-podiums closing the 6.80m gap under 14's rear pavilions (trimmed to Y_max=14.4 -> clean stone stair terrace!)
 for sg in (-1,1):
  box(sg*25.63,1.4,63.42,33.6,26.0,6.80,'cut')
  box(sg*25.63,1.4,69.82,34.4,26.8,.40,'gold')
 # Grounded lower vermilion hall podium north of tram (Y in [-50, -4])
 box(0,-27,.0,88,44,18.0,'wine',False)
 box(0,-27,18.0,91,46,1.2,'marble',False)
 box(0,-27,19.2,92,47,.38,'gold',False)
 if not far:
  for u in range(-38,39,12):
   box(u,-49.2,1.8,4.2,.35,13.5,'window',False)
 # Halved density & doubled thickness: 6 monumental r=2.55m columns on central podium (3 West Dragon + 3 East Phoenix!)
 for x in (-42, 42):
  for y in (-46, -26, -6):
   grand_column(x,y,19.2,42.4,2.55,side=-1 if x<0 else 1)
 # Twin monumental full-height rear court columns framing the rear staircase court
 for sx in (-1,1):
  grand_column(sx*49.5,21.5,.0,61.6,2.25,side=sx)

 # 2. Western pagoda (15) & Eastern pavilion (16) rear compounds (|X| in [73..169], Y in [-95..-4], Z_base = 63.42)
 for s in (-1,1):
  cx=s*121
  box(cx,-49,61.6,96,90,1.82,'cut')
  box(cx,-49,61.2,97,91,.42,'gold')
  # Regional podium walls matching West Jin blue-brick & East Huizhou white plaster!
  box(cx,-28,.0,90,44,18.0,'wall_qingzhuan' if s<0 else 'wall_huizhou',False)
  box(cx,-28,18.0,93,46,1.2,'marble',False)
  box(cx,-28,19.2,94,47,.38,'gold',False)
  # 3 Grand high-span transfer beams bridging across the tram corridor (Y=-76..-48, Z=15.2..19.2, 10m clear above tram!)
  for u in (80, 121, 162):
   box(s*u,-62,15.2,4.4,28,4.0,'relief_granite')
   box(s*u,-62,14.8,4.8,28,.45,'gold')
  # Reduced from 20 skinny columns to 9 colossal r=2.45m carved high-relief columns per side!
  for u in (80, 121, 162):
   grand_column(s*u,-85,.0,61.6,2.50,side=s)
   for y in (-46,-8):
    grand_column(s*u,y,19.2,42.4,2.40,side=s)

def main_gate_paifang():
 # Towering 32m Monumental Granite & Carved Jade Five-Bay Six-Column Ceremonial Paifang at main entrance (X=0, Y=-296).
 # Anchored flush into front carved stone boundary walls at X=+-27.5, Y=-302; central 18.2m clear promenade unobstructed.
 from architecture import linked_roof,lantern,cloud,wind_chime
 group('28 • Symmetric wing cloisters and pavilions')
 y0=-296.0
 # Massive stepped dark-granite threshold plinths & return walls linking flush into front boundary wall (X=+-28.5, Y=-302)
 for s in (-1,1):
  box(s*19.2,y0,.10,18.2,5.6,1.15,'edge',False)
  box(s*19.2,y0,1.25,17.2,4.8,.65,'relief_granite',False)
  box(s*27.0,y0,.10,4.8,5.4,4.2,'edge',False)
  box(s*27.5,-299.0,.10,1.8,6.2,3.4,'edge',False)
  box(s*27.5,-299.0,3.50,2.2,6.4,.32,'celadon',False)

 # Six monumental carved flamed-granite columns with jade collar rings & traditional granite drum-stones (抱鼓石)
 # Central bay +-10.5m (H=24.2m), inner flanking +-19.0m (H=19.2m), outer flanking +-27.0m (H=14.8m)
 col_spec=[(10.5,24.2,1.52),(19.0,19.2,1.24),(27.0,14.8,1.08)]
 n_cyl=[12,8,4][lod]
 for s in (-1,1):
  for cx,ch,cr in col_spec:
   x=s*cx
   # Stepped dark & light granite Sumeru pedestal (须弥座)
   box(x,y0,.10,cr*3.0,cr*3.0,1.35,'edge',False)
   box(x,y0,1.45,cr*2.55,cr*2.55,1.15,'relief_granite',False)
   box(x,y0,2.60,cr*2.25,cr*2.25,.42,'celadon',False)
   # Traditional carved granite & jade drum-stones (抱鼓石) flanking front (-Y) and back (+Y) of each pillar
   if not far:
    for dy in (-1,1):
     box(x,y0+dy*(cr*1.55),.10,cr*.72,cr*1.35,2.45,'edge',False)
     cone(x,y0+dy*(cr*1.75),2.55,cr*.68,cr*.68,.85,'celadon',max(6,n_cyl))
   # Towering octagonal/fluted carved granite monolithic shaft with carved jade collar rings
   cone(x,y0,3.02,cr*1.04,cr*.92,ch-4.6,'relief_granite',n_cyl)
   if not far:
    for rz in (3.3, ch*.42, ch*.72, ch-2.1):
     cone(x,y0,rz,cr*1.12,cr*1.12,.38,'celadon',n_cyl)
    # Carved granite vertical relief ribs on front/back
    for dy in (-1,1):
     box(x,y0+dy*(cr*.96),3.4,cr*.28,cr*.18,ch-5.4,'edge',False)
   # Carved jade & granite corbel capital (柱头斗拱)
   box(x,y0,ch-1.6,cr*2.4,cr*2.1,.72,'agate')
   box(x,y0,ch-.88,cr*2.9,cr*2.4,.62,'celadon')
   box(x,y0,ch-.26,cr*3.2,cr*2.6,.32,'edge')

 # Central Grand Bay (X in [-10.5, +10.5]): Triple-tier Granite & Carved Jade Architraves + Openwork Jade Transom
 # Clear pedestrian headroom > 15.8m!
 box(0,y0,16.2,22.4,2.4,1.35,'edge')          # Lower granite tie-beam (大额枋)
 box(0,y0,17.55,22.0,1.9,1.85,'celadon')      # Carved jade openwork transom frieze (玉石透雕花板)
 if not far:
  for gx in (-7.2,-4.8,-2.4,0,2.4,4.8,7.2):
   box(gx,y0,17.65,.58,2.18,1.65,'jade')
   box(gx,y0,17.65,.22,2.30,1.45,'gold')
 box(0,y0,19.40,22.8,2.6,1.10,'relief_granite') # Upper granite lintel beam (平板枋)
 box(0,y0,20.50,23.2,2.8,.42,'celadon')       # Jade crowning molding

 # Prominent Elevated Grand Double-Sided Imperial Plaque (高悬大牌匾: 「蓝色大肥鱼站」) at Z = 22.6m (18.6m x 3.8m!)
 pz=22.6; pw=18.6; ph=3.75
 box(0,y0,pz-ph/2-.55,pw+1.8,2.3,ph+1.1,'edge')      # Outer dark granite heavy plaque surround
 box(0,y0,pz-ph/2-.32,pw+1.1,2.65,ph+.64,'celadon')  # Carved celadon jade inner frame
 box(0,y0,pz-ph/2-.16,pw+.56,2.86,ph+.32,'gold')     # Matte satin gold trim fillet
 sign(0,y0-1.46,pz,pw,ph,'plaque',0)                 # Front-facing grand plaque
 sign(0,y0+1.46,pz,pw,ph,'plaque',pi)                # Rear-facing grand plaque

 # Central Double-Tier Grand Carved Jade & Granite Pavilion Roof (crowning at Z ~ 32.5m!)
 linked_roof(0,y0,24.8,25.2,9.2,3.6,'EW',2.4,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
 box(0,y0,27.0,16.8,4.6,2.1,'celadon')               # Upper carved jade clerestory lantern neck
 box(0,y0,27.4,15.6,4.9,1.3,'edge')                  # Dark granite carved inset band
 linked_roof(0,y0,28.8,19.2,7.2,3.4,'EW',2.1,tiles='tile_jade_roof',trim='gold',soffit='agate',ridge='edge',tip='gold')

 # Inner & Outer Flanking Bays: Granite lintels, Jade openwork transoms, Cloud brackets & Jade Ceremonial Roofs
 for s in (-1,1):
  # Inner flanking bay (X = +-14.75, columns at 10.5 & 19.0)
  box(s*14.75,y0,14.6,9.4,2.0,1.05,'edge')
  box(s*14.75,y0,15.65,9.0,1.65,1.45,'celadon')
  box(s*14.75,y0,17.10,9.6,2.2,.95,'relief_granite')
  box(s*14.75,y0,18.05,9.8,2.4,.35,'jade')
  linked_roof(s*14.75,y0,19.4,11.6,7.6,3.1,'EW',1.8,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
  # Outer flanking bay (X = +-23.0, columns at 19.0 & 27.0)
  box(s*23.0,y0,11.4,8.8,1.8,.95,'edge')
  box(s*23.0,y0,12.35,8.4,1.5,1.25,'celadon')
  box(s*23.0,y0,13.60,9.0,2.0,.85,'relief_granite')
  linked_roof(s*23.0,y0,15.0,11.2,6.8,2.6,'EW',1.5,tiles='tile_jade_roof',trim='celadon',soffit='agate',ridge='edge',tip='gold')
  # Carved jade cloud-scroll brackets (雀替), hanging palace lanterns & bronze eave wind chimes!
  if not far:
   cloud(s*9.2,y0-1.25,15.2,4.2,2.4,-s,'celadon')
   cloud(s*11.8,y0-1.15,13.8,3.2,1.9,s,'celadon')
   cloud(s*17.8,y0-1.10,13.8,3.0,1.8,-s,'celadon')
   cloud(s*20.2,y0-1.05,10.8,2.8,1.7,s,'celadon')
   for lx,lz in [(10.5,14.8),(19.0,13.2),(27.0,10.2)]:
    lantern(s*lx,y0-2.1,lz,1.08,'palace')
   if near:
    for wx_c,wz_c in [(12.6,24.6),(9.6,28.6),(20.4,19.2),(28.4,14.8)]:
     wind_chime(s*wx_c,y0-3.4,wz_c,1.15)

def symmetric_wings():
 # Regional Chinese Outer Architectural Frame at X=+-166:
 # - West (s = -1): Bashu / Jin Dark-Cedar & Slate Cloister + Octagonal Pavilions + Red Lanterns
 # - East (s = +1): Huizhou White-Plaster Ma-Tou-Qiang & Slate Cloister + Octagonal Pavilions + Jiangnan Lanterns
 from architecture import linked_roof,pagoda_storey,lantern,cloud_column,matouqiang,wind_chime
 group('28 • Symmetric wing cloisters and pavilions')
 for s in (-1,1):
  wx=s*166
  is_east=s>0
  col_mat='wood_bashu'
  roof_mat='tile_daiwa'
  l_style='jiangnan' if is_east else 'red'
  box(wx,-224,.11,7.6,104,.22,'marble',False)
  tiled_plan(wx,-224,.34,6.2,102,'tile_promenade',10.0)
  linked_roof(wx,-224,5.55,106,9.4,2.8,'NS',1.55,tiles=roof_mat,trim='edge' if is_east else 'bronze',soffit='wood_bashu',ridge='edge',tip='ivory' if is_east else 'gold')
  if is_east:
   # Huizhou stepped Horse-Head Gables flanking East cloister ends!
   for gy in (-274,-174):
    matouqiang(wx,gy,.33,8.6,6.8,1)
  for y in range(-272,-174,16):
   for d in (-1,1):
    cloud_column(wx+d*3.0,y,.33,5.2,.32,col_mat,False,'X',False)
   if near and (y//16)%2==0:lantern(wx,y,4.25,.82,l_style)
  # 2. Four corner octagonal belvedere pavilions at (+-166, -286) and (+-166, -162) — West = Jin Slate, East = Lingnan Jade!
  for cy in (-286,-162):
   n=[8,8,6][lod]
   cone(wx,cy,.12,7.8,7.4,.65,'marble',n)
   cone(wx,cy,.77,6.6,6.6,.28,'cut',n)
   for j in range(8 if not far else 4):
    a=j*tau/(8 if not far else 4)+pi/8
    cloud_column(wx+5.6*cos(a),cy+5.6*sin(a),1.05,4.6,.34,'wood_bashu' if not is_east else 'celadon',False,'X',False)
   p_roof='tile_jade_roof' if is_east else 'tile_daiwa'
   cone(wx,cy,5.65,8.4,5.4,1.8,p_roof,n)
   if not far:
    cone(wx,cy,7.45,4.2,4.2,2.1,'wall_huizhou' if is_east else 'wall_qingzhuan',n)
    cone(wx,cy,9.55,6.2,.9,3.0,p_roof,n)
    cone(wx,cy,12.55,.9,.16,2.0,'gold',n)
    for j in range(4):
     a=j*tau/4+pi/4
     lantern(wx+6.2*cos(a),cy+6.2*sin(a),4.6,.74,'lotus' if is_east else 'red')
     if near:wind_chime(wx+8.1*cos(a),cy+8.1*sin(a),5.55,.95)
  # 3. Symmetric arrival avenue marble border strips, lantern plinths & festive catenary lantern strings (X=+-46, Y=-286..-186).
  for y in range(-286,-186,25):
   box(s*46,y,.13,4.2,4.2,.38,'marble',False)
   if not far:festival_post(s*46,y,6.8,True,'palace')
  if not far:
   from architecture import lantern_string
   # Longitudinal festoon strings linking the arrival avenue posts + diagonal welcome garlands from the 32m Paifang!
   for y0_s in (-286,-261,-236,-211):
    lantern_string((s*46,y0_s,6.9),(s*46,y0_s+25,6.9),5,1.0,'palace' if s>0 else 'red',.66)
   lantern_string((s*27.0,-296,13.6),(s*46,-286,7.0),5,1.25,'palace',.76)
 # Overhead celebratory palace lantern strings spanning the grand central arrival promenade (strictly clear of Y=-257 wayfinding pylons!)
 if not far:
  from architecture import lantern_string
  for y_av in (-284,-242,-212):
   for sx_p in (-1,1):box(sx_p*16,y_av,7.0,.18,.18,1.5,'bronze',False)
   lantern_string((-16,y_av,8.4),(16,y_av,8.4),7,1.05,'palace',.68)
 main_gate_paifang()

def escalator(a,b,covered=False,roof_style='imperial'):
 from architecture import STYLE_THEMES,lantern
 group('26 • Escalators')
 p=np.array(a);q=np.array(b);v=q-p
 L=np.linalg.norm(v[:2]);u=v[:2]/L;w=np.array([-u[1],u[0],0])
 def at(t,s=0,h=0):return tuple(p+v*t+w*s+[0,0,h])
 for side in [-1,1]:
  f=side*1.24
  beam(at(0,f,-.04),at(1,f,-.14),2.44,.22,'edge')
  if not far:
   N=int(L/(.44 if near else 1.2))
   for i in range(N):
    def step(t,h):return [at(t,f+j,h) for j in (-1,1)]
    a0=i/N;a1=(i+1)/N;rise=v[2]/N
    L0,R0=step(a0,.07);L1,R1=step(a1,.07-rise)
    quad(L0,L1,R1,R0,'relief_granite')
    L2,R2=step(a1,.07)
    quad(L1,R1,R2,L2,'goldtip' if near else 'marble')
  # Warm traditional dark-rosewood & satin-gold balustrades (replaces jarring industrial steel & neon cyan!)
  for s in (-1,1):
   r=f+s*1.12
   beam(at(0,r,1.06),at(1,r,1.06),.20,.20,'gold')
   beam(at(0,r,.24),at(1,r,.24),.24,.34,'rosewood')
   panel(at(0,r,.38),at(1,r,.38),at(1,r,1.00),at(0,r,1.00))
 for P in (p,q):box(P[0],P[1],P[2]-.16,5.1,5.1,.16,'marble')
 # Traditional ascending pitched tile canopy (古建天梯游廊顶) so exterior escalators harmonize seamlessly with the palaces!
 if covered:
  th=STYLE_THEMES.get(roof_style,STYLE_THEMES['imperial'])
  rmat=th['roof'] if near else th['roof_far']
  h_eave=3.95; h_ridge=5.15; half_w=2.95
  for sg in (-1,1):
   quad(at(0,sg*half_w,h_eave),at(1,sg*half_w,h_eave),at(1,0,h_ridge),at(0,0,h_ridge),rmat)
   quad(at(1,sg*half_w,h_eave-.22),at(0,sg*half_w,h_eave-.22),at(0,0,h_ridge-.20),at(1,0,h_ridge-.20),th['soffit'])
   beam(at(0,sg*half_w,h_eave-.08),at(1,sg*half_w,h_eave-.08),.26,.28,th['trim'])
   beam(at(0,sg*2.42,h_eave-.32),at(1,sg*2.42,h_eave-.32),.26,.34,th['wood'])
  beam(at(0,0,h_ridge+.12),at(1,0,h_ridge+.12),.34,.30,th['tip'])
  n_post=max(3,int(L/9.0))
  for ip in range(n_post+1):
   t=ip/n_post
   for sg in (-1,1):
    px,py,pz=at(t,sg*2.42,0)
    box(px,py,pz-.10,.26,.26,h_eave-.18,th['wood'],False)
   if near and 0<ip<n_post and ip%2==1:
    lx,ly,lz=at(t,0,h_ridge-1.15)
    lantern(lx,ly,lz,.52,th['lantern'])

def gallery(x,y,length,axis,style='huizhou'):
 from architecture import linked_roof,lantern,STYLE_THEMES
 th=STYLE_THEMES.get(style,STYLE_THEMES['huizhou'])
 group('22 • Vermilion garden cloisters')
 ns=axis=='NS'
 box(x,y,.11,7 if ns else length,length if ns else 7,.16,'ivory',False)
 linked_roof(x,y,5.4,length+1,9,2.6,axis,1.55,tiles=th['roof'],trim=th['trim'],soffit=th['soffit'],ridge=th['ridge'],tip=th['tip'])
 for s in [-1,1]:
  gstep=[12,18,36][lod]
  for idx_u,u in enumerate(np.linspace(-length/2+1,length/2-1,max(2,int(length/gstep)+1))):
   X=x+(3*s if ns else u);Y=y+(u if ns else 3*s)
   box(X,Y,.26,.42,.42,5.25,th['wood'])
   if near:
    box(X,Y,4.3,.82,.82,.42,th['trim'])
    box(X,Y,.29,.67,.67,.7,'marble')
    if s==1 and idx_u%2==1:
     lantern(x if ns else X, Y if ns else y, 4.15, .72, th['lantern'])

def garden():
 group('21 • Moon garden')
 tiled_plan(0,102,.116,360,158,'tile_garden',16.0)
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
  gallery(156*s,96.5,138,'NS','huizhou' if s>0 else 'bashu')
  gallery(s*121,11,34,'NS','lingnan' if s>0 else 'jin')
 for y in [28,103,165]:gallery(0,y,312,'EW','lingnan' if y==103 else 'huizhou')
 gallery(0,96.5,138,'NS','minnan')
 # Romantic Jiangnan & lotus catenary lantern strings draped across the Moon Garden courtyards!
 if not far:
  from architecture import lantern_string
  for s in (-1,1):
   for gy in (62,140):
    lantern_string((s*4,gy,5.8),(s*58,gy,5.8),7,1.15,'jiangnan' if s>0 else 'lotus',.66)
    lantern_string((s*66,gy,5.8),(s*152,gy,5.8),9,1.40,'lotus' if s>0 else 'red',.66)
 group('23 • Garden promenades')
 for x in [-62,62]:
  tiled_plan(x,103,.19,5.6,150,'tile_promenade',10.0)

def sky_lanterns():
 # Ultra-crisp HD 3D Chinese Kongming Sky Lanterns (高清竹骨曲面孔明灯) strictly inside 400x608x154.46m & vault-clear!
 if far:return
 from architecture import lathe,rod
 group('33 • Floating sky lanterns')
 rng=np.random.default_rng(2026090)
 target=60 if near else 24
 placed=0; tries=0
 while placed<target and tries<600:
  tries+=1
  zone=placed%4
  if zone==0:    # Forecourt arrival sky (above Granite/Jade Paifang & plaza)
   lx=float(rng.uniform(-160,160)); ly=float(rng.uniform(-270,-174)); lz=float(rng.uniform(54,135))
  elif zone==1:  # Moon Garden sky (between main palace vault and rail canopy)
   lx=float(rng.uniform(-162,162)); ly=float(rng.uniform(44,166)); lz=float(rng.uniform(50,135))
  elif zone==2:  # Rail Canopy sky (high above L2/L3 trains)
   lx=float(rng.uniform(-155,155)); ly=float(rng.uniform(178,248)); lz=float(rng.uniform(86,137))
  else:          # High flanks clear above the central Jade Vault curve
   sx=-1 if rng.random()<0.5 else 1
   lx=sx*float(rng.uniform(118,172)); ly=float(rng.uniform(-158,32))
   u=abs(lx)/186.0
   z_vault=106.0+48.0*(1.0-u*u)+2.7*(u**12)
   z_lo=max(116.0,z_vault+9.0)
   if z_lo>=139.0:continue
   lz=float(rng.uniform(z_lo,140.0))
  sc=float(rng.uniform(1.12,1.68))
  n_seg=16 if near else 8
  mat_body=('silk','ember','lantern')[placed%3]
  # Silky-smooth 7-ring curved ovoid bell silk-paper dome with smooth normals (authentic warm glowing Kongming silhouette!)
  prof=[(.50*sc,0.0),(.76*sc,.34*sc),(.98*sc,.78*sc),(1.08*sc,1.26*sc),(.96*sc,1.76*sc),(.62*sc,2.14*sc),(.18*sc,2.30*sc)]
  lathe(lx,ly,lz,prof,mat_body,n_seg,cap_bot=False,cap_top=True,smooth=True)
  # Crisp circular dark-bamboo bottom rim hoop (底部竹圈)
  lathe(lx,ly,lz-.08*sc,[(.48*sc,0.0),(.55*sc,.06*sc),(.50*sc,.13*sc)],'wood_bashu',n_seg,False,False,smooth=True)
  if near:
   # 4 sculpted dark-bamboo structural meridian ribs hugging the paper dome + crossed wire fuel cradle!
   for k in range(4):
    a=k*tau/4+pi/4; ca,sa=cos(a),sin(a)
    rpts=[(lx+(r+.025*sc)*ca,ly+(r+.025*sc)*sa,lz+dz) for r,dz in prof]
    rod(rpts,.036*sc,'wood_bashu',4)
   beam((lx-.48*sc,ly,lz+.02*sc),(lx+.48*sc,ly,lz+.02*sc),.035*sc,.035*sc,'bronze')
   beam((lx,ly-.48*sc,lz+.02*sc),(lx,ly+.48*sc,lz+.02*sc),.035*sc,.035*sc,'bronze')
  # Dual-layer glowing inner candle flame & warm amber halo core
  cone(lx,ly,lz+.05*sc,.34*sc,.10*sc,.48*sc,'ember',8,True)
  if near:cone(lx,ly,lz+.09*sc,.16*sc,.04*sc,.30*sc,'light',6,True)
  # Delicate fluttering crimson prayer/wish tag (祈福红签) beneath the lantern
  box(lx,ly,lz-.58*sc,.06*sc,.26*sc,.42*sc,'lacquer',False)
  placed+=1

def palace_stair():
 # Redesigned Zero-Conflict Imperial Tiered Garden Staircase (层台叠阁御阶):
 # - Flights placed cleanly at Y=16.8 & Y=21.0: strictly NORTH of 14's rear sub-podium (Y_max=14.4) AND strictly SOUTH of Y=28 cloister (Y_min=23.5)!
 # - Eliminates ALL skinny matchstick red/white pillars; uses solid carved stone piers + curved tile-roof viewing pavilions on major landings!
 from architecture import linked_roof,lantern,wind_chime
 group('30 • Palace garden staircase')
 # Central Z=43.21m upper switchback terrace + grounded solid carved stone masonry arch piers + traditional viewing pavilion!
 box(0,18.9,42.35,10.0,9.6,.86,'marble')
 box(0,18.9,42.25,10.4,10.0,.24,'gold')
 for sx in (-1,1):
  box(sx*3.6,18.9,.10,2.2,3.4,42.25,'relief_granite',False)
  box(sx*3.6,18.9,.10,2.8,4.0,1.6,'edge',False)
  box(sx*3.6,18.9,41.2,2.8,4.0,1.15,'marble',False)
 for sx in (-1,1):
  for sy in (-1,1):
   box(sx*4.2,18.9+sy*3.9,43.21,.44,.44,5.4,'lacquer',False)
 box(0,18.9,48.6,10.2,9.2,.42,'rosewood')
 linked_roof(0,18.9,49.02,12.8,11.6,3.4,'EW',1.65,tiles='tiles',trim='gold',soffit='wine',ridge='bronze',tip='goldtip')
 if not far:
  for sx in (-1,1):lantern(sx*4.6,23.2,47.6,.72,'palace')

 for s in (-1,1):
  def landing(x,y,z,w,d):
   box(s*x,y,z-.72,w,d,.72,'marble')
   box(s*x,y,z-.84,w+.24,d+.24,.18,'gold')
  # Top stone portal terrace cleanly meeting 14's Z=63.42m north apron (strictly clear of Y_max=14.4 sub-podium!)
  landing(45,16.8,63.42,8.0,6.2)
  # Mid Z=23.0m viewing landing + bridge tie to X=+-60 skywalk!
  landing(45,18.9,23.0,8.0,10.2)
  landing(53.0,18.9,23.0,8.4,6.0)
  # Lower Z=11.635m switchback landing
  landing(15,18.9,11.635,7.6,10.2)
  # Ground marble arrival court cleanly facing the Y=28 Moon Garden cloister
  box(s*45,21.2,.12,8.4,6.2,.18,'marble',False)

  # Solid carved stone masonry support piers under Z=63.42, Z=23.0 & Z=11.635 landings (ZERO skinny matchsticks!)
  for px,py,pz,pw in [(46.8,16.8,62.6,2.1),(46.8,19.8,22.2,2.0),(13.2,18.9,10.9,1.9)]:
   box(s*px,py,.10,pw,pw,pz-.10,'relief_granite',False)
   box(s*px,py,.10,pw+.6,pw+.6,1.2,'edge',False)
   box(s*px,py,pz-.8,pw+.5,pw+.5,.8,'marble',False)

  # Twin traditional regional viewing pavilions crowning the Z=23.0m mid-landings & Z=63.42m top stair gate portals!
  st_roof='tile_daiwa' if s<0 else 'tile_jade_roof'
  st_trim='bronze' if s<0 else 'celadon'
  st_soff='wood_bashu' if s<0 else 'agate'
  for lx_p,ly_p,lz_p in [(45,18.9,23.0),(45,16.8,63.42)]:
   for dx_p in (-3.2,3.2):
    for dy_p in (-2.4,2.4):
     box(s*(lx_p+dx_p),ly_p+dy_p,lz_p,.40,.40,4.8,'wood_bashu',False)
   box(s*lx_p,ly_p,lz_p+4.8,8.0,6.2,.38,'wood_bashu')
   linked_roof(s*lx_p,ly_p,lz_p+5.18,10.2,8.4,2.6,'EW',1.35,tiles=st_roof,trim=st_trim,soffit=st_soff,ridge='edge',tip='gold')
   if not far:
    lantern(s*lx_p,ly_p+3.2,lz_p+4.2,.68,'red' if s<0 else 'lotus')
    if near:wind_chime(s*(lx_p+4.6),ly_p+3.6,lz_p+4.9,.9)

  def flight(start,end,y,top,base):
   a=s*start;b=s*end
   ends=sorted([(a,top),(b,base)])
   def edge(x,z,side,lower):return (x,y+2.3*side,max(.1,z-(.94 if lower else .025)))
   cross=[[edge(x,z,d,l) for d,l in [(-1,1),(1,1),(1,0),(-1,0)]] for x,z in ends]
   p,q=cross
   face(p[::-1],'ivory');face(q,'ivory')
   for i in range(4):quad(p[i-1],p[i],q[i],q[i-1],'ivory')
   if far:return
   n=round((top-base)/(.19 if near else .55))
   def step(i,dy,j):return (a+(b-a)*i/n,y+dy,top+(base-top)*j/n)
   for i in range(n):
    u,v=sorted([step(i,-2.3,i)[0],step(i+1,-2.3,i)[0]])
    plan((u+v)/2,y,step(i,0,i)[2],v-u,4.6,'ivory')
    q=[step(i+1,-2.3,i+1),step(i+1,2.3,i+1),step(i+1,2.3,i),step(i+1,-2.3,i)]
    face(q if b>a else q[::-1],'cut')
   for dy in [-2.24,2.24]:
    for h,m,width in [(.15,'marble',.42),(1.22,'gold',.22),(.72,'rosewood',.16)]:
     beam((a,y+dy,top+h),(b,y+dy,base+h),width,width,m)
    for t in np.linspace(0,1,round(abs(b-a)/2.4)+1):
     box(a+(b-a)*t,y+dy,top+(base-top)*t,.20,.20,1.22,'marble')
  # Clean non-overlapping switchback flights at Y=16.8 (upper) & Y=21.0 (lower)!
  flight(41,4.8,16.8,63.42,43.21)
  flight(4.8,41,21.0,43.21,23.0)
  flight(41,18.6,16.8,23.0,11.635)
  flight(18.6,41,21.0,11.635,.27)
  if not far:
   for x,y,z in [(45,19.8,63.42),(45,13.9,23.0),(45,23.9,23.0),(15,13.9,11.635),(15,23.9,11.635)]:
    for h,m in [(.6,'rosewood'),(1.25,'gold')]:box(x*s,y,z+h,7.6,.22,.18,m)
    for dx in [-3.4,0,3.4]:box(x*s+dx,y,z,.22,.22,1.3,'marble')
 for y in [14.2,23.6]:
  box(0,y,43.21,9.6,.24,1.22,'marble')
  box(0,y,44.43,9.8,.30,.16,'gold')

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
 vault(175,296,368,43,26,10,'18 • Rail canopy ribs',col_ys=[174,232,292])
 corridor('L1',-62)
 # Alternating horizontally staggered L2 (+12m) & L3 (+24m) rail corridors
 for y in RAIL_L2:corridor('L2',y)
 for y in RAIL_L3:corridor('L3',y)
 elevated_roads()
 garden();palace_stair();precinct();symmetric_wings();sky_lanterns()
 # Anti-clipping skywalks strictly inside the open |X| in [52..70] canyon, plus dedicated separate L2 (X=+-38) & L3 (X=+-60) concourses!
 for s in [-1,1]:
  # Main skywalk from palace canyon to garden (X=+-60, Z=23m; open-topped in transfer bay Y in [-106,-56]) + grounded ramp up to L3 concourse (Z=32m)
  glasswalk(60*s,-106,134,23,piers=[-100.5,-86,-42,-6,21.5,56,86,114,134],w=8.0,h_roof=5.5,open_ys=[-106,-62,-34,16,28],open_roof_range=(-106,-56))
  glasswalk_ramp(60*s,134,23,174,32,w=8.0)
  # Dedicated L3 Glass Concourse (X=+-60, Z=32.0m, flush with 60*s ramp!) serving L3 staggered islands (Y=232, 280)
  glasswalk(60*s,174,291.5,32,piers=[174.5,197.9,220,244,268,290.5],w=8.0,h_roof=5.5,open_ys=[178,*RAIL_L3])
  # Dedicated L2 Glass Concourse (X=+-38, Z=17.6m, slab_t=0.52 -> soffit 17.08m > 17.0m!) serving L2 staggered islands (Y=208, 256)
  glasswalk(38*s,174,267.5,17.6,piers=[174.5,197.9,220,244,266.5],w=7.0,h_roof=3.4,open_ys=[178,*RAIL_L2])
  # Dedicated access escalator from Moon Garden up to L2 Glass Concourse (with traditional regional roof canopy!)
  r_st='jin' if s<0 else 'huizhou'
  escalator((38*s,136,.24),(38*s,174,17.6),covered=True,roof_style=r_st)
  # Forecourt & garden escalators styled as traditional covered Chinese ascending corridors (云梯游廊)!
  escalator((60*s,-151.5,.18),(60*s,-108.5,23),covered=True,roof_style=r_st)
  box(60*s,-107.2,22.4,9.6,5.6,.68,'marble')
  escalator((4*s,-62,.33),(55.5*s,-62,23))
  escalator((66.8*s,74,.24),(66.8*s,28,23),covered=True,roof_style=r_st)
  box(64.5*s,26,22.4,8.6,5.6,.68,'marble')
  # Dedicated L2 concourse -> L2 platforms (Y=208, 256)
  for y in RAIL_L2:escalator((12*s,y,12.87),(34.5*s,y,17.6))
  # Dedicated L3 concourse -> L3 platforms (Y=232, 280)
  for y in RAIL_L3:escalator((24*s,y,24.87),(56.0*s,y,32.0))
  # Side-by-side non-overlapping switchback escalators strictly inside open canyon (|X| in [54.75..65.25])
  escalator((57.2*s,-103,23),(57.2*s,-62,43.7))
  box(60*s,-59.5,43.1,11.6,6.8,.68,'marble')
  escalator((62.8*s,-62,43.7),(62.8*s,-103,64.57))
  # Traditional Enclosed Multi-Tier Transfer Pavilion Towers & Mid-Level Connecting Galleries (ZERO skinny teal pipes!)
  group('29 • Gallery transfer towers')
  th_t=A.STYLE_THEMES['jin' if s<0 else 'lingnan']
  t_col='relief_granite' if s<0 else 'marble'
  # Upper Z=64m Covered Traditional Transfer Hall seamlessly linking front & rear elevated palaces!
  box(60*s,-70,63.95,11.2,74,.65,'marble')
  box(60*s,-70,63.75,11.6,74.4,.22,'gold')
  for u in (-1,1):
   beam((60*s+u*5.2,-106,65.6),(60*s+u*5.2,-34,65.6),.28,.28,'gold')
   beam((60*s+u*5.2,-106,69.8),(60*s+u*5.2,-34,69.8),.46,.42,th_t['wood'])
   for yy in (-104,-86,-68,-50,-36):
    box(60*s+u*5.2,yy,64.6,.46,.46,5.2,th_t['wood'],False)
  A.linked_roof(60*s,-70,70.2,76,13.6,3.8,'NS',1.8,tiles=th_t['roof'],trim=th_t['trim'],soffit=th_t['soffit'],ridge=th_t['ridge'],tip=th_t['tip'])
  if not far:
   for u in (-1,1):
    A.lantern_string((60*s+u*5.8,-104,69.6),(60*s+u*5.8,-36,69.6),7,1.1,th_t['lantern'],.75)
  # Mid-height Z=43.7m switchback traditional viewing pavilion canopy framing the escalator turn!
  A.linked_roof(60*s,-59.5,48.8,13.8,9.2,2.6,'EW',1.3,tiles=th_t['roof'],trim=th_t['trim'],soffit=th_t['soffit'],ridge=th_t['ridge'],tip=th_t['tip'])
  # Solid grounded carved stone corner piers (replaces skinny 0.80m teal pipes!) + Z=23m & Z=64m Covered Connecting Bridges locking 10 <-> 29 <-> 12!
  for y in [-106,-34]:
   for dx in (-5.6,5.6):
    box(60*s+dx,y,.0,2.2,2.2,64.0,t_col,False)
    box(60*s+dx,y,.0,2.9,2.9,1.8,'edge',False)
    for rz in (22.2,43.0,63.2):box(60*s+dx,y,rz,2.8,2.8,.85,'gold',False)
   for z in [23,64]:
    box(60*s,y,z-.62,13.2,6.8,.62,'marble')
   for z_br in (23.0, 64.0):
    box(56.25*s,y,z_br-.55,45.5,6.4,.62,'marble')
    for side in [-1,1]:
     beam((34.0*s,y+3.0*side,z_br+1.35),(78.5*s,y+3.0*side,z_br+1.35),.24,.28,'gold')
     beam((34.0*s,y+3.0*side,z_br+4.95),(78.5*s,y+3.0*side,z_br+4.95),.38,.36,th_t['wood'])
     for bx in (38,48,60,72):
      box(bx*s,y+3.0*side,z_br,.38,.38,4.95,th_t['wood'],False)
    A.linked_roof(56.25*s,y,z_br+5.25,47.0,8.2,2.5,'EW',1.25,tiles=th_t['roof'],trim=th_t['trim'],soffit=th_t['soffit'],ridge=th_t['ridge'],tip=th_t['tip'])
    if not far and y==-106:
     A.lantern_string((36*s,y-3.6,z_br+4.7),(76*s,y-3.6,z_br+4.7),5,.95,th_t['lantern'],.70)
 meshes.pop('L2 • Train projections',None)
 meshes.pop('L3 • Train projections',None)
 return dict(meshes)
def shell(name):
 return not name.startswith(('B','Crystal')) and 'Guide rails' not in name
