"""Vermilion hall and wave sheds for Whale Bay, in local metres."""
from math import pi,sin,cos,sqrt,tau
import station as S
from station import box,beam,cone,face,quad,plan,sign,group
from mathutils import Vector

def rod(points,r,mat,n=4,axis=(0,1,0)):
 """One section per node, shared corners along a path."""
 old=None
 pts=[Vector(p) for p in points]
 for i,p in enumerate(pts):
  v=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
  a=v.cross(Vector(axis))
  if a.length<.001:a=v.cross(Vector((1,0,0)))
  a.normalize();b=v.cross(a)
  sec=[tuple(p+r*(a*cos(j*tau/n)+b*sin(j*tau/n))) for j in range(n)]
  if old is not None:
   for j in range(n):quad(old[j-1],old[j],sec[j],sec[j-1],mat)
  old=sec
def frieze(x,y,z,width,height,material):
 box(x,y,z-height/2,width,.48,height,material)
def lantern(x,y,z,s):
 if S.far:return
 n=6 if S.near else 4
 cone(x,y,z-.43*s,.47*s,.73*s,.38*s,'lantern',n,False)
 cone(x,y,z-.05*s,.73*s,.5*s,.76*s,'lantern',n)
 if S.near:
  for h in [-.49,.68]:cone(x,y,z+h*s,.51*s,.51*s,.1*s,'goldtip',n)
  box(x,y,z-1.26*s,.13*s,.13*s,.83*s,'silk',False)
 box(x,y,z+.78*s,.085,.085,.55*s,'bronze',False)

def roof(x,y,z,w,d,rise,turn,main=False):
 """Concave glazed hip with corner kick, gold arrises and a luminous soffit."""
 W=w*.5;D=d*.5;R=W*.58
 U=[20 if main else 12,8,5][S.lod]
 V=[5,3,2][S.lod]
 def point(side,u,q,lift=0):
  reach=W-(W-R)*q
  depth=D*(1-q)
  curl=turn*abs(u)**4.5*(1-q)**2.6
  return (x+u*reach,y+side*depth,z+rise*(q*.34+.66*q*q)+curl+lift)
 def hip(s,t,q,lift=0):return point(t,s,q,lift)
 for s in [-1,1]:
  # Front and rear tiled slopes with raised swept corners
  for i in range(U):
   l=-1+2*i/U;h=-1+2*(i+1)/U
   for j in range(V):
    a=j/V;b=(j+1)/V
    pts=[point(s,l,a),point(s,h,a),point(s,h,b),point(s,l,b)]
    face(pts if s<0 else pts[::-1],'tiles' if S.near else 'clay')
   for down,up,mat in ([(-1.22,-.68,'rosewood'),(-.68,-.47,'goldtip'),(-.47,-.16,'agate'),(-.16,.11,'gold')] if S.near else [(-.9,.12,'gold')]):
    p=[point(s,l,0,down),point(s,h,0,down),point(s,h,0,up),point(s,l,0,up)]
    face(p if s<0 else p[::-1],mat)
   if not S.far:
    p=[point(s,l,0,-1.22),point(s,h,0,-1.22),(x+h*W*.8,y+s*D*.55,z-1.6),(x+l*W*.8,y+s*D*.55,z-1.6)]
    face(p[::-1] if s<0 else p,'wine')
   if S.near:
    # round drip tiles, a brass bead at every second run
    if s<0:
     px,py,pz=point(s,(l+h)/2,0)
     box(px,py-.13,pz-.69,.43,.28,.43,'goldtip')
  if not S.far:
   rod([point(s,2*i/U-1,0,-.82) for i in range(U+1)],.083,'arc')
  # Tiled hip faces taper into the ridge. Winding is outward at each end.
  sides=[6,3,2][S.lod]
  def lateral(t,q,k=0):
   return (x+s*(W-(W-R)*q),y+D*t*(1-q),z+rise*(.34*q+.66*q*q)+turn*abs(t)**4.5*(1-q)**2.6+k)
  for j in range(V):
   a=j/V;b=(j+1)/V
   for k in range(sides):
    u=-1+2*k/sides;v=-1+2*(k+1)/sides
    p=[lateral(u,a),lateral(v,a),lateral(v,b)]
    if j<V-1:p.append(lateral(u,b))
    face(p if s==1 else p[::-1],'tiles' if S.near else 'clay')
    if j==0:
     p=[lateral(u,0,-1.22),lateral(v,0,-1.22),lateral(v,0,.08),lateral(u,0,.08)]
     face(p if s==1 else p[::-1],'gold')
  for t in [-1,1]:
   # A broad moulded ridge and raised gilt chiwen at each eave corner
   rod([hip(s,t,i/V,.2) for i in range(V+1)],.39 if main else .29,'goldtip',5,axis=(0,0,1))
   if not S.far:
    base=Vector(hip(s,t,0,.18))
    pts=[tuple(base+Vector((s*u,t*u*.45,h))) for u,h in [(0,0),(.8,.22),(1.26,.7),(1.62,1.9)]]
    rod(pts,.29,'goldtip',5)
    if S.near:
     for j in range(1,5):
      a,b,c=hip(s,t,j*.098,.35)
      cone(a,b,c,.29,.14,.66 if j==1 else .45,'gold',6)
      cone(a,b,c+(.66 if j==1 else .45),.18,0,.22,'goldtip',5)
 # Crown cap and sweeping ridge-end ornaments
 box(x,y,z+rise-.17,R*2+.8,1,.59,'bronze')
 box(x,y,z+rise+.42,R*2+1.1,.75,.28,'goldtip')
 for s in [-1,1]:
  if not S.far:
   end=[(x+s*(R+u),y,z+rise+h) for u,h in [(-2.2,.52),(-.55,.94),(.04,1.86),(.41,2.65),(1.16,2.93)]]
   rod(end,.51,'gold',6)
   rod([(a,b-.47,c) for a,b,c in end],.12,'arc',4)
   if S.near:cone(x+R*s,y,z+rise+.62,.86,.5,1.19,'goldtip',8)
 if main:
  cone(x,y,z+rise+.55,1,.46,1.18,'gold',8)
  cone(x,y,z+rise+1.73,.46,0,2.02,'goldtip',8)

def timber_column(x,y,z,h,r,finest):
 n=[10 if finest else 7,6,4][S.lod]
 box(x,y,z,2.6*r,2.6*r,.54*r,'marble',False)
 cone(x,y,z+.53*r,1.26*r,1.06*r,.81*r,'cut',n)
 cone(x,y,z+1.34*r,r,.88*r,h-1.34*r,'marble',n)
 if S.far:return
 # Fine relief is concentrated on large showcase columns; small repeated
 # gallery posts retain the carved marble texture without redundant geometry.
 if S.near and finest:
  for j in range(4):
   a=j*tau/4
   rod([(x+(r*.91)*cos(a),y+(r*.91)*sin(a),z+1.7*r),(x+(r*.83)*cos(a),y+(r*.83)*sin(a),z+h-.9*r)],.07*r,'ivory',4)
  if h>4:cloud(x-r*.69,y-r*.96,z+h*.39,r*1.38,min(h*.27,r*2.25),1,'ivory')
 for i in [1.42*r,h-.8*r]:
  cone(x,y,z+i,r*1.065,1.07*r,.36*r,'gold',n)
 if S.near:
  for i in [1.86*r,h-1.09*r]:
   cone(x,y,z+i,1.025*r,1.025*r,.12*r,'goldtip',n)
  # stacked bracket set
  for j in range(3 if finest else 2):
   a=z+h-.14+j*.57
   box(x,y-.16*j,a,2.5*r+j*1.32,1.76*r,.54,'lacquer' if j!=1 else 'agate')
   for s in [-1,1]:
    box(x+s*(.88*r+j*.62),y-.4*j,a+.28,.56,.97*r+.5*j,.5,'gold' if j==1 else 'rosewood')
def cloud(x,y,z,length,h,sg=1,mat='ivory'):
 # Raised, bevelled ruyi/cloud scroll with a gilt return.
 def pt(a,b,dy=0):return (x+sg*a*length,y+dy,z+b*h)
 Q=[(0,-.27),(.13,-.37),(.32,-.21),(.49,.08),(.6,.1),(.67,.29),(.78,.39),(.88,.36),(.94,.23),(.93,.09),(.87,.015),(.82,.04),(.82,.15)]
 rod([pt(a,b) for a,b in Q],h*.086,mat,5)
 rod([pt(a,-.16+b*.91,.045) for a,b in Q[:9]],h*.042,'goldtip',4)
 rod([pt(a,b) for a,b in [(.21,-.27),(.17,.03),(.24,.27),(.35,.33),(.42,.22),(.4,.06),(.32,.055)]],h*.072,mat,5)

def cloud_y(x,y,z,length,h,sg=1,mat='ivory'):
 # Raised ruyi/cloud scroll oriented along the Y axis for 4-way column cloud-ear capitals.
 def pt(a,b,dx=0):return (x+dx,y+sg*a*length,z+b*h)
 Q=[(0,-.27),(.13,-.37),(.32,-.21),(.49,.08),(.6,.1),(.67,.29),(.78,.39),(.88,.36),(.94,.23),(.93,.09),(.87,.015),(.82,.04),(.82,.15)]
 rod([pt(a,b) for a,b in Q],h*.086,mat,5,axis=(1,0,0))
 rod([pt(a,-.16+b*.91,.045) for a,b in Q[:9]],h*.042,'goldtip',4,axis=(1,0,0))

def cloud_column(x,y,z0,h,r=1.15,shaft='marble',ears=True,ear_axes='XY',detail=True):
 """Cylindrical carved cloud-relief column with traditional cloud-ear (云耳) capitals."""
 if h<=.2:return
 if S.far:
  cone(x,y,z0,r*1.12,r*.98,h,shaft,4,lid=False)
  return
 n=[12,6,4][S.lod]
 base_h=min(1.6,h*.14,r*1.35)
 cap_h=min(1.1,h*.10,r*.95)
 cone(x,y,z0,r*1.45,r*1.28,base_h*.55,'cut',max(6,n//2))
 cone(x,y,z0+base_h*.55,r*1.22,r*1.04,base_h*.45,'marble',n)
 if not S.far:
  cone(x,y,z0+base_h-.06,r*1.12,r*1.12,min(.24,r*.24),'gold',n)
 shaft_z=z0+base_h
 shaft_h=max(.2,h-base_h-cap_h)
 cone(x,y,shaft_z,r,r*.94,shaft_h,shaft,n)
 if S.near and detail and shaft_h>6.0:
  step=max(11.0,r*8.5)
  z_ring=shaft_z+step*.65
  while z_ring<shaft_z+shaft_h-2.0:
   cone(x,y,z_ring,r*1.08,r*1.08,.26,'ivory',n)
   cone(x,y,z_ring+.26,r*1.04,r*1.04,.16,'gold',n)
   z_ring+=step
  for k in range(4):
   a=k*tau/4
   box(x+r*.95*cos(a),y+r*.95*sin(a),shaft_z+.5,.13*r,.13*r,shaft_h-1.0,'ivory',False)
 cap_z=z0+h-cap_h
 cone(x,y,cap_z,r*.98,r*1.28,cap_h*.58,'goldtip',n)
 cone(x,y,cap_z+cap_h*.58,r*1.32,r*1.42,cap_h*.42,'marble',max(6,n//2))
 if ears and not S.far and h>3.8:
  ez=cap_z-min(1.5,r*1.25)
  el=min(3.2,r*2.4)
  eh=min(1.9,r*1.45)
  if S.near:
   for sg in (-1,1):
    if 'X' in ear_axes:cloud(x+sg*r*.84,y,ez,el,eh,sg,'ivory')
    if 'Y' in ear_axes:cloud_y(x,y+sg*r*.84,ez,el,eh,sg,'ivory')
  else:
   # Lightweight sculpted cloud-ear brackets for LOD1 (keeps silhouette under budget)
   if 'X' in ear_axes:box(x,y,ez,r*2+el*1.5,r*.65,eh*.55,'ivory')
   if 'Y' in ear_axes:box(x,y,ez,r*.65,r*2+el*1.5,eh*.55,'ivory')
def opening(x,y,z,w,h):
 """The main carved white-stone arch runs in front of the timber hall."""
 group('11 • Jade cloud portal')
 for s in [-1,1]:
  u=x+s*(w*.5+1.42)
  box(u,y,z,3.28,3.32,h-1,'marble',False)
  for k,r,t,m in [(0,4.5,.8,'cut'),(.8,4,.5,'marble'),(1.3,3.6,.27,'gold'),(h-3.72,3.8,.59,'cut'),(h-3.14,4.3,.47,'goldtip')]:
   box(u,y,z+k,r,r,t,m)
  if not S.far:
   box(u,y-1.69,z+1.85,2.22,.18,h-5.81,'celadon')
   for t in [-1,1]:
    box(u+t*1.2,y-1.76,z+1.68,.19,.18,h-5.31,'ivory')
   if S.near:
    for j in range(3):
     cloud(u-1.05*s,y-1.84,z+3.4+2.87*j,2.19,2.56,s)
 # A moon gate cut from stone, with separately modelled front and soffit
 n=[28,16,8][S.lod]
 def arch(i,off=0,dy=0):
  a=pi*i/n
  return (x-(w*.5+off*.38)*cos(a),y-1.5+dy,z+h-5.5+(3.18+off)*sin(a))
 for i in range(n):
  p=arch(i);q=arch(i+1)
  quad(p,q,(q[0],q[1],z+h-.9),(p[0],p[1],z+h-.9),'marble')
  quad(q,p,arch(i,0,3),arch(i+1,0,3),'cut')
 if not S.far:
  for off,r,m in [(.12,.25,'ivory'),(.55,.14,'agate'),(.87,.15,'goldtip')]:
   rod([arch(i,off,-.14) for i in range(n+1)],r,m,6)
  if S.near:
   for s in [-1,1]:cloud(x+s*4.9,y-1.9,z+h-2.12,5.8,2.6,s,'celadon')
 box(x,y,z+h-1.33,w+9.25,4.52,1.45,'marble')
 box(x,y,z+h+.12,w+10,4.76,.32,'gold')
 # Tablet with carved jade inlay and calligraphic station name
 frieze(x,y-2.4,z+h-.02,17.7,4.97,'ivory')
 frieze(x,y-2.68,z+h-.02,17.2,4.6,'agate')
 frieze(x,y-2.92,z+h-.02,16.88,4.22,'goldtip')
 sign(x,y-3.17,z+h-.02,16.43,3.91,'plaque')
 if S.near:
  for s in [-1,1]:cloud(x+s*8.8,y-2.64,z+h-.44,5.48,1.88,s)
def facade(x,y,z,w,h,num,large=False):
 # Red post-and-beam bays and warm diamond lattice soffits.
 spacing=w/num
 box(x,y+1.25,z,w+1,2.5,h,'rosewood',False)
 for j in range(num):
  cx=x-w*.5+(j+.5)*spacing
  if large and abs(cx-x)<8:
   box(cx,y-.22,z,spacing-.12,.5,h*.76,'tint')
   if not S.far:
    sign(cx,y-.52,z+h*.5,spacing-.3,h*.53,'screen')
    for s in [-1,1]:box(cx+spacing*.28*s,y-.58,z,.21,.18,h*.83,'gold')
  else:
   box(cx,y-.3,z+.21,spacing-.49,.42,h*.77,'wine')
   if not S.far:
    sign(cx,y-.53,z+h*.48,spacing-.86,h*.53,'screen')
    for s in [-1,1]:box(cx+spacing*.447*s,y-.58,z+.65,.2,.3,h*.72,'gold')
   if S.near:
    box(cx,y-.56,z+.84,spacing-.4,.34,.2,'goldtip')
    if j%2==0:lantern(cx,y-2.86,z+h-3.56,.99)
 for i in range(num+1):
  u=x-w*.5+spacing*i
  if large and abs(u-x)<11:continue
  timber_column(u,y-2.26,z,h-1.6,1 if large else .71,large)
 for dz,dy,m in [(0,.94,'lacquer'),(.94,.41,'goldtip'),(1.35,.45,'agate')]:
  box(x,y-2.03,z+h-1.75+dz,w+3.55,2.45,dy,m)
 if not S.far:
  for j in range(num):
   cx=x-w*.5+(j+.5)*spacing
   if S.near:
    box(cx,y-3.29,z+h-1.69,spacing*.79,.18,.79,'teal')
    for s in [-1,1]:
     box(cx+s*.33*spacing,y-3.43,z+h-1.6,.18,.18,.62,'gold')
    box(cx,y-3.43,z+h-1.58,.48,.19,.51,'goldtip')

def terrace(x,y,z,w,steps):
 for j in range(steps):
  box(x,y+j*.63,z+.188*j,w-j*.48,.65,.189,'marble' if j%2==0 else 'ivory',False)
 for s in [-1,1]:
  for v in [w/2-1.2,w*.225]:
   p=x+s*v
   beam((p,y-.32,z+.26),(p,y+steps*.63,z+.26+.188*steps),.7,.44,'cut')
   beam((p,y-.32,z+.92),(p,y+steps*.63,z+.92+.188*steps),.42,.21,'marble')
   if S.near:
    for k in range(0,steps,2):
     box(p,y+.63*k,z+.188*k,.45,.45,1.02,'marble',False)
     cone(p,y+.63*k,z+1.02+.188*k,.34,.14,.32,'celadon',6)
def balustrade(x,y,z,w,d):
 # Continuous carved stone balcony, open galleries on each storey.
 step=4.5 if S.near else 7.0
 for sg in (-1,1):
  yy=y+sg*d*.5
  box(x,yy,z,w,.40,.26,'marble')
  box(x,yy,z+1.22,w,.40,.23,'ivory')
  if not S.far:
   nw=max(3,int(w/step))
   for i in range(nw+1):
    xx=x-w/2+i*w/nw
    box(xx,yy,z,.41,.43,1.45,'cut')
    if S.near and i%2==0:cone(xx,yy,z+1.45,.28,.13,.28,'celadon',6)
  xx=x+sg*w*.5
  box(xx,y,z,.4,d,.26,'marble')
  box(xx,y,z+1.22,.4,d,.23,'ivory')
  if not S.far:
   nd=max(2,int(d/step))
   for i in range(nd+1):
    yy=y-d/2+i*d/nd
    box(xx,yy,z,.41,.43,1.45,'cut')

def side_walls(x,y,z,w,d,h,cols=5,theme='wine'):
 if S.far:return
 # A rear and two side elevations are fully glazed and framed, not plain blocks.
 for sg in [-1,1]:
  xx=x+sg*w/2
  for i in range(cols):
   yy=y-d/2+(i+.5)*d/cols
   box(xx+sg*.08,yy,z+.6,.25,d/cols-.65,h*.73,theme)
   if not S.far:
    sign(xx+sg*.23,yy,z+h*.46,d/cols-1.03,h*.62,'screen',pi/2*sg)
    box(xx+sg*.33,yy+d/cols*.45,z+.55,.48,.28,h*.72,'gold')
  for i in range(cols+1):
   timber_column(xx+sg*.98,y-d/2+i*d/cols,z,h-1.0,.55,False)
  box(xx,y,z+h-1.15,1.5,d+1.2,.66,'agate')
  box(xx,y,z+h-.49,1.65,d+1.35,.28,'gold')
 for i in range(cols):
  xx=x-w/2+(i+.5)*w/cols
  box(xx,y+d/2+.11,z+.55,w/cols-.65,.25,h*.72,'wine')
  if not S.far:sign(xx,y+d/2+.29,z+h*.45,w/cols-1,h*.62,'screen',pi)
 for i in range(cols+1):
  timber_column(x-w/2+i*w/cols,y+d/2+1.12,z,h-1.0,.55,False)

def hall_tier(x,y,z,w,d,h,rise,turn,bays,main=False,rail=True):
 # Masonry cornice and a deep timber gallery around each rectangular hall.
 box(x,y,z-.64,w+4.4,d+4.2,.64,'cut')
 box(x,y,z,w,d,h-1.12,'lacquer',False)
 if S.far:
  box(x,y-d/2-.14,z+.48,w-.9,.78,h*.70,'wine')
  box(x,y-d/2-.26,z+h-.95,w+1.4,.70,.64,'gold')
 else:facade(x,y-d/2-.03,z,w-.6,h,bays,main)
 side_walls(x,y,z,w,d,h, max(3,bays-2))
 if rail and not S.far:balustrade(x,y,z+.02,w+4,d+4)
 box(x,y,z+h-.5,w+1.45,d+1.5,.64,'rosewood')
 roof(x,y,z+h,w+10.8,d+9.0,rise,turn,main)

def oct_ring(x,y,z,r,n=8,phase=pi/8):
 return [(x+r*cos(phase+i*tau/n),y+r*sin(phase+i*tau/n),z) for i in range(n)]

def oct_frustum(x,y,z,r1,r2,h,mat):
 a=oct_ring(x,y,z,r1);b=oct_ring(x,y,z+h,r2)
 for i in range(8):quad(a[i],a[(i+1)%8],b[(i+1)%8],b[i],mat)
 for i in range(8):face(((x,y,z+h),b[i],b[(i+1)%8]),mat)

def pagoda_roof(x,y,z,r,rise,curl):
 # Eight folded glazed eaves, vertical hip ridges and a tapered roof ring.
 n=8;V=[5,3,2][S.lod];U=[7,4,2][S.lod]
 def pt(i,t,q,lift=0):
  a=pi/8+i*tau/n;b=a+tau/n
  # concave radial profile with corners lifted above each eave mid-point
  R=r*(1-.48*q);k=(1-q)**2
  u=(1-t)*cos(a)+t*cos(b);v=(1-t)*sin(a)+t*sin(b)
  return (x+R*u,y+R*v,z+rise*(.27*q+.73*q*q)+curl*k*abs(2*t-1)**3+lift)
 for i in range(n):
  for j in range(U):
   t=j/U;u=(j+1)/U
   for k in range(V):
    q=k/V;p=(k+1)/V
    quad(pt(i,t,q),pt(i,u,q),pt(i,u,p),pt(i,t,p),'tiles' if S.near else 'clay')
   quad(pt(i,t,0,-1.03),pt(i,u,0,-1.03),pt(i,u,0,.05),pt(i,t,0,.05),'gold')
   if not S.far:
    quad(pt(i,u,0,-1.03),pt(i,t,0,-1.03),pt(i,t,.16,-1.03),pt(i,u,.16,-1.03),'wine')
  rod([pt(i,0,k/V,.2) for k in range(V+1)],.31,'goldtip',5)
  if not S.far:
   a=Vector(pt(i,0,0,.15));v=(a-Vector((x,y,a.z))).normalized()
   rod([tuple(a+v*t+Vector((0,0,h))) for t,h in [(0,0),(.6,.25),(1.2,1.1),(1.8,2.1)]],.28,'goldtip',5)
 oct_frustum(x,y,z+rise-.37,r*.53,r*.49,.65,'bronze')
 oct_frustum(x,y,z+rise+.28,r*.50,r*.48,.28,'goldtip')

def pagoda_storey(x,y,z,r,h,rise,curl,upper=False):
 oct_frustum(x,y,z-.52,r+2.5,r+2.2,.52,'cut')
 oct_frustum(x,y,z,r,r-.28,h-.3,'rosewood')
 a=oct_ring(x,y,z,r)
 for i in range(8):
  p=Vector(a[i]);q=Vector(a[(i+1)%8]);v=q-p
  angle=__import__('math').atan2(v.y,v.x)
  center=(p+q)*.5;out=Vector((center.x-x,center.y-y,0)).normalized()
  b=center+out*.25
  if not S.far:
   sign(b.x,b.y,z+h*.48,v.length*.78,h*.66,'screen',angle)
   if S.near:lantern(b.x+out.x*.75,b.y+out.y*.75,z+h*.72,.79)
  if not S.far:timber_column(p.x,p.y,z,h-1,.7 if r>15 else .48,False)
  if not S.far:
   b0=p+out*1.65;b1=q+out*1.65
   beam(tuple(b0+Vector((0,0,.3))),tuple(b1+Vector((0,0,.3))),.32,.28,'marble')
   beam(tuple(b0+Vector((0,0,1.3))),tuple(b1+Vector((0,0,1.3))),.26,.28,'gold')
   if S.near:
    for j in range(1,5):
     c=b0.lerp(b1,j/5);box(c.x,c.y,z,.23,.23,1.3,'ivory')
 pagoda_roof(x,y,z+h,r+4,rise,curl)
 if upper:
  cone(x,y,z+h+rise+.5,1.25,.78,1.5,'gold',10)
  cone(x,y,z+h+rise+2,.78,.16,3.1,'goldtip',10)

def sky_gallery(x1,x2,y,z):
 # Real continuous elevated timber deck; long corridor roof and repeated post
 # bays trace both links, above the L3 platform envelope, never in track space.
 mid=(x1+x2)/2;length=x2-x1;D=8.4
 box(mid,y,z-.68,length,D+.75,.68,'rosewood')
 box(mid,y,z,length,D,.22,'cut')
 box(mid,y,z+.22,length,D-.9,.16,'marble')
 for sg in (-1,1):
  yy=y+sg*D/2
  box(mid,yy,z+.24,length,.50,.46,'lacquer')
  box(mid,yy,z+1.55,length,.46,.24,'gold')
  box(mid,yy,z+5.65,length,.72,.66,'rosewood')
  box(mid,yy,z+6.31,length,.82,.25,'goldtip')
  count=max(3,round(length/6.7))
  for j in range(count+1):
   xx=x1+j*length/count
   if S.far:box(xx,yy,z+.38,.75,.75,5.2,'marble')
   else:timber_column(xx,yy,z+.38,5.2,.42,False)
   if not S.far and j<count:
    nx=x1+(j+1)*length/count
    box((xx+nx)/2,yy,z+.68,nx-xx-.6,.24,.7,'wine')
    if S.near:
     for k in range(1,5):box(xx+(nx-xx)*k/5,yy,z+.61,.18,.22,.95,'gold')
     for shift in [.42,-.42]:
      beam((xx+.45,yy,z+4.7+shift),(nx-.45,yy,z+4.7-shift),.14,.18,'agate')
    lantern((xx+nx)/2,yy+sg*.7,z+4.6,.75)
 # Each continuous roof slope has a curved cross section and raised end eaves.
 N=[32,14,7][S.lod];V=[6,4,2][S.lod]
 def p(i,j,sg,lift=0):
  t=i/N;q=j/V
  return (x1-1.5+t*(length+3),y+sg*(D/2+1.15)*(1-q),z+6.65+3.0*(.28*q+.72*q*q)+1.15*abs(2*t-1)**7*(1-q)**2+lift)
 for sg in (-1,1):
  for i in range(N):
   for j in range(V):
    v=[p(i,j,sg),p(i+1,j,sg),p(i+1,j+1,sg),p(i,j+1,sg)]
    face(v if sg<0 else v[::-1],'tiles' if S.near else 'clay')
   v=[p(i,0,sg,-.65),p(i+1,0,sg,-.65),p(i+1,0,sg,.1),p(i,0,sg,.1)]
   face(v if sg<0 else v[::-1],'gold')
  if not S.far:rod([p(i,0,sg,-.38) for i in range(N+1)],.09,'arc')
 box(mid,y,z+9.58,length+3.6,.65,.39,'bronze')
 box(mid,y,z+9.97,length+3.6,.53,.26,'goldtip')
 for xx in (x1,x2):
  roof(xx,y,z+7.1,10.4,12.2,2.5,1.64)

def linked_roof(cx,cy,z,length,width,rise,axis='EW',curl=2.7,tiles='tiles'):
 """A broad pavilion roof, rotated without changing the shared world coordinates.
 The eave rectangle is closed by two side hips; overlapping adjoining roof fields
 form a real connected upper envelope rather than a narrow footbridge.
 """
 U=max(8,int(length/[3.7,9,19][S.lod]))
 V=[7,4,2][S.lod]
 W=length/2;D=width/2;R=W-max(3.5,min(W*.24,D*.72))
 def world(u,v,h):return (cx+u,cy+v,h) if axis=='EW' else (cx-v,cy+u,h)
 def pt(s,u,q,off=0):
  return world(u*(W-(W-R)*q),s*D*(1-q),z+rise*(.28*q+.72*q*q)+curl*abs(u)**8*(1-q)**2.7+off)
 def end(s,u,q,off=0):
  return world(s*(W-(W-R)*q),D*u*(1-q),z+rise*(.28*q+.72*q*q)+curl*abs(u)**8*(1-q)**2.7+off)
 mat=tiles if S.near else 'clay'
 for sg in (-1,1):
  for j in range(U):
   a=2*j/U-1;b=2*(j+1)/U-1
   for k in range(V):
    q=k/V;r=(k+1)/V
    pts=[pt(sg,a,q),pt(sg,b,q),pt(sg,b,r),pt(sg,a,r)]
    face(pts if sg<0 else pts[::-1],mat)
   quad(pt(sg,a,0,-1.15),pt(sg,b,0,-1.15),pt(sg,b,0,.08),pt(sg,a,0,.08),'gold')
   if not S.far:
    quad(pt(sg,b,0,-1.15),pt(sg,a,0,-1.15),pt(sg,a,.13,-1.15),pt(sg,b,.13,-1.15),'wine')
  if not S.far:rod([pt(sg,2*j/U-1,0,-.72) for j in range(U+1)],.12,'arc')
  M=[10,5,3][S.lod]
  for k in range(V):
   q=k/V;r=(k+1)/V
   for j in range(M):
    a=2*j/M-1;b=2*(j+1)/M-1
    pts=[end(sg,a,q),end(sg,b,q),end(sg,b,r)]
    if k<V-1:pts.append(end(sg,a,r))
    face(pts if sg>0 else pts[::-1],mat)
    if k==0:quad(end(sg,a,0,-1.15),end(sg,b,0,-1.15),end(sg,b,0,.08),end(sg,a,0,.08),'gold')
  for t in [-1,1]:
   rod([pt(sg,t,k/V,.22) for k in range(V+1)],.40,'goldtip',5)
   if not S.far:
    a=Vector(pt(sg,t,0,.22));b=Vector(world(t*(W+1.65),sg*(D+.85),a.z+2.25))
    rod([tuple(a),tuple(a.lerp(b,.55)+Vector((0,0,-.18))),tuple(b)],.31,'goldtip',5)
 a=world(-R,0,z+rise+.22);b=world(R,0,z+rise+.22)
 beam(a,b,.96,.64,'bronze')
 beam(world(-R-.4,0,z+rise+.78),world(R+.4,0,z+rise+.78),.51,.32,'goldtip')
 if not S.far:
  for sg in [-1,1]:
   rod([world(sg*(R+u),0,z+rise+h) for u,h in [(-2.2,.55),(-.65,.85),(.0,1.72),(.6,2.7),(1.5,3.0)]],.47,'gold',6)
 if S.near:
  # Continuous gilt bead rhythm under the eave reinforces the covered roof line.
  for sg in [-1,1]:
   for j in range(max(4,int(length/3))):
    a=pt(sg,2*(j+.5)/max(4,int(length/3))-1,0,-.83)
    box(*a,.38,.38,.36,'goldtip')

def tall_pier(x,y,z,top,r=1.12):
 # White veined marble, carved lotus socle, flutes and auspicious cloud relief.
 h=top-z;N=[16,10,6][S.lod]
 box(x,y,z,4.4*r,4.4*r,1.18,'cut')
 box(x,y,z+1.18,3.6*r,3.6*r,.52,'marble')
 cone(x,y,z+1.70,1.68*r,1.12*r,1.12,'ivory',N)
 cone(x,y,z+2.82,1.07*r,.86*r,h-4.73,'marble',N,False)
 cone(x,y,top-1.91,.87*r,1.42*r,.94,'ivory',N)
 box(x,y,top-.97,3.40*r,3.40*r,.55,'marble')
 box(x,y,top-.42,3.65*r,3.65*r,.42,'ivory')
 if S.far:return
 for j in range(8 if S.near else 4):
  a=j*tau/(8 if S.near else 4)
  rod([(x+1.01*r*cos(a),y+1.01*r*sin(a),z+3.4),(x+.83*r*cos(a),y+.83*r*sin(a),top-2.4)],.095*r,'ivory',4)
 for z0 in [z+3.1,z+h*.27,z+h*.52,z+h*.77,top-2.4]:
  cone(x,y,z0,1.09*r,1.09*r,.34,'cut',N)
  cone(x,y,z0+.34,1.12*r,1.10*r,.25,'ivory',N)
 if S.near:
  for f in [.12,.48,.82]:
   zz=z+h*f;rr=r*(1.04-.17*f)
   cloud(x-.82*rr,y-.97*rr,zz,1.64*rr,min(4.6,r*2.1),1,'ivory')
   if f==.12:cloud(x+.82*rr,y+.97*rr,zz,1.64*rr,min(4.6,r*2.1),-1,'ivory')
  for j in range(8):
   a=j*tau/8
   rod([(x+1.55*r*cos(a),y+1.55*r*sin(a),z+1.76),(x+1.26*r*cos(a+.20),y+1.26*r*sin(a+.20),z+2.35),(x+1.08*r*cos(a),y+1.08*r*sin(a),z+2.83)],.11*r,'marble',5)

def grand_link(x1,x2,y,z):
 """Broad elevated timber palace street, not a narrow footbridge."""
 length=x2-x1;mid=(x1+x2)/2;D=25.6
 box(mid,y,z-.68,length,D+.8,.68,'rosewood')
 box(mid,y,z,length,D,.22,'cut')
 box(mid,y,z+.22,length,D-.95,.16,'marble')
 for sg in [-1,1]:
  yy=y+sg*D/2
  box(mid,yy,z+.35,length,.72,.48,'lacquer')
  box(mid,yy,z+1.7,length,.57,.25,'gold')
  box(mid,yy,z+9.0,length,1.25,1.12,'rosewood')
  box(mid,yy,z+10.12,length,1.48,.45,'agate')
  count=max(4,round(length/6))
  for j in range(count+1):
   xx=x1+j*length/count
   if S.far:box(xx,yy,z+.38,1.25,1.25,8.35,'marble')
   else:timber_column(xx,yy,z+.38,8.35,.68,False)
   if j<count and not S.far:
    nx=x1+(j+1)*length/count
    box((xx+nx)/2,yy,z+.73,nx-xx-1.2,.24,.77,'wine')
    if S.near:
     for k in range(1,5):
      box(xx+(nx-xx)*k/5,yy,z+.75,.22,.23,.96,'gold')
     for a in [-1,1]:
      beam((xx+.8,yy,z+7.3+a*.44),(nx-.8,yy,z+7.3-a*.44),.21,.21,'agate')
    lantern((xx+nx)/2,yy+sg*.72,z+6.5,1.0)
 # Row of interior columns provides a multi-bay hall rather than a floating slab.
 if not S.far:
  for j in range(1,5):
   xx=x1+length*j/5
   for yy in [y-4.3,y+4.3]:
    timber_column(xx,yy,z+.38,8.5,.60,False)
   beam((xx,y-D/2,z+9.0),(xx,y+D/2,z+9.0),.72,.65,'rosewood')
 linked_roof(mid,y,z+10.5,length+8,D+10,9.2,'EW',3.5)

def deck_link(p,q,width=15.4):
 # Real broad continuous upper deck including mild ramps between +45.28
 # and +46.58 m. Network CSV marks these as conceptual editor walk nodes.
 a=Vector(p);b=Vector(q);d=(b-a)
 v=Vector((-d.y,d.x,0)).normalized()
 beam(tuple(a-Vector((0,0,.55))),tuple(b-Vector((0,0,.55))),width+.62,.85,'rosewood')
 beam(tuple(a-Vector((0,0,.107))),tuple(b-Vector((0,0,.107))),width,.21,'marble')
 for sg in (-1,1):
  u=v*sg*(width/2-.28)
  beam(tuple(a+u+Vector((0,0,.21))),tuple(b+u+Vector((0,0,.21))),.45,.36,'wine')
  beam(tuple(a+u+Vector((0,0,1.42))),tuple(b+u+Vector((0,0,1.42))),.41,.24,'gold')
  if not S.far:
   N=max(4,int(d.length/3))
   for i in range(N+1):
    c=a.lerp(b,i/N)+u;box(c.x,c.y,c.z,.39,.39,1.5,'marble')
def upper_concourse():
 group('13 • Jade skybridges')
 for x,y in [(-104,52),(0,49.7),(104,45.5)]:
  deck_link((x,y,45.28),(x,79.0,46.58),17.5)
 deck_link((-66.8,100,46.58),(-31.2,100,46.58),21)
 deck_link((31.2,100,46.58),(66.8,100,46.58),21)

def palace_compounds():
 # Each district contains more than one building: a west pagoda court, a
 # central imperial hall precinct, and an east multi-pavilion court.
 group('14 • Imperial rear palace compound')
 # Broad central secondary hall and higher pavilion share the roof podium.
 box(0,100,45.3,64,45,.86,'cut')
 box(0,100,46.16,62,43,.42,'marble')
 hall_tier(0,97,46.58,58,30,12.0,9.4,3.6,9,True)
 hall_tier(0,97,65.4,36,20.0,10.1,8.0,3.8,7,True)
 for sg in (-1,1):
  x=sg*22
  hall_tier(x,133,50.8,27,22,7.8,6.0,2.7,5)
  hall_tier(x,133,63.5,18,15.5,6.3,5.3,2.7,3)
  # broad roofed colonnade joining rear pavilions into the central precinct.
  linked_roof(x,113,57.8,30,18,5.6,'NS',2.4)
 group('15 • Western pagoda compound')
 # The octagonal front tower is joined to a twin lower octagonal courtyard
 # and a lower gate hall; differentiated skyline, shared terrace, linked roofs.
 box(-105,97,45.3,78,41,.86,'cut')
 box(-105,97,46.16,76,39,.42,'marble')
 hall_tier(-104,111,46.58,56,22,9,6.1,2.9,9)
 for x,y,r in [(-128,83,13.8),(-81,84,15.2)]:
  pagoda_storey(x,y,46.9,r,9.3,5.2,2.3)
  pagoda_storey(x,y,61.1,r*.76,8.1,4.9,2.0,True)
 linked_roof(-104,85,54.7,48,15.5,5.2,'EW',2.25)
 linked_roof(-104,65,56.0,39,24,6.8,'NS',2.7)
 group('16 • Eastern pavilion compound')
 # Stepped Song-inspired halls, twin watch towers and a rear ceremonial court.
 box(105,97,45.3,78,41,.86,'cut')
 box(105,97,46.16,76,39,.42,'marble')
 hall_tier(105,110,46.58,58,24,10.5,7.3,3.2,9)
 hall_tier(105,110,64.4,32,17,8.6,6.7,3.0,5)
 for x,y in [(81,84),(129,84)]:
  hall_tier(x,y,46.9,23,25,9.8,6.1,3.2,5)
  hall_tier(x,y,63.2,14.4,15.6,8.1,5.4,2.2,3)
  linked_roof(x,100,56.6,29,17,5.6,'NS',2.1)
 linked_roof(104,65,56.5,39,25,7.2,'NS',2.6)

def roof_level(x,y):
 W=155.0;D=95.0;R=W-min(W*.24,D*.72)
 u=abs(x);v=abs(y-63)
 qy=max(0,min(1,1-v/D));qx=max(0,min(1,(W-u)/(W-R)))
 if qy<=qx:
  q=qy;ratio=u/max(1,W-(W-R)*q)
 else:
  q=qx;ratio=v/max(1,D*(1-q))
 return 77.0+32.0*(.28*q+.72*q*q)+5.0*min(1,ratio)**8*(1-q)**2.7

def clock_disc(x,y,z,r,thick,mat,n=64):
 # Cylinder axis along Y, so the grand clock faces the entrance.
 p=[(x+r*cos(i*tau/n),y-thick/2,z+r*sin(i*tau/n)) for i in range(n)]
 q=[(a,y+thick/2,c) for a,_,c in p]
 for i in range(n):
  j=(i+1)%n;quad(p[i],q[i],q[j],p[j],mat)
  face([(x,y-thick/2,z),p[i],p[j]],mat)
  face([(x,y+thick/2,z),q[j],q[i]],mat)
def clock_ring(x,y,z,r,R,mat,n=64):
 for i in range(n):
  a=i*tau/n;b=(i+1)*tau/n
  def pt(t,d):return (x+d*cos(t),y,z+d*sin(t))
  quad(pt(a,r),pt(a,R),pt(b,R),pt(b,r),mat)
def imperial_clock():
 # The stone clock is mounted above the entrance eave, with a roof-integrated
 # masonry pedestal and a large Chinese gold calligraphy station plaque.
 n=[80,40,20][S.lod]
 x=0;y=-32.1;z=91.6
 box(0,-27.4,77.5,28,11.2,1.5,'marble')
 box(0,-28.8,79,23,8.4,2.4,'cut')
 # Extend only the back into the anchor. The face stays ahead of the plinth.
 clock_disc(x,y+.35,z,13.4,3.2,'marble',n)
 clock_disc(x,y-1.28,z,11.6,.30,'ivory',n)
 clock_ring(x,y-1.46,z,11.45,12.66,'goldtip',n)
 clock_ring(x,y-1.48,z,10.35,10.55,'gold',n)
 clock_ring(x,y-1.49,z,12.88,13.2,'cut',n)
 # Draw marks and hands in the XZ plane so their visible width is
 # independent of angle. A generic horizontal beam swaps width and depth.
 def stroke(a,start,end,width,depth,thickness,mat):
  def corners(d):
   return [(x+t*cos(a)-w*sin(a),y-d,z+t*sin(a)+w*cos(a))
           for t,w in [(start,-width/2),(end,-width/2),(end,width/2),(start,width/2)]]
  front=corners(depth);back=corners(depth-thickness)
  face(front,mat);face(back[::-1],mat)
  for j in range(4):quad(front[j-1],back[j-1],back[j],front[j],mat)
 for i in range(12):
  major=i%3==0
  stroke(pi/2-i*tau/12,8.55 if major else 9.2,10.2,.83 if major else .48,1.75,.34,'wine' if major else 'gold')
 # Static dial at 10:08. The hub covers the joint of the two hands.
 for a,L,w in [(pi/2-(10+8/60)*tau/12,6.0,.82),(pi/2-8*tau/60,8.7,.50)]:
  stroke(a,-.5,L,w,1.94,.21,'wine')
  if not S.far:stroke(a,0,L-.25,w*.32,1.99,.06,'goldtip')
 clock_disc(x,y-1.8,z,.86,.8,'goldtip',n//2)
 if not S.far:
  for sg in [-1,1]:
   cloud(sg*12.5,y-1.35,z-3.7,5.9,4.5,sg,'marble')
   cloud(sg*10.2,y-1.36,z+9.2,5.25,3.65,sg,'ivory')
 # Horizontal gilded signboard sits cleanly beneath the clock within |X| <= 20m (strictly clear of skybridges).
 box(0,-31.45,68.3,38.0,3.9,9.2,'marble')
 box(0,-33.6,68.75,36.4,1.1,8.32,'rosewood')
 box(0,-34.23,69.22,35.2,.40,7.40,'goldtip')
 box(0,-34.5,69.58,34.0,.29,6.68,'wine')
 sign(0,-34.69,72.91,33.2,6.2,'plaque')
 for sg in [-1,1]:
  box(sg*17.5,-34.75,68.5,.65,.6,8.8,'gold')
  if not S.far:cloud(sg*18.1,-34.5,73.6,2.8,2.6,sg,'ivory')

def palace():
 group('10 • Vermilion main hall')
 # Entry geometry and network coordinate remain aligned with original station.
 box(0,38,.1,64,8,1.61,'cut',False)
 box(0,37.86,1.71,65,8.02,.18,'marble')
 terrace(0,29.54,.18,60,9)
 facade(0,38,1.89,56,13.84,8,True)
 box(0,37.55,15.7,58,8.18,3.92,'lacquer')
 roof(0,34.28,17.62,67.3,14.36,7.52,3.42,True)
 opening(0,33.54,1.35,20,12.69)
 group('10 • Vermilion main hall')
 # Five ascending monumental imperial floors, stone plinths and gold double eaves.
 box(0,47.9,19.28,56,30.4,2.16,'wine')
 hall_tier(0,47.8,22.07,51,29,10.35,8.4,3.76,9,True)
 hall_tier(0,43,36.1,48,24,8.0,6.9,3.1,7)
 hall_tier(0,39.6,45.0,46,22,11.8,8.6,3.7,7,True)
 hall_tier(0,39.5,63.0,40,22,14,11.5,4.8,7,True)
 if not S.far:
  frieze(0,30,29.5,14.33,2.84,'gold')
  sign(0,29.74,29.5,14.03,2.55,'en')
  for sg in (-1,1):
   for u in (15.9,22.5,28.2):lantern(sg*u,31.6,13.43,1.45)
 # West: tall octagonal multi-eave pagoda on a broad palace podium.
 # East: Song-style rectangular pavilion with richer balconies and flanking towers.
 for side in [-1,1]:
  x=side*104
  group('12 • East and west pavilions')
  box(x,32,.13,75,16,1.02,'cut',False)
  box(x,32,1.15,76,16.6,.31,'marble')
  terrace(x,19.62,.16,29,7)
  box(x,35.45,1.46,67,9.98,11.3,'lacquer',False)
  facade(x,29.3,1.46,66,10.65,10)
  roof(x,29.27,13.59,81.4,14.16,6,3.39)
  # Maintain the front gate position and jade relief.
  for t in [-1,1]:
   u=x+t*11.55
   box(u,24.98,1.46,2.02,2.09,8.21,'marble')
   box(u,23.88,2.2,1.32,.18,6.89,'celadon')
   if S.near:
    for k in [0,1,2]:cloud(u-t*.66,23.72,3.4+2*k,1.37,1.91,t)
  box(x,24.9,9.2,28,3.1,2.82,'marble')
  box(x,24.9,12.02,28.7,3.55,.47,'gold')
  frieze(x,23.1,10.67,13,3.15,'goldtip')
  sign(x,22.82,10.67,12.63,2.85,'plaque')
  if S.near:
   for sg in [-1,1]:cloud(x+sg*6.94,23.06,10.55,6.5,2.7,sg)
  hall_tier(x,31.3,17.0,53,13.4,9.1,5.6,2.9,9)
  if side<0:
   for z,r,h,rise,curl,top in [(29.9,26,9.1,5.7,2.8,False),(44.9,23,9.6,5.7,2.5,False),(60.2,18,8.3,5.6,2.2,False),(73.5,12.5,6.1,5,2,True)]:
    pagoda_storey(x,34.5,z,r,h,rise,curl,top)
  else:
   hall_tier(x,34.5,30,56,27,9.5,5.2,2.5,9)
   hall_tier(x,34.5,44.9,47,23,11.0,6.3,3.0,7)
   hall_tier(x,34.5,62,35,19,9.3,8.2,3.8,5)
   for sg in (-1,1):
    # Rear corner watch pavilions lend the eastern tower a complex silhouette.
    tx=x+sg*26
    hall_tier(tx,29.0,31.6,12.2,12.2,8.0,4.0,1.75,3,rail=False)
    hall_tier(tx,29.0,43.5,10.5,10.5,6.3,4.5,2.3,3,rail=False)
    hall_tier(tx,29.0,55.0,8.2,8.2,7.5,4.8,2.5,3,rail=False)
    cone(tx,29.0,67.5,.78,.27,1.7,'goldtip',8)
 group('13 • Jade skybridges')
 grand_link(-83,-21.5,34.5,44.9)
 grand_link(21.5,82.5,34.5,44.9)
 palace_compounds()
 upper_concourse()

def polish():
 if not S.near:return
 group('11 • Jade cloud portal')
 # Graduated carved inner doors and brass studs, recessed behind the moon gate.
 for s in [-1,1]:
  for j in range(3):
   x=s*(1.147+2.29*j)
   box(x,37.36,2.01,2.19,.35,3.21,'rosewood')
   box(x,37.12,2.25,1.81,.16,2.62,'agate')
   box(x,37,2.44,1.46,.15,2.23,'wine')
   for t in [-1,1]:
    box(x+t*1.04,37.08,1.94,.1,.17,9.89,'gold')
    for i in range(3):
     box(x+t*.6,36.9,2.61+i*.77,.16,.16,.16,'goldtip')
   cloud(x-.73*s,36.85,3.5,1.49,1.91,s,'goldtip')
  for xx in [7.6,16.9,27.4]:
   x=xx*s
   box(x,29.35,.18,1.42,1.38,.56,'cut')
   box(x,29.35,.74,1.19,1.14,.24,'marble')
   cone(x,29.35,.98,.72,.48,.45,'marble',8)
   cone(x,29.35,1.43,.48,.51,1.37,'ivory',8)
   cone(x,29.35,2.8,.74,.85,.25,'gold',8)
   cone(x,29.35,3.05,.58,.57,1.04,'arc',8)
   for i in range(4):
    box(x+.52*cos(i*pi*.5),29.35+.52*sin(i*pi*.5),3.02,.16,.16,1.18,'agate')
   cone(x,29.35,4.09,1.03,.44,.48,'agate',8)
   cone(x,29.35,4.57,.33,0,.69,'goldtip',8)
  # Scroll crest, finials and ornamental rail posts on the white stone landing
  for k in range(5):
   x=s*(16.9+2.625*k)
   box(x,29.37,.18,.57,.64,1.67,'marble')
   cone(x,29.37,1.85,.42,.26,.4,'celadon',8)
   if k<4:
    for dz in [.61,1.48]:box(x+1.312*s,29.37,dz,2.62,.31,.23,'ivory')
    box(x+1.312*s,29.37,.83,2.37,.3,.64,'cut')
    box(x+1.312*s,29.18,.93,1.9,.12,.46,'agate')
    box(x+1.312*s,29.1,1.04,1.56,.08,.16,'goldtip')
  for k in [-1,1]:
   box(11.42*s+1.11*k,31.63,3.16,.085,.1,6.96,'gold')
  for i in range(5):
   u=9.21+i*.95
   box(s*u,30.87,14.51,.51,.42,.31,'agate')
 group('12 • East and west pavilions')
 for s in [-1,1]:
  for k in range(9):
   x=104*s+(k-4)*7.71
   box(x,24.4,1.46,1.16,1.21,.58,'marble')
   cone(x,24.4,2.04,.43,.43,1.43,'lacquer',8)
   cone(x,24.4,3.47,.53,.53,.16,'gold',8)
   cone(x,24.4,3.63,.42,.41,.81,'arc',8)
   cone(x,24.4,4.44,.7,.16,.47,'agate',8)
