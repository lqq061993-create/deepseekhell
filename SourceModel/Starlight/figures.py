"""星芒双像。人物参数单位按设定稿，输出等比缩放到 32 米。Blender 4.3."""
from math import sin, cos, sqrt, exp, pi, atan2, radians
from mathutils import Vector as V, Matrix
from collections import defaultdict
import numpy as np
TAU=pi*2
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
# UV 图集中上方为脸和四种发色，下方为面料、镭射和配色格。
def uv(mat,u,v):
    if mat=='face': return (.25+.5*u/256,1-(248-v)/512)
    if isinstance(mat,str):
        if mat.startswith('h'):a,b,w,h=518+128*int(mat[1]),8,116,496
        else:a,b,w,h=7+256*['silk','snow','opal','skin'].index(mat),519,242,242
    else:a,b,w,h=64*(mat%16)+7,768+64*(mat//16)+7,50,50
    return ((a+u*w)/1024,1-(b+v*h)/1024)
def spline(points,n,loop=False):
    pts=np.array(points,dtype=float)
    out=[]
    for i in range(len(pts) if loop else len(pts)-1):
        a,b,c,d=[pts[j%len(pts) if loop else min(max(j,0),len(pts)-1)] for j in range(i-1,i+3)]
        for k in range(n):
            t=k/n
            out.append((b+.5*t*((c-a)+t*(2*a-5*b+4*c-d+t*(3*b-a-3*c+d)))).tolist())
    if not loop:out.append(pts[-1].tolist())
    return out
def axis(U,W,N):
    return Matrix((U,W,N)).transposed()
def rot(axis,a):return Matrix.Rotation(radians(a),3,axis)
def frame(d):
    d=V(d).normalized()
    u=(-Y).cross(d)
    if u.length<.05:u=X.copy()
    u.normalize()
    return u,d.cross(u).normalized(),d
class Part:
    def __init__(self):
        self.v=[];self.f=[];self.uv=[];self.smooth=[];self.charts=[]
    def tri(self,idx,tex,s=True):
        self.f.append(idx);self.uv.append(tex);self.smooth.append(s)
    def new(self,items):
        start=len(self.v);self.v.extend(items)
        return list(range(start,len(self.v)))
    def transform(self,fn,begin=0):
        self.v[begin:]=[fn(V(p)) for p in self.v[begin:]]
def grp(name):
    global p
    p=parts[name]
def count(near,mid,far):return (near,mid,far)[L]
def grid(rr,mat,closed=False,cap=True,smooth=True,custom=None,capmat=None):
    # Each ring follows increasing u. The top and bottom use their own radial chart.
    m=len(rr);n=len(rr[0])
    p.charts.append((len(p.v),m,n,bool(closed),bool(cap and not closed),str(mat) if not callable(mat) else "mixed"))
    ids=[p.new(row) for row in rr]
    for j in range(m if closed else m-1):
        k=(j+1)%m
        for i in range(n):
            h=(i+1)%n
            color=mat(j,i) if callable(mat) else mat
            def uv_at(a,b):
                if custom:return custom(a,b,color)
                return uv(color,b/n,a/(m if closed else m-1))
            a,b,c,d=ids[j][i],ids[j][h],ids[k][h],ids[k][i]
            A,B,C,D=uv_at(j,i),uv_at(j,i+1),uv_at(j+1,i+1),uv_at(j+1,i)
            p.tri((a,d,c),(A,D,C),smooth);p.tri((a,c,b),(A,C,B),smooth)
    if cap and not closed:
        for j in (0,m-1):
            pos=sum((V(a) for a in rr[j]),V())/n
            center=p.new([pos])[0]
            color=capmat if capmat!=None else (mat(0 if j==0 else j-1,0) if callable(mat) else mat)
            if color=='face':color=10
            for i in range(n):
                a,b=(i,(i+1)%n) if not j else ((i+1)%n,i)
                def cc(i):return uv(color,.5+.4*sin(TAU*i/n),.5+.4*cos(TAU*i/n))
                p.tri((center,ids[j][a],ids[j][b]),(uv(color,.5,.5),cc(a),cc(b)),False)
def loft(rows,around,along):
    """Tensor Catmull-Rom loft of garment patterns; periodic only across the seam."""
    def expand(a,num,wrap):
        if num==1:return a
        n=len(a);x=np.arange((n-1+int(wrap))*num)/num
        i=x.astype(int);t=(x-i)[:,None,None]
        A,B,C,D=[a.take(i+k,axis=0,mode='wrap' if wrap else 'clip') for k in [-1,0,1,2]]
        b=B+.5*t*((C-A)+t*(2*A-5*B+4*C-D+t*(3*B-A-3*C+D)))
        return b if wrap else np.concatenate([b,a[-1:]])
    return expand(expand(np.asarray(rows).transpose(1,0,2),around,True).transpose(1,0,2),along,False)
def lathe(rows,mat,n=None,fn=None,smooth=True,cap=True,capmat=None):
    # rows: height, half width, depth radius, optional X and Y offsets.
    n=n or count(24,14,8)
    rings=[]
    for j,row in enumerate(rows):
        z,rx,ry,x,y=(list(row)+[0,0])[:5]
        ring=[]
        for i in range(n):
            a=TAU*(i/n-.5)
            v=V((x+rx*sin(a),y-ry*cos(a),z))
            if fn:v=fn(j,a,v)
            ring.append(v)
        rings.append(ring)
    if H:
        rings=loft(rings,3,3 if len(rings)>2 else 1)
    grid(rings,mat,smooth=smooth,cap=cap,capmat=capmat)
def ell(center,radii,mat,n=None,m=None,orient=None):
    n=n or count(16,10,6);m=m or count(9,6,4)
    r=V(radii);c=V(center)
    def fn(j,a,v):return c+(orient@v if orient else v)
    lathe([(r.z*cos(t),r.x*sin(t),r.y*sin(t)) for t in (pi*(i+.5)/m for i in range(m))],mat,n,fn)
def sweep(pts,mat,n=None,steps=None,loop=False,fan=0,ref=None,facets=False):
    # Parallel-transported tapered sections. The first radius lies across the silhouette.
    n=n or count(12,8,5)
    steps=steps or count(3,2,1)
    strand=mat in ('h0','h1','h2','h3')
    if H and not facets:
        n*=3 if n>=8 else 2
        steps*=3 if n>=24 else 2
    rows=spline([list(row)+([row[3]] if len(row)==4 else []) for row in pts],steps,loop)
    centers=[V(v[:3]) for v in rows]
    rings=[]
    for j,c in enumerate(centers):
        d=(centers[(j+1)%len(rows) if loop else min(j+1,len(rows)-1)]-centers[j-1 if j or loop else 0]).normalized()
        if j==0 or loop:
            u=frame(d)[0] if ref==None else V(ref)
        u=(u-d*u.dot(d)).normalized()
        if u.length<.1:u=frame(d)[0]
        w=d.cross(u)
        if fan:
            theta=fan*j/(len(rows)-1)
            U,W=cos(theta)*u+sin(theta)*w,-sin(theta)*u+cos(theta)*w
        else:U,W=u,w
        r,s=(max(.16,t) for t in rows[j][3:5])
        def section(a):
            x=sin(a);y=cos(a)
            if H and strand:
                # Comb broad curved flutes and smaller secondary grooves around each lock.
                t=j/(len(rows)-1)
                th=a+.074*sin(8*t+.6)+.021*sin(15*t)
                f=1+sin(pi*t)**.65*(.023*cos(6*th)+.013*sin(11*th)-.009*cos(14*th))
                x*=f;y*=f
            if H and mat=='snow':
                y*=1+.018*cos(6*a+4*j/len(rows))
            return c+U*(r*x)+W*(s*y)
        rings.append([section(TAU*(i/n-.5)) for i in range(n)])
    crown=mat=='h0' and p is parts.get('02 Hair • crown') and len(pts)==8
    lift=(lambda j,i,c:uv(c,i/n,.07+.55*j/(len(rings)-1))) if crown else None
    grid(rings,mat,closed=loop,smooth=not facets,custom=lift)
def line(pts,width,mat=4,n=None,steps=None,loop=False,ref=None):
    sweep([(*v,width) for v in pts],mat,n or count(6,4,3),steps or count(2,1,1),loop,ref=ref)
def band(points,width,mat,ref=None,n=None):
    # Closed trim following a garment hem. Centreline is already sampled.
    centers=list(map(V,points));rr=[]
    n=n or count(6,4,3)
    for i,c in enumerate(centers):
        d=(centers[(i+1)%len(points)]-centers[i-1]).normalized()
        up=Z if ref is None else ref
        U=up.cross(d).normalized()
        if U.length<.1:U=frame(d)[0]
        W=d.cross(U)
        rr.append([c+width*(sin(j*TAU/n)*U+cos(j*TAU/n)*W) for j in range(n)])
    if H:rr=loft(rr,2,1)
    grid(rr,mat,closed=True)
def gem(center,w,h,normal=-Y,angle=0,kind=0):
    # Four-point brooch in an eight-facet, raised gold claw setting.
    c=V(center);N=V(normal).normalized()
    u=Z.cross(N).normalized()
    if u.length<.1:u=X.copy()
    v=N.cross(u)
    U=u*cos(angle)+v*sin(angle);W=-u*sin(angle)+v*cos(angle)
    outline=[(0,1),(-.32,.28),(-1,0),(-.32,-.28),(0,-1),(.32,-.28),(1,0),(.32,.28)]
    def ring(scale,depth):
        return p.new([c+U*(a*w*scale)+W*(b*h*scale)+N*(depth*w) for a,b in outline])
    def face(a,b,d,col):
        p.tri((a,b,d),(uv(col,.12,.1),uv(col,.88,.2),uv(col,.48,.88)),False)
    front=p.new([c+N*((.31 if w>30 else .44)*w)])[0];back=p.new([c-N*((.09 if w>30 else .17)*w)])[0]
    sets=[(16,17,19,18,22,16,23,21),(5,4,6,4,5,6,4,5),(21,30,27,17,12,9,8,21)]
    if L==2 or w<3:
        b=ring(1,0)
        for i in range(8):
            j=(i+1)%8;face(front,b[i],b[j],sets[kind][i]);face(back,b[j],b[i],4)
        return
    A=ring(.83,.19);B=ring(1,.13);D=ring(.98,-.08)
    for i in range(8):
        j=(i+1)%8
        face(front,A[i],A[j],sets[kind][i]);face(back,D[j],D[i],6)
        for a,b,m in ((A,B,5 if i in [0,1,6] else 4),(B,D,6)):
            face(a[i],b[i],b[j],m);face(a[i],b[j],a[j],m)
def drop(a,b,w,h,normal=-Y):
    a=V(a);b=V(b)
    if (a-b).length>h:line([a,b+Z*(h*.82)],max(.78,w*.106),4,steps=1)
    if L==0 and (a-b).length>h*1.4:ell(a.lerp(b,.35),(w*.26,)*3,4,8,5)
    gem(b,w,h,normal)
def bow(pos,size,normal=-Y,tail=1.3,spin=0):
    # Faced double loops with folded tails, in a local X/Z plane.
    c=V(pos);N=V(normal).normalized();U=Z.cross(N).normalized();W=N.cross(U)
    start=len(p.v)
    for d in (-1,1):
        sweep([(d*1,0,0,4,2),(d*8,0,1,6,3),(d*16,1,3,8,4),(d*19,2,3,7,2)],'silk',count(10,6,4),count(2,1,1),ref=Z)
        if L<2:
            sweep([(d*3,-2,0,.25,.2),(d*13,-3,2,2,.7),(d*17,-2,3,.1,.1)],26,6,1,ref=Z)
        if tail:
            sweep([(d*3,1,-.6,3,1.5),(d*7,1,-8*tail,4,1.2),(d*13,3,-16*tail,4.8,1),(d*15,2,-20*tail,5,1)],'silk',count(8,6,4),count(2,1,1))
            if L==0:line([(d*9,1.1,-17.8*tail),(d*13.5,.8,-18*tail),(d*17,.9,-18*tail)],.5,4,4)
    ell((0,-2,0),(5,3.8,5.3),2,10 if L==0 else 6,5 if L==0 else 4)
    gem((0,-5.2,0),4,6)
    R=axis(U,-N,W)@rot('Y',spin)
    p.transform(lambda a:c+R@(a*size),start)
def make(is_chibi,lod,high=False):
    global Q,L,parts,H
    H=high
    L=lod;Q=is_chibi;parts=defaultdict(Part)
    head()
    longhair()
    torso()
    skirt()
    arms()
    legs()
    tail()
    if H:
        import fine,sys
        fine.embellish(sys.modules[__name__])
    allv=np.array([tuple(v) for g in parts.values() for v in g.v])
    low=allv[:,2].min()
    assert abs(low)<.01,low
    factor=32/(allv[:,2].max()-low)
    for g in parts.values():
        g.v=(np.array(g.v)-[0,0,low])*factor
    return parts

def head():
    import sys,portrait
    portrait.sculpt(sys.modules[__name__])
    grp('02 Hair • crown')
    m=55 if H else count(19,11,7);n=144 if H else count(48,28,16);rr=[]
    for j in range(m):
        r=[]
        for i in range(n):
            a=(i/n-.5)*TAU
            phi=.05+j/(m-1)*(1.08+1.28*(1-cos(a))*.5+.47*sin(a)**2)
            ripple=1+.011*cos(12*a+phi*1.35)
            ripple*=1-.26*max(0,1-((m-1-j)/(m-1))/.144)**2
            r.append(V((139*sin(phi)*sin(a)*ripple,7-139*sin(phi)*cos(a)*ripple,140+141*cos(phi))))
        rr.append(r)
    grid(rr,'h0',capmat=13,custom=lambda j,i,c:uv(c,i/n,.08+.43*j/(m-1)))
    # Crescent flyaway
    sweep([(-3,-1,265,6,4),(-17,1,288,10,8),(-20,4,306,9,7),(-9,6,321,7,5),(13,7,326,5,4),(31,9,321,3,3),(37,11,312,.35,.35)],'h0',count(12,7,4),count(4,2,1))
    grp('03 Hair • parted fringe')
    def lock(pts,mat='h0',f=0,ref=X):
        sweep(pts,mat,count(14,9,6),count(4,2,1),fan=f,ref=ref)
    for d in (-1,1):
        def mirror(arr):return [(d*x,y,z,a,b) for x,y,z,a,b in arr]
        lock(mirror([(1,-27,274,5,4),(41,-66,260,26,12),(88,-81,221,37,17),(113,-82,155,32,21),(123,-70,95,22,18),(108,-75,54,15,13),(91,-78,33,11,7),(62,-76,27,.3,.3)]),'h0',.15*d)
        lock(mirror([(16,-58,262,4,3),(59,-97,226,23,11),(91,-98,174,23,13),(107,-90,121,19,14),(105,-89,86,13,9),(93,-91,60,11,6),(80,-96,45,5,4),(64,-96,43,.35,.3)]),'h0',-.2*d)
        lock(mirror([(83,-64,217,7,5),(116,-50,159,22,20),(122,-43,97,19,17),(104,-46,48,16,15),(84,-53,14,14,13),(74,-62,-21,8,7),(81,-73,-40,4,4),(93,-75,-43,.35,.35)]),'h0',.45*d)
        if L<2:
            lock(mirror([(94,37,184,9,8),(122,40,112,23,23),(119,43,62,27,27),(111,47,9,29,30),(91,44,-33,23,26),(80,41,-71,10,9),(72,46,-84,.3,.3)]),'h2',.34*d,Y)
            lock(mirror([(84,-83,206,3,3),(115,-99,161,7,4),(117,-99,87,5,4),(105,-94,52,4,3),(92,-87,33,2,2),(68,-85,28,.3,.3)]),'h0')
            lock(mirror([(51,13,266,5,5),(107,-21,224,25,14),(137,-18,157,18,12),(146,-7,89,9,7),(156,0,75,.4,.4)]),'h2')
    lock([(-8,-48,269,5,3),(-41,-94,240,23,13),(-63,-117,188,24,14),(-77,-111,145,17,11),(-83,-106,121,9,8),(-87,-104,104,.45,.4)],'h0',-.15)
    lock([(5,-43,273,5,4),(33,-93,242,21,13),(58,-122,194,21,11),(70,-124,149,17,10),(79,-121,127,10,7),(91,-113,111,.45,.4)],'h0',.1)
    lock([(-10,-65,263,5,4),(-29,-108,223,21,15),(-32,-132,180,19,14),(-27,-137,134,14,10),(-18,-136,104,7,5),(-5,-128,84,.35,.3)],'h0')
    lock([(4,-64,264,5,4),(11,-106,227,25,15),(6,-138,175,30,15),(6,-143,135,27,12),(8,-138,104,17,8),(21,-130,80,.45,.3)],'h0',-.18)
    if L<2:
        lock([(-8,-95,244,.5,.5),(0,-148,190,6,4),(5,-156,156,7,4),(17,-155,129,5,3),(34,-149,110,2.7,2),(48,-136,106,.25,.24)],'h0')
        lock([(-15,-98,242,.6,.5),(-26,-146,177,5,4),(-22,-151,139,4.5,3),(-10,-148,104,4,3),(4,-137,82,.25,.3)],'h0')
    if L<2:
        lock([(-45,-110,225,2,1.1),(-61,-128,189,8,5),(-68,-134,156,6,4),(-70,-131,128,4,3),(-77,-122,101,.24,.24)],'h0')
        lock([(42,-108,226,1.5,1.25),(60,-132,192,7,4),(67,-127,151,6,4),(75,-124,124,3,2),(89,-118,99,.2,.18)],'h0')
    if not Q:
        # Leave a little more room above the longer eyes. Lift only the centre fringe.
        p.transform(lambda a:a+Z*(12*max(0,1-abs(a.x)/84)*max(0,min(1,(187-a.z)/66))))
    grp('02 Hair • crown')
    for d in (-1,1):
        # Radial parting covers the junction of the tilted cap and long locks.
        for ix in range(count(4,3,2)):
            h=ix/count(4,3,2)
            a=d*(.157+1.35*h)
            b=d*(.123+1.19*h)
            u=V((cos(a),-sin(a),0))
            rows=[]
            for z,rad,w,depth in [(277,14,8,4),(260,67,25,9),(214,124,33,14),(151,152,38,17),(93,166-ix*2,34,16),(28+14*ix,184-ix*6,23,12),(-29+23*ix,192-ix*9,12,7),(-88+34*ix,189-ix*12,.3,.3)]:
                t=max(0,(232-z)/255);ang=a*(1-t)+b*t+d*.068*sin(6*t+ix)*t
                rows.append((sin(ang)*rad,cos(ang)*rad+3,z-2*(1-t),w,depth))
            sweep(rows,'h0',count(12,7,4),count(3,2,1),ref=u)
    grp('04 Ears • velvet')
    for d in (-1,1):
        # Outer cartilage, a raised inner cushion and tufts follow the slant.
        def ear(profile,col,n):
            lathe([(z,rx,ry,d*x,y) for z,x,y,rx,ry in profile],col,n)
        ear([(306,129,-16,2.5,3),(301,128,-15,7,9),(286,122,-12,18,20),(261,110,-9,33,31),(227,99,-4,46,39),(187,89,0,49,44),(162,97,0,33,32)],'h0',count(26,14,8))
        ear([(295,128,-25,1.5,2),(281,121,-30,9,7),(256,112,-34,20,11),(232,102,-36,29,12),(208,99,-35,32,11),(192,105,-27,19,8)],11,count(20,12,6))
        if L!=2:
            for x,z,dx in [(124,253,5),(134,235,14),(129,220,18)]:
                sweep([(d*(x-dx),-51,z-24,12,8),(d*(x-4),-51,z-10,9,6),(d*x,-50,z,.35,.35)],7,count(10,6,4),2)
    grp('05 Hair • twin knots')
    for d in (-1,1):
        center=V((d*146,4,172))
        ell(center,(43,43,44),'h2',count(24,14,8),count(12,8,5))
        loops=count(5,3,0)
        for i in range(loops):
            phi=TAU*i/loops
            U=V((cos(phi),0,sin(phi)));W=V((-sin(phi),0,cos(phi)))
            knots=[]
            for j in range(10):
                t=j/9;ang=t*2.93+.17
                pt=center+U*(36*sin(ang))+W*(14*sin(ang*1.9+.2))+Y*(38*cos(ang))
                knots.append((*pt,6+10*sin(ang),7+5*sin(ang)))
            sweep(knots,'h0',count(10,6,4),count(2,1,1),ref=W)
        if L<2:
            sweep([(d*120,9,191,3),(d*154,2,220,5),(d*175,6,221,3.7),(d*189,12,202,3),(d*188,16,184,.4)],'h0',8,3)
            line([(d*111,-14,194),(d*134,-34,184),(d*153,-41,171),(d*171,-30,154),(d*182,-9,148)],1.2,4)
            gem((d*158,-43,167),4,6)
        bow((d*157,14,121),1.52,(d*.58,-.82,0),1.67,spin=-32*d)
    grp('06 Star • temple')
    gem((110,-105,182),48,57,(.59,-.805,.04),angle=.13)
    drop((96,-122,165),(85,-128,133),5,10)
    drop((127,-103,169),(138,-98,144),5,9)
    if L!=2:
        gem((86,-130,144),5,8,kind=1)
        gem((129,-94,203),3,4,kind=1)
    if H:
        import fine
        fine.hair(sys.modules[__name__])
    def part_sides(a):
        # Comb the near lock back behind the outer canthus, leaving a forward flick below it.
        x,y,z=a
        fall=min(1,max(0,(abs(x)-46)/27))
        h=exp(-((z-(75 if Q else 83))/52)**2)
        recede=.44*max(0,-y-7)*fall*h
        fall2=max(0,min(1,(87-abs(x))/41))
        recede+=fall2*min(1,max(0,(-y-94)/26))*15.2*exp(-((z-113)/63)**4)
        tuck=1-.056*fall*exp(-((z-83)/50)**2)
        return V((x*tuck,y+recede,z))
    for key,g in parts.items():
        if key[:2] in ('03','25'):g.transform(part_sides)
    # Reference ears open diagonally outward. Apply one coherent transform
    # to cartilage, pink cushions and fine velvet tufts, avoiding disconnected trim.
    def turn_ear(a):
        x,y,z=a;d=1 if x>=0 else -1
        anchor=V((d*94,-10,185))
        k=max(0,min(1,(z-185)/121))
        v=a-anchor;v.y*=.72
        v.x+=d*(14*k)
        return anchor+rot('Z',d*32)@v
    parts['04 Ears • velvet'].transform(turn_ear)
    R=rot('Z',-2 if Q else -10)@rot('Y',-1.7 if Q else -12)@rot('X',0 if Q else -2)
    offset=V((0,0,643)) if Q else V((9,-2,789))
    for g in parts.values():
        g.transform(lambda a:offset+R@(a*(1 if Q else .535)))

def longhair():
    # Independent cascades. The long pose has more length at the tips than its head scale alone.
    grp('07 Hair • mantle')
    def strand(ctrl,col,twist=0,fine=False):
        pts=[]
        for x,y,z,w,b in ctrl:
            if Q:pt=(x,y,z,w,b)
            else:
                t=min(1,max(0,(840-z)/330))
                shift=-11+47*t
                pt=(shift+x*(.54+.26*t),y*(.55+.4*t)+14*t,859+(z-817)*1.05,w*(.56+.25*t),b*(.56+.33*t))
            pts.append(pt)
        if z<700:
            for j,(xx,yy,zz,ww,bb) in enumerate(pts):
                if yy>90:
                    lift=min(1,max(0,((688 if Q else 802)-zz)/220))
                    xx+=(1 if ctrl[j][0]>0 else -1 if ctrl[j][0]<0 else 0)*(14 if Q else 30)*lift
                    if not Q:xx-=19*lift
                    pts[j]=(xx,yy,zz,ww,bb)
        sweep(pts,'h'+str(col),count(8,5,4) if fine else count(14,8,5),count(4,2,1),fan=twist,ref=X)
    strand([(0,53,846,22,14),(0,101,796,105,44),(0,109,694,107,45),(0,112,648,87,36),(0,131,608,44,25),(0,136,586,2,2)],2)
    for d in (-1,1):
        def add(rows,col=1,turn=.22,detail=False):
            strand([(d*x,y,z+(8*d if z<545 else 0),a,b) for x,y,z,a,b in rows],col,d*turn,detail)
        add([(38,67,858,33,31),(72,82,793,64,43),(86,102,695,66,45),(114,112,605,75,48),(141,138,526,70,51),(180,147,440,48,37),(159,143,392,24,19),(132,129,389,.8,.8)],2,.34)
        add([(85,52,841,29,26),(105,68,727,42,37),(139,73,638,49,41),(206,76,578,45,36),(217,82,515,34,26),(201,99,452,23,20),(221,120,416,12,11),(246,129,433,.7,.7)],1,-.51)
        add([(104,40,778,20,19),(122,49,686,33,23),(165,56,605,39,27),(213,70,561,33,26),(231,89,509,27,23),(258,95,500,10,9),(268,99,518,.4,.4)],1,.3)
        add([(114,30,762,11,7),(132,5,684,22,17),(161,12,642,21,15),(196,24,628,15,10),(222,40,641,9,6),(227,50,662,4,4),(222,50,672,.3,.3)],1,-.55)
        if L<2:
            add([(94,38,799,4,4),(118,31,711,9,7),(165,21,659,8,6),(225,29,629,6,5),(242,44,598,6,4),(230,62,568,4,3),(210,71,565,.3,.3)],1,-.55,True)
            add([(118,92,672,13,9),(167,94,621,12,10),(240,121,592,9,7),(266,128,552,8,6),(250,133,520,5,4),(235,136,531,.3,.3)],1,.6,True)
            add([(179,141,579,7,6),(211,114,567,19,16),(244,89,527,21,16),(239,72,470,10,8),(258,74,453,4,3),(270,87,464,.3,.3)],1,.33)
        grp('08 Hair • back curls')
        add([(7,95,870,10,10),(26,132,800,41,23),(36,152,713,51,24),(43,164,632,42,31),(69,186,563,36,25),(75,196,530,25,18),(65,199,506,12,10),(46,201,500,.3,.3)],1,.52)
        add([(57,88,848,24,14),(79,124,753,39,25),(93,148,663,45,29),(138,164,576,61,37),(141,194,510,54,36),(109,205,465,29,24),(84,195,459,10,6),(71,174,471,.4,.4)],1,-.2)
        add([(95,108,785,15,10),(114,129,684,28,22),(155,162,605,43,29),(192,172,533,48,32),(175,192,452,43,31),(126,186,422,24,19),(105,166,431,.3,.3)],1,.65)
        if L<2:
            add([(36,127,789,4,4),(49,178,679,8,7),(77,210,621,6,4),(112,221,567,8,5),(127,241,523,4,3),(105,247,496,.3,.3)],1,-.22,True)
            add([(124,149,713,6,4),(136,173,643,14,9),(177,205,586,15,11),(210,210,516,10,7),(185,210,488,4,3),(185,203,505,.3,.3)],1,.08,True)
        grp('07 Hair • mantle')
        add([(87,26,735,24,20),(107,29,661,25,24),(139,36,604,27,23),(188,31,557,27,18),(198,29,522,12,10),(184,26,504,.3,.3)],1,-.22)
def torso():
    grp('09 Body • collar')
    def shape(z):
        if Q:return V((0,0,z))
        return V((-16+19*(z-564)/230,3-(z-564)*.035,z))
    # Wide collar and white front yoke, continuous bodice under the sash.
    top=643 if Q else 791
    neck=610 if Q else 755
    bust=557 if Q else 673
    waist=499 if Q else 601
    root=468 if Q else 568
    def tube(rows,mat,n=None,fn=None,cap=True):
        def trans(j,t,v):
            if fn:v=fn(j,t,v)
            return v+shape(v.z)-Z*v.z
        lathe(rows,mat,n or count(32,20,10),trans,cap=cap)
    tube([(top+30,18,20),(top-4,18,20),(neck,24,24),(neck-9,52,31),(bust+19,57,36),(bust,51,34),(bust-25,45,31),(waist+5,45,31),(root,63,41)],10)
    tube([(top-13,22,24),(neck+6,24,25),(neck-1,30,27),(neck-7,35,28)],25)
    tube([(neck+3,25,26),(neck+1,26,27)],4,cap=False)
    tube([(neck+1,28,26),(neck-11,48,32),(bust+18,58,42),(bust-8,54,40),(waist+14,47,34)],'snow')
    def yoke(j,t,v):
        peak=1-abs(sin(t))
        if j==0:v.z-=peak**2*(34 if Q else 60)*max(0,cos(t))
        return v
    tube([(neck-6,53,43),(bust+10,61,46),(bust-10,58,43),(waist+8,49,35)],'silk',fn=yoke,cap=False)
    for d in [-1,1]:
        def at(x,y,z):return shape(z)+V((x*d,y,0))
        sweep([(*at(19,-14,neck+6),6,4),(*at(32,-24,neck-8),8,3),(*at(43,-31,bust+29),7,3),(*at(51,-27,bust+6),8,4)],25,count(10,6,4),count(3,1,1))
        if L<2:
            line([at(54*sin(t),-44*cos(t),neck-5-(1-sin(t))**2*(34 if Q else 60)*cos(t)) for t in [0,.17,.34,.51,.68,.84,1.1]],1.35,4)
        gem(at(45,-34,bust+17),4.8,7,(d*.48,-.86,.1),kind=1)
    c=shape(neck);gem(c+V((0,-29,0)),8,10,kind=1)
    drop(c+V((0,-31,-2)),c+V((0,-42,-25)),12,16)
    # Iridescent chevron with piping. Bias front apex toward the waist centre.
    def chevron(j,t,v):
        v.z+=18*(abs(cos(t))**6)-6
        return v
    bars=[(bust-12,61,47),(bust-26,61,46),(waist+22,62,45)]
    if not Q:bars=[(bust-26,58,45),(bust-39,59,44),(waist+26,61,43)]
    tube(bars,'opal',fn=chevron,cap=False)
    if L<2:
        for z,x,y in [bars[0],bars[-1]]:
            pts=[]
            for i in range(count(48,26,12)):
                t=i*TAU/count(48,26,12);alt=z+18*abs(cos(t))**6-6
                pts.append(shape(alt)+V((x*sin(t),-y*cos(t),0)))
            band(pts,1.52,4)
    gem(shape(bars[1][0])+V((0,-48,8)),14,23)
    for d in (-1,1):
        gem(shape(bars[-1][0])+V((d*46,-28,-2)),5,7,(d*.66,-.75,0),kind=1)

def skirt():
    grp('10 Skirt • fluted petticoat')
    anchor=V((0,0,482)) if Q else V((-14,4,591))
    skirt_height=118 if Q else 136
    def at(t,r,h,fold=0):
        return anchor+V(((r+fold)*sin(t),-(r*.76+fold)*cos(t),h))
    N=count(96,56,24)
    for layer in range(2 if L<2 else 1):
        rr=[]
        for j,(r,k,f) in enumerate([(51,.00,.5),(70,-.36,2),(91,-.72,3),(103,-.85,5),(109,-.95,8),(114,-1,10)]):
            row=[]
            for i in range(N):
                t=(i/N-.5)*TAU;u=t-.063*layer
                z=skirt_height*k+layer*13*abs(k)+5*sin(3*t+.7)-3*layer*cos(5*t)+abs(k)**3*3.2*cos((20 if L<2 else 9)*u)
                row.append(at(t,r+layer*1,z,f*(.40*sin(11*u)+.6*sin((20 if L<2 else 9)*u))))
            rr.append(row)
        grid(loft(rr,3,3) if H else rr,'snow',capmat=8)
        if L==0:band(rr[-1],1.64,7)
    grp('11 Skirt • embroidered overskirt')
    # Asymmetric cutaway and a pair of raised metal hems.
    seam=[(-1.08,.30),(.98,2.34),(2.34,pi+.84),(pi+.84,TAU-1.08)]
    for num,(left,right) in enumerate(seam):
        n=count(21,12,7);rr=[]
        for j in range(count(9,6,4)):
            k=j/(count(9,6,4)-1)
            row=[]
            for i in range(n+1):
                s=i/n
                t=left+(right-left)*s-.08*k+.05*sin(pi*k)
                z=1-k*(skirt_height*(.69+.24*(1-abs(s*2-1)))+(4 if num==0 else 0))+4.5*sin(4*t+.7)
                r=67+70*k-3*k*k+1.5*cos(12*t)
                row.append(at(t,r,z,3.4*sin(8*t)))
            rr.append(row)
        # Return to the inner surface along the hidden seam.
        prof=[row+[v-2.2*V((v.x-anchor.x,v.y-anchor.y,0)).normalized() for v in reversed(row)] for row in rr]
        grid(loft(prof,3,3) if H else prof,'silk',capmat=1)
        if L<2:
            line(rr[-1],1.8,4,n=count(6,4,3),steps=1)
            for idx in [0,-1]:line([row[idx] for row in rr],1.25,4,steps=1)
            if L==0:
                line([v+V((0,-.2,5))+(v-anchor).normalized()*2 for v in rr[-1]],.8,5,4,1)
                for f in [.22,.8]:
                    pp=rr[-1][int(n*f)];nn=V((pp.x-anchor.x,pp.y-anchor.y,0)).normalized()
                    gem(pp+Z*11+nn*1.2,4,6,nn,kind=1)
    grp('12 Belt • chain & stars')
    rr=[]
    for j,(r,z) in enumerate([(62,16),(71,5),(83,-17),(87,-23)]):
        rr.append([at(t,r,z+4*cos(6*t)-6*cos(t)) for t in [(i/count(48,28,14)-.5)*TAU for i in range(count(48,28,14))]])
    grid(loft(rr,3,3) if H else rr,25)
    if L<2:
        band(rr[0],1.46,4);band(rr[-1],1.5,4)
    gem(anchor+V((0,-70,-12)),16,21)
    for d in (-1,1):
        gem(anchor+V((d*52,-52,-6)),10,14,(.68*d,-.74,0),kind=2)
        if d==1:drop(anchor+V((54,-54,-13)),anchor+V((72,-75,-53)),17,25,(.42,-.91,0))
    if L<2:
        pts=[]
        for i in range(25):
            t=(i/24-.5)*1.78
            pts.append(at(t,115-24*(abs(t)/.89),-47+31*(t/.89)**2))
        if not H:line(pts,1.68,4,steps=1)
        if L==0:
            if not H:
                for pt in pts[::2]:ell(pt,(2.7,2.3,2.6),4,8,5)
            for j in range(2):
                coords=[anchor+V((x-3*j,y-2*j,z-6*j)) for x,y,z in [(-49,-43,-5),(-83,-54,-51),(-113,-52,-86),(-134,-39,-112)]]
                line(coords,1.3,4)
                if j==0:drop(coords[-1],coords[-1]+V((-6,-1,-28)),7,12)
    grp('13 Train • comet ribbons')
    for d in (-1,1):
        for i in range(2):
            def vec(x,y,z):return anchor+V((d*x,y,z))
            outer=i==0
            dest=vec(193,47,-231) if outer else vec(126,45,-194)
            a=vec(57,23,-5);b=vec(92,13,-50);c=vec(143 if outer else 107,22 if outer else 18,-112)
            pen=vec(177 if outer else 121,39,-182 if outer else -162)
            centers=[(*a,10,4),(*b,23,5),(*c,32,5),(*pen,27,4),(*dest,1.25,1)]
            sweep(centers,'silk' if outer else 'opal',count(12,7,4),count(4,2,1),fan=.1*d)
            if L<2:
                line([a-Y*4,b-Y*6,c-Y*6,pen-Y*5,dest-Y],1.42,4)
                line([b+X*18*d-Y*3,c+X*28*d-Y*5,pen+X*23*d-Y*4,dest],1.35,4)
            drop(dest,dest-Z*(43 if outer else 27),15 if outer else 11,22 if outer else 19)
            if L<2:gem(dest-Z*(43 if outer else 27)+Y*1.3,14 if outer else 10,20 if outer else 17,Y)
            if outer and L<2:gem(dest,8,13)
    grp('14 Bow • obi')
    pos=anchor+V((0,91,-6))
    sweep([(*(pos-34*Y),16),(*pos,15)],25,count(14,8,5),1)
    bow(pos,3.6 if Q else 4.25,Y,1.61)
    drop(pos+Y*22,pos+V((0,28,-59)),15,22,Y)

def sleeve(start,end,profile,col,ruffle=0,hem=0,descend=0):
    s=V(start);e=V(end)
    U,W,D=frame(e-s)
    n=count(48 if ruffle else 32,24 if ruffle else 16,10)
    rr=[]
    for t,r,f in profile:
        ring=[]
        for i in range(n):
            a=TAU*(i/n-.5)
            v=U*sin(a)+W*cos(a)
            ft=f*sin((10 if L<2 else 4)*a)
            h=-max(0,-v.z)**2 if not descend else -max(0,-v.x)**2
            # Flowing outer sleeve has a longer point on the side opposite the wrist.
            ext=abs(h)*t**3
            c=s.lerp(e,t)+v*(r+ft)
            c+=D*(ruffle*2*sin(a*10)*t**2+abs(h)*t**3*hem*.15)
            c-=Z*(hem*ext)
            ring.append(c)
        rr.append(ring)
    if hem and L!=2:
        # Fold over the lip and sweep back to the upper arm so the underside stays open.
        inner=[]
        for index in [-1,-2,1,0]:
            row=rr[index]
            middle=sum(row,V())/len(row)
            inner.append([v.lerp(middle,.08 if index!=-2 else .13) for v in row])
        last=len(rr)-1
        grid(loft(rr+inner,3,1) if H else rr+inner,lambda j,i:col if j<=last else (8 if ruffle else 1),closed=True)
    else:
        grid(loft(rr,3,3) if H else rr,col,capmat=8 if ruffle else 2)
    if hem and L<2:
        band(rr[-1],1.85,7 if ruffle else 4,D)
        if not ruffle and L==0:
            band([pt.lerp(rr[-2][i],.31) for i,pt in enumerate(rr[-1])],.94,5,D)
    return rr
def hands(wrist,d,raised):
    grp('17 Hands • gesture')
    S=V(wrist)
    if raised:
        P=V((-55,-78,777));T=V((-16.95,-49.25,805.55))
        sweep([(*(S-V((2,0,4))),9.7,9.7),(*P,15,10),(-44,-72,782,10,8)],10,count(14,8,5),count(3,2,1))
        sweep([(-50,-75,784,5.2),(-37,-65,792,4.3),(-26,-56,798.5,3.8),(*T,2.4)],10,count(10,7,4),count(3,2,1))
        for i in range(3 if L<=1 else 1):
            sweep([(-51+i*4,-75,781-i*5,4.5),(-36+i*3,-81,778-i*4,4.5),(-39+i*4,-81,771-i*4,3.5),(-44+i*3,-78,770-i*4,2)],10,count(9,6,4),count(2,1,1))
        sweep([(-65,-74,769,6),(-58,-61,778,5),(-49,-60,778,3)],10,count(10,6,4),2)
        return
    T=V((d*.86,-.13,-.45 if Q else -.22)).normalized()
    A=V((.44*d,0,.88 if Q else .98)).normalized()
    B=V((0,-1,0))
    def at(t,a=0,h=0):return S+T*t+A*a+B*h
    sweep([(*at(-3),10,10),(*at(9),14,9),(*at(21),15,8),(*at(28),11,6)],10,count(14,9,5),count(3,2,1),ref=A)
    for i in range(4 if L<2 else 1):
        base=(i-1.5)*6.45
        length=[18,25,27,23][i] if Q else [21,27,29,26][i]
        ext=base*(1.38 if Q else 2.05)
        if L==2:base=ext=0
        w=3.8 if L<2 else 10
        sweep([(*at(20,base),w),(*at(27,base*1.06),w),(*at(27+length*.6,(base+ext)*.5,2),w*.86),(*at(26+length,ext+1,3),w*.57),(*at(27+length,ext+1.5,3),w*.33)],10,count(9,6,5),count(2,1,1))
    sweep([(*at(5,-5,3),6),(*at(13,-14,4),5.5),(*at(18,-23,5),4.2),(*at(19,-25,5),1.9)],10,count(10,7,5),2)
def arms():
    for d in (-1,1):
        raised=not Q and d<0
        if Q:A,E,W=V((d*61,0,602)),V((d*108,-7,519)),V((d*187,-36,441))
        elif raised:A,E,W=V((-60,0,729)),V((-125,-44,618)),V((-71,-81,756))
        else:A,E,W=V((59,-6,727)),V((119,-18,620)),V((209,-51,600))
        grp('15 Arms • pleats')
        R=22 if Q else 21
        ell(A,(R,R,R+2),10)
        sweep([(*A,R),(*A.lerp(E,.38),R*.95),(*E,15)],10,count(16,9,6),count(3,2,1))
        sweep([(*E,16),(*E.lerp(W,.44),14),(*W,10)],10,count(14,9,5),count(2,1,1))
        sleeve(A.lerp(E,.25),A.lerp(E,.84),[(0,25,3),(.15,26,4),(.28,25,2),(.48,33,4),(.72,34,3),(1,23,2)],'snow',1)
        sleeve(A.lerp(E,.40),A.lerp(E,.48),[(0,26,1),(1,28,2)],8,1)
        grp('16 Sleeves • starfall')
        start=A.lerp(E,.71)
        sleeve(start,A.lerp(E,1.04),[(0,25,1),(.46,32,2),(.84,30,1),(1,25,1)],'silk')
        origin=E-V((0,0,16)) if raised else A.lerp(E,.88)
        white=sleeve(origin,W,[(0,22,1),(.64,29,1),(.78,42,4),(.91,51,5),(1,56,6)],'snow',1,42 if not raised else 105,raised)
        cuff=sleeve(origin,origin.lerp(W,.88),[(0,27,1),(.20,32,2),(.43,39,3),(.65,47,2),(.81,53,1),(1,60,1)],'silk',0,50 if not raised else 115,raised)
        if L<2:
            i=min(range(len(cuff[0])),key=lambda i:cuff[-1][i].y)
            pts=[v[i]-Y*1.75 for v in cuff]
            line(pts,1.5,4)
            gem(pts[-1]+Z*6-Y*1,8,13)
            lowest=min(cuff[-1],key=lambda v:v.z)
            drop(lowest,lowest-Z*31,9,15)
            bow(A.lerp(E,.80)+V((d*21,-34,4)),1.17,(d*.34,-.94,0),1.3,spin=-d*32)
        if raised and L<2:
            sweep([(*(W-Z*5),11,11),(*(W-Z*2),11.6,11.6),(*(W+Z*2),11.3,11.3)],4,14,1)
            gem(W-Y*11,4.5,6)
        hands(W,d,raised)

def legs():
    for d in (-1,1):
        grp('18 Legs • pose')
        if Q:
            hip=V((d*41,0,417));knee=V((d*35,-8,274));foot=V((d*40,0,0))
            ankle=V((d*42,1,89))
        elif d<0:
            hip=V((-57,4,505));knee=V((-41,-9,331));foot=V((-7,1,0));ankle=V((-11,0,104))
        else:
            hip=V((22,7,510));knee=V((18,-36,322));foot=V((137,74,73));ankle=V((115,36,153))
        a=hip.lerp(knee,.35);a.y-=3
        b=ankle.lerp(knee,.61);b.y+=5;b.x+=d*3
        widths=(43,40,34,29,28,23,18) if Q else (39,39,35,27,27,21,17)
        profile=[hip,a,hip.lerp(knee,.7),knee,b,ankle.lerp(knee,.22),ankle]
        sweep([(*v,r,r*1.08) for v,r in zip(profile,widths)],'skin',count(22,13,8),count(4,2,1))
        if d<0:
            C=hip.lerp(knee,.53 if Q else .47);C.y-=2
            D=(knee-hip).normalized()
            sweep([(*(C-D*8),40 if Q else 42,44),(*(C+D*8),39.5 if Q else 41.5,44)],25,count(24,14,8),1)
            gem(C-Y*45,10,15)
            if L<2:drop(C-Y*44-Z*9,C-Y*46-Z*32,5,9)
        grp('19 Boots • ruched silk')
        calf=knee.lerp(ankle,.42 if Q else .44)
        D=(calf-ankle).normalized()
        def legpoint(t):return ankle.lerp(calf,t)+V((d*2,4,0))*max(0,min(1,t*1.25))
        sweep([(*legpoint(.69),28,28),(*legpoint(.90),32,33),(*legpoint(1.08),32,34),(*legpoint(1.17),32,34)],'silk',count(20,12,7),count(2,1,1))
        coords=[]
        for t,w,r in [(1,35,35),(.90,35,35),(.67,32,34),(.54,36,34),(.45,32,32),(.36,39,37),(.25,34,34),(.15,37,38),(.05,32,35),(-.1,34,34),(-.32,31,31)]:
            center=legpoint(t)
            coords.append((*center,w,r))
        if L==2:
            coords=coords[::2]
            coords[:2]=[(*row[:3],38,39) for row in coords[:2]]
        sweep(coords,'snow',count(22,11,7),count(2,1,1))
        if L<2:
            for j in range(3):
                t=.72-.27*j
                pts=[]
                for i in range(7):
                    a=(i/6-.5)*2.9
                    coord=legpoint(t)+V((sin(a)*(30+j),-(31+3*j)*cos(a),sin(a*2+j)*7))
                    pts.append((*coord,[1,3,4,4,3,2,1][i]))
                sweep(pts,7,count(8,5,4),count(2,1,1))
        dec=legpoint(.84)+V((d*23,-24,3))
        gem(dec,12,19,(d*.6,-.8,0))
        if L<2:drop(dec-Z*12,dec-Z*45,6,10,(d*.6,-.8,0))
        grp('20 Shoes • platforms')
        st=len(p.v)
        def shoe(i,a,v):
            v.x*=1+.13*cos(a)
            v.x*=1+.12*sin(2*a)**2
            return v
        lathe([(30,32,59,0,-19),(27,33,60,0,-19),(5,33,60,0,-19),(1.5,32,59,0,-19),(0,29,56,0,-19)],'opal',count(32,16,8),shoe,capmat=3)
        lathe([(80,23,24,0,4),(72,29,32,0,2),(58,32,47,0,-6),(49,32,55,0,-14),(38,33,58,0,-18),(29,33,59,0,-19)],'silk',count(32,16,8),shoe)
        if L<2:
            lathe([(32,33.6,59.5,0,-19),(29,33.6,59.5,0,-19)],4,count(32,16,8),shoe,cap=False)
            sweep([(-31,-36,44,5,3),(-23,-48,53,6,4),(0,-57,58,7,4),(23,-48,53,6,4),(31,-36,44,5,4)],2,count(10,6,4),count(3,1,1),ref=Y)
            gem((0,-61,59),8,11)
        bow((33*d,-14,71),1.46,(d*.72,-.68,0),1.1,-d*14)
        if not Q and d>0:rotmat=rot('Z',20)@rot('Y',-15)@rot('X',25)
        else:rotmat=rot('Z',d*(6 if Q else 1))
        p.transform(lambda v:foot+rotmat@v,st)
def tail():
    grp('21 Tail • plume')
    if Q:
        path=[(0,60,417,25),(9,110,369,28),(-8,152,310,34),(-61,166,258,41),(-114,170,211,44),(-130,176,166,43),(-119,177,127,37),(-95,176,106,24),(-73,166,111,13),(-69,153,120,.75)]
    else:
        path=[(-16,67,529,20),(-2,126,437,23),(-37,161,362,26),(-90,177,310,29),(-130,180,263,35),(-138,172,211,37),(-118,154,170,32),(-98,132,149,22),(-97,115,132,12),(-108,109,120,.7)]
    sweep(path,'h3',count(22,13,7),count(5,3,2),fan=1.8,ref=X)
    if L<2:
        for j in (-1,1):
            pts=[]
            for i in range(3,9):
                x,y,z,r=path[i]
                pts.append((x+j*.46*r,y-.19*r,z-(-j if i>5 else j)*r*.34+(i==8 and -5),[2,9,16,16,10,.5][i-3]))
            sweep(pts,'h3',count(10,7,4),count(3,1,1))
