"""Blender 5.3. Run after atlas.py. Front faces Blender -Y, native +Z."""
import bpy, math, numpy as np, json, sys, random
from pathlib import Path
from math import pi,sin,cos
from mathutils import Vector,Matrix
root=Path(__file__).resolve().parents[2]
args=sys.argv[sys.argv.index('--')+1:]
cache=Path(args[0]).resolve()
rects=json.loads((cache/'atlas.json').read_text())
base='WhaleBayPost'
art=root/'Art'/base
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
def material():
    mat=bpy.data.materials.new(base)
    mat.use_nodes=True
    nt=mat.node_tree
    b=nt.nodes.get('Principled BSDF')
    for i,(suffix,sock) in enumerate([('BaseColor','Base Color'),('Emissive','Emission Color'),('MaskMap','Roughness')]):
        t=nt.nodes.new('ShaderNodeTexImage')
        t.image=bpy.data.images.load(str(art/(base+'_'+suffix+'.png')))
        t.location=(-720,360-310*i);t.image.pack()
        if suffix=='MaskMap':
            t.image.colorspace_settings.name='Non-Color'
            inv=nt.nodes.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.location=(-320,-270);inv.inputs[0].default_value=.96
            nt.links.new(t.outputs[1],inv.inputs[1]);nt.links.new(inv.outputs[0],b.inputs[sock])
        else:nt.links.new(t.outputs[0],b.inputs[sock])
        if i==0: main=t
    nt.nodes.active=main
    b.inputs['Emission Strength'].default_value=0.72
    return mat
mat=material()
def group(name):
    global buf
    buf=parts.setdefault(name,([],[],[]))
def face(pts,k):
    vs,fs,uv=buf
    i=len(vs);vs.extend(pts)
    x,y,r,b=rects[k]
    coords=((x,2048-b),(r,2048-b),(r,2048-y),(x,2048-y))
    for t in range(2,len(pts)):
        fs.append((i,i+t-1,i+t));uv.extend(coords[l] for l in (0,t-1,t))
def box(x,y,z,w,d,h,k,rot=0,bottom=True):
    c,s=cos(rot),sin(rot)
    p=[(x+a*w*c/2-b*d*s/2,y+a*w*s/2+b*d*c/2,z+q*h/2) for q in (-1,1) for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        if bottom or f!=(0,3,2,1):face([p[i] for i in f],k)
def relief(front,offset,k,side):
    # Give applied finishes physical returns into the substrate. No buried rear faces.
    face(front,k)
    for a,b in cycle(front):
        face([b,a,tuple(Vector(a)+offset),tuple(Vector(b)+offset)],side)
def quad(x,y,z,w,h,k,angle=0,depth=.034):
    dx=cos(angle)*w*.5;dy=sin(angle)*w*.5
    pts=[(x-dx,y-dy,z-h/2),(x+dx,y+dy,z-h/2),(x+dx,y+dy,z+h/2),(x-dx,y-dy,z+h/2)]
    relief(pts,Vector((-depth*sin(angle),depth*cos(angle),0)),k,'steel')
def plane(x,y,z,w,d,k):
    # Inlaid pavers, lane paint and photovoltaic cells use different bases.
    under=16.4 if z>16 else (.103 if z>.1 else .047)
    pts=[(x-w/2,y-d/2,z),(x+w/2,y-d/2,z),(x+w/2,y+d/2,z),(x-w/2,y+d/2,z)]
    relief(pts,Vector((0,0,under-z)),k,'steel' if k=='pv' else 'kerb' if k in ('tile','pave') else k)
def bar(a,b,w,k,h=None):
    a=Vector(a);b=Vector(b)
    j=(b-a).normalized()
    u=j.orthogonal().normalized() if abs(j.z)>.999 else j.cross(Vector((0,0,1))).normalized()
    v=j.cross(u)
    u*=w/2;v*=(h or w)/2
    pts=[p+u*i+v*l for p in (a,b) for i,l in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)):
        face([pts[i] for i in f],k)
def path(x,y,w,d,r,n):
    return [(x+sx*(w*.5-r)+r*cos(a),y+sy*(d*.5-r)+r*sin(a)) for i,(sx,sy) in enumerate(((1,-1),(1,1),(-1,1),(-1,-1))) for a in [(i-1+j/n)*pi/2 for j in range(n+1)]]
def cycle(pts):return zip(pts,pts[1:]+pts[:1])
def extrude(pts,z,h,k,cap=True,bottom=True):
    cx=sum(p[0] for p in pts)/len(pts);cy=sum(p[1] for p in pts)/len(pts)
    for a,b in cycle(pts):
        face([(*a,z),(*b,z),(*b,z+h),(*a,z+h)],k)
        if cap:
            face([(cx,cy,z+h),(*a,z+h),(*b,z+h)],k)
            if bottom:face([(cx,cy,z),(*b,z),(*a,z)],k)
def slab(x,y,z,w,d,h,r,k,bottom=True):extrude(path(x,y,w,d,r,seg),z,h,k,bottom=bottom)
def disc(x,y,z,r,h,k,n=None,bottom=True):
    n=n or seg*8
    extrude([(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)],z,h,k,bottom=bottom)
def ring(x,y,z,r,width,h,k,vertical=False):
    n=seg*10
    def p(a,r,t):
        if vertical:return(x+r*cos(a),y-t,z+r*sin(a))
        return(x+r*cos(a),y+r*sin(a),z+t)
    for i in range(n):
        a=2*pi*i/n;b=2*pi*(i+1)/n
        t=[(r,0),(r,h),(r-width,h),(r-width,0)]
        for (u,v),(s,l) in cycle(t):face([p(a,u,v),p(b,u,v),p(b,s,l),p(a,s,l)],k)
def frontsign(x,y,z,w,h,name,color='green'):
    depth=.36 if name in ('center','smart','ems','china') else .16
    box(x,y+(depth-.16)*.5,z,w+.24,depth,h+.16,color)
    quad(x,y-.09,z,w,h,name)
def envelope(x,y,z,w):
    h=w*.57;t=w*.036
    for a,b in [((-1,-1),(-1,1)),((-1,1),(1,1)),((1,1),(1,-1)),((1,-1),(-1,-1)),((-1,1),(0,-.22)),((1,1),(0,-.22)),((-1,-1),(-.36,.18)),((1,-1),(.36,.18))]:
        bar((x+a[0]*w/2,y,z+a[1]*h/2),(x+b[0]*w/2,y,z+b[1]*h/2),t,'strip')
def tree(x,y,z,s):
    disc(x,y,z-.03,.16*s,3.73*s,'bark',7)
    def crown(x,y,z,r,k):
        n=7 if near else 5
        angles=[2*pi*i/n for i in range(n)]
        a=[(x+r*cos(t),y+r*sin(t),z+R.uniform(-.2,.2)) for t in angles]
        b=[(x+r*.69*cos(t+.3),y+r*.69*sin(t+.3),z+r*.78) for t in angles]
        for i in range(n):
            face([(x,y,z-r*.77),a[i],a[i-1]],k)
            face([a[i-1],a[i],b[i],b[i-1]],k)
            face([b[i-1],b[i],(x,y,z+r*1.14)],k)
    crown(x,y,z+4.1*s,s*1.92,'olive')
    if near:
        for i in range(9 if hd else 5):
            a=i*2.4
            dx=x+cos(a)*s*1.18;dy=y+sin(a)*s*1.18;dz=z+s*R.uniform(3.33,5.32)
            bar((x,y,z+s*(1.9+.085*i)),(dx,dy,dz),.14,'bark')
            crown(dx,dy,dz,s*R.uniform(.9,1.54),R.choice(['leaf','olive','tree','leaf','lime']))
def site():
    group('01 • Plaza and dispatch road')
    box(0,0,.025,96,80,.05,'asphalt')
    box(0,-8,.078,78,64,.056,'kerb',bottom=False)
    if not far:
        for i in range(8):
            for j in range(3):plane((i-3.5)*9.74,-35.95+8*j,.109,9.734,7.98,'pave')
    else:plane(0,-28,.11,77.8,23.95,'tile')
    for s in (-1,1):
        x=43.4*s
        box(x+3.84*s,0,.085,1.4,80,.07,'kerb',bottom=False)
        for y in range(-36,29,8):
            if far or y not in (-36,-28,20):plane(x,y,.058,.13,3,'cream')
        if not far:
            for y in (-34,18):
                plane(x,y,.061,.32,3,'white')
                for t in (-1,1):bar((x,y+1.6*s,.058),(x+t*.97,y+.48*s,.058),.29,'white',.024 if t<0 else .03)
            for i in range(7):plane(x-3+i,-28,.071,.5,2.7,'white')
            for x1 in (3.6,4.05,10.55,11.0,35.75):plane(s*x1,-31,.12,.15,17.85,'brass' if x1 in (4.05,11.) else 'slate')
            for i in range(7):plane(s*7.3,-39+i*2.4,.125,6,.11,'white')
    for x in range(-36,37,8):plane(x,33,.066,3,.14,'cream')
    for x in range(-30,31,6):
        plane(x,26,.06,.14,8,'cream')
        if not far:
            for j in range(3):box(x+1.5*j+.56,22,.175,1.26,.25,.26,'yellow' if j%2==0 else 'ink')
    group('02 • Garden islands and street furniture')
    for s in (-1,1):
        for xx,l in [(18,11),(31,10)]:
            x=s*xx
            slab(x,-32,.1,l,5.5,.47,1.94,'white')
            slab(x,-32,.561,l-.34,5.14,.179,1.79,'grass')
            for t in (-1,1):tree(x+2.5*t,-32,.74,1.05 if xx==31 else .87)
            if near:
                for i in range(15 if hd else 7):
                    # Two staggered rows, each shrub with its own planted footprint.
                    col=i//2; count=8 if hd else 4
                    f=(col-(count-1)*.5)*(l-2.36)/(count-1)
                    sy=(-1 if i%2 else 1)*(1.34+.13*sin(7*i))
                    r=min(.49,(l-2.36)/(count-1)*.42)
                    disc(x+f,-32+sy,.666+.003*i,r,.24+.09*(1+sin(i*2.32)),['leaf','olive','lime'][i%3],7)
                box(x,-34.94,.5,l-3,.65,.15,'wood')
                for t in (-1,1): box(x+t*(l/2-2),-34.94,.282,.23,.46,.372,'steel')
        if near:
            for xx in (12.1,25.3,37.1):
                x=xx*s
                disc(x,-35,.101,.109,4.679,'steel',8)
                box(x,-35,4.84,.17,2.8,.16,'steel')
                box(x,-35,4.731,.165,2.62,.07,'strip')
            for xx in (1.8,3.2,5,9.6,11.2):disc(xx*s,-38.3,.101,.13,.799,'steel',8);disc(xx*s,-38.3,.9,.128,.06,'strip',8)
        if not far:
            for i in range(3):
                xx=s*(17+5.82*i)
                box(xx,-26.86,.412,4.34,.54,.21,'wood')
                for t in (-1,1):box(xx+1.69*t,-26.86,.25,.21,.49,.307,'steel')
            box(36*s,-24.65,2.33,2.6,.62,4.46,'green')
            quad(36*s,-24.972,3.89,2.55,.81,'sign5')
            envelope(36*s,-24.98,2.48,1.56)
def curtain(x,y,z,w,d,h,r):
    path0=path(x,y,w,d,r,seg)
    idx=0
    for p,q in cycle(path0):
        a=Vector(p);v=Vector(q)-a
        n=max(1,round(v.length/(2.4 if near else 4.8)))
        for j in range(n):
            b=a+v*j/n;c=b+v/n
            k='gl3' if not far and R.random()<.145 else R.choice(['gl1','gl2'])
            face([(*b,z),(*c,z),(*c,z+h),(*b,z+h)],k)
            if near:
                box(*b,z+h/2,.128,.128,h-.006,'steel')
                if v.length>5 and (idx%3!=2 or hd):
                    normal=Vector((v.y,-v.x)).normalized()
                    pos=b+normal*.29
                    box(*pos,z+h/2,.135,.57,h+.013,'white' if idx%4 else 'gold',math.atan2(v.y,v.x)-.21)
            idx+=1
def wings():
    for s in (-1,1):
        x=s*24.1
        group('03 • West gallery' if s<0 else '04 • East smart lockers')
        slab(x,0,.098,26.6,39.8,.472,3.4,'steel')
        # A recessed street-facing colonnade with actual desks and parcel lockers.
        slab(x,3.8,.56,25.8,30.7,5.51,3,'glass')
        if not far:
            for dx in (-9,-6,-3,0,3,6,9):
                box(x+dx,-14.9,5.49,.11,5.74,.16,'strip')
            for j in range(7):
                xx=x-9.15+j*3.05
                box(xx,-17.97,3.12,.074,.14,5.3,'metal')
                box(xx+1.54,-17.97,4.78,3.04,.11,.087,'metal')
                box(xx+1.54,-17.98,1.29,3.04,.09,.07,'mint')
        for j in range(3):
            box(x,-20.86+.39*j,.183+j*.072,19.1-.016*j,.396,.17+j*.156,'stone')
            if near:box(x,-21.055+.39*j,.265+j*.148,19,.05,.032,'brass')
        for xx in [-9.4,-5.1,0,5.1,9.4]:
            box(x+xx,-17.55,3.14,.46,.53,5.98,'steel')
            if near:box(x+xx,-17.86,3.14,.25,.115,5.9,'gold')
        for j in range(3):
            z=5.72+4.34*j
            slab(x,0,z,27.4,40.6,.72,3.85,'white')
            if not far:slab(x,0,z-.17,27.22,40.49,.16,3.7,'green')
            if j<2:curtain(x,0,z+.72,26,39.5,3.62,3.25)
        slab(x,0,15.12,26.85,40.1,.51,3.75,'green')
        slab(x,0,15.624,27.16,40.4,.266,3.82,'white')
        slab(x,0,15.89,25.6,38.68,.08,3.16,'roof',bottom=False)
        if near:
            slab(x,0,5.48,27.21,40.38,.07,3.7,'strip')
            slab(x,0,14.08,27.19,40.38,.12,3.7,'gold')
            for yy in range(-15,18,4):
                quad(s*37.015,yy,3.14,3.76,4.67,'gl1',s*pi/2,depth=.085)
                box(s*37.1,yy+1.91,3.08,.3,.21,5.13,'white')
        frontsign(x,-20.48,5.58,17.9,1.5,'center' if s<0 else 'smart','pine' if s<0 else 'green')
        if not far:
            for j in range(2):
                xx=x+(j-.5)*9.6
                frontsign(xx,-15.66,3.95,6.18,1.02,('sign0','sign1','sign2','sign3')[(0 if s<0 else 2)+j])
                for t in (-1,1):box(xx+t*2.44,-15.66,5.08,.07,.07,1.27,'brass')
            if s<0:
                for j in range(8):
                    xx=x+(j-3.5)*2.33
                    box(xx,-14,1.27,2.28,1.24,1.4,'wood',bottom=False)
                    box(xx,-14,1.99,2.31,1.36,.105,'white')
                    if near:
                        box(xx,-13.9,2.34,.74,.11,.57,'ink')
                        box(xx,-13.88,2.04,.28,.18,.16,'steel')
                        quad(xx,-14.632,1.42,.7,.55,'n%d'%j)
                        box(xx,-12,1.1,.68,.69,1.23,'steel')
                frontsign(x,-11.74,3.98,9,1.36,'ems')
            else:
                for j in range(18):
                    xx=x+(j-8.5)*.99
                    box(xx,-13.25,1.97,.95,1,2.8,'green' if j%5 else 'wood',bottom=False)
                    if near:
                        for a in range(5):
                            quad(xx,-13.798,.908+a*.52,.882,.46,'jade' if j%5 else 'gold',depth=.053)
                            box(xx+.27,-13.805,.91+a*.52,.18,.02,.047,'ink')
                frontsign(x,-13.24,3.885,10.9,.88,'post')
        group('05 • Solar terraces')
        for yy in (-15,-11,-7,-3):
            for xx in (-5.5,5.5):
                box(x+xx,yy,16.18,10.47,3.22,.46,'steel')
                plane(x+xx,yy,16.42,10.4,3.16,'pv')
                if near:
                    for j in range(-2,3):box(x+xx+j*2.09,yy,16.438,.05,3.2,.083,'metal')
        extrude(path(x,9,19.57,15.68,2.3,seg),15.957,3.509,'glass',cap=False)
        if not far:curtain(x,9,15.94,19.86,15.93,3.54,2.39)
        slab(x,9,19.46,20.92,16.44,.63,2.8,'white')
        slab(x,9,20.09,19.9,15.5,.28,2.36,'roof')
        for dx in (-5.4,0,5.4):
            box(x+dx,10,20.97,4.25,6,1.2,'metal',bottom=False)
            for dy in (8.64,11.36):
                disc(x+dx,dy,21.57,1.18,.125,'slate',12,bottom=False)
                if near:
                    disc(x+dx,dy,21.68,.29,.15,'metal',8)
                    for l in range(4):box(x+dx,dy,21.716+l*.01,2,.16,.024,'steel',l*pi/4)

def centre():
    group('06 • Sorting hall and loading bays')
    box(0,10,7.62,23,19,15,'pine')
    box(0,10,15.418,23.8,19.52,.604,'white')
    # The parcel hall projects past the rear curtain wall.
    box(0,9.94,19.18,22.96,18.79,7.03,'slate')
    if not far:
        for i in range(7):
            quad(3.19*(i-3),19.35,19.13,3.08,6.54,'gl2',pi)
            for s in (-1,1):
                quad(11.51*s,1.97+2.62*i,19.13,2.54,6.54,'gl1',s*pi/2)
                box(11.76*s,3.28+2.62*i,19.14,.53,.18,6.85,'gold')
        for i in range(3):
            for sign in (-1,1):
                box(10.15*sign,19.6,8.03+i*2.88,2.13,.264,1.64,'glass')
        box(0,19.809,11.02,17.21,.707,4.24,'green')
        quad(0,20.18,11.02,16.95,3.84,'sign4',pi)
        for i in range(4):box(0,19.608,7.51+i*2.22,20,.294,.15,'gold')
    box(0,20.16,3.24,66,1.56,6.22,'slate')
    box(0,20.21,6.53,67,3.22,.4,'white')
    for i in range(10):
        x=(i-4.5)*6
        quad(x,20.958,2.42,4.75,4.55,'door',pi)
        if not far:
            for t in (-1,1):
                box(x+2.54*t,21.04,2.47,.24,.22,4.66,'yellow')
                box(x+2.54*t,21.21,.61,.25,.2,1.1,'ink')
            quad(x,20.975,5.24,3.24,1.07,'sign4',pi,depth=.052)
            if near:box(x,21.34,6.30,4.82,.24,.104,'led')
    group('07 • Atrium and postmark')
    slab(0,-10,.096,23,24,.102,1.86,'stone')
    box(0,.1,11.4,22.1,1.04,22.5,'pine')
    for s in (-1,1):
        box(11.29*s,-10.9,11.56,1.15,23.02,22.82,'green')
        box(11.29*s,-22.7,11.56,1.39,.86,22.86,'white')
        box(10.53*s,-22.76,11.56,.16,.88,22.85,'gold')
        if not far:
            for j in range(10):
                box(10.653*s,-j*2.12-1.25,11.45,.24,.15,22.42,'gold' if j%2==0 else 'wood')
            box(10.54*s,-23.25,11.56,.095,.11,22.8,'strip')
            for j in range(4):box(10.32*s,-11.3,5.8+j*4.58,.59,21.43,.34,'white')
    for r,w,k in [(10.15,.25,'gold'),(9.55,.1,'strip'),(8.83,.29,'gold')]:
        ring(0,-.39,11.33,r,w,.44,k,True)
    if near:
        for i in range(36):
            a=i*pi/18
            bar((9.98*cos(a),-.85,11.33+9.98*sin(a)),(9.7*cos(a),-.85,11.33+9.7*sin(a)),.08,'warm')
    disc(0,-11.87,.185,7.74,.324,'steel')
    disc(0,-11.87,.509,7.32,.32,'gold',bottom=False)
    disc(0,-11.87,.829,7,.68,'green',bottom=False)
    disc(0,-11.87,1.507,6.95,.18,'strip')
    disc(0,-11.87,1.687,6.88,.28,'white',bottom=False)
    if not far:
        ring(0,-11.87,.19,8.33,.082,.042,'brass')
        ring(0,-11.87,.19,8.59,.067,.042,'gold')
    # Upper canopy and skylight with a curved leading edge.
    group('08 • Wing canopy and skylight')
    box(0,-.72,23,23.4,40.34,.64,'glass')
    for i in range(-4,5):box(2.52*i,-.72,23.36,.147,40.32,.2,'shell')
    for j in range(-20,20,4):box(0,j,23.56,23.3,.21,.27,'metal')
    for s in (-1,1):
        box(s*11.7,-2.4,23.27,1.62,44.1,1.3,'white')
        box(s*11.7,-2.4,23.99,1.73,44.1,.15,'green')
        box(s*11.7,-2.4,24.14,1.75,44.1,.16,'white')
    # Ruled ribbons dip toward the centre like the flap of an envelope.
    for sign in (-1,1):
        def point(t,back,dz):
            return (sign*(t*37.7),-25.85+5.1*t**1.4+back,22.12-6.91*(.5-.5*cos(pi*t))+dz)
        for z,h,k in [(0,1.06,'shell'),(-.34,.34,'green'),(-.45,.11,'strip'),(1.06,.18,'white')]:
            n=seg*4
            for i in range(n):
                a,b=i/n,(i+1)/n
                if sign<0:a,b=b,a
                pts=[point(t,back,dz) for dz in (z,z+h) for t,back in ((a,0),(b,0),(b,5.42),(a,5.42))]
                for f in ((0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6)):face([pts[j] for j in f],k)
                if i==n-1 or i==0:
                    for f in ((1,2,6,5),(3,0,4,7)):
                        if abs(pts[f[0]][0])>37:face([pts[j] for j in f],k)
        if not far:
            for j in range(17):
                t=(j+9)/26
                x,y,z=point(t,4.59,-.43)
                if z>15.9:box(x,y,(z+15.85)/2,.18,2.26,z-15.85,'gold' if j%4==0 else 'steel')
            for px in [13.7,24.9,34.15]:
                x,y,z=point(px/37.7,1.43,-.38)
                bar((sign*px,-19.1,14.79),(x,y,z),.42,'white')
                bar((sign*px,-19.1,14.79),(x+sign*2.21,y+.52,z-.49),.33,'white')
            box(sign*34.15,-19.79,15.14,.52,1.7,1.45,'white')
    box(0,-24.82,22.73,21.8,2.64,3.1,'white')
    frontsign(0,-26.27,22.73,21.38,2.71,'china')
    box(0,-26.258,21.265,21.95,.30,.14,'gold')
    # Wide clear centre bay with sliding entrance pairs either side.
    group('09 • Lobby portals')
    for s in (-1,1):
        x=8*s
        slab(x,-23.4,4.19,6.9,5.85,.32,.93,'white')
        frontsign(x,-26.34,4.03,6.29,.67,'way','pine')
        for side in (-1,1):
            box(x+side*2.75,-23.08,2.16,.23,.34,4.12,'steel')
            box(x+side*1.972,-22.29,2.15,1.196,.14,4.15,'glass')
            box(x+side*1.972,-22.37,1.52,1.167,.043,.16,'mint')
        if near:
            for j in range(2):
                px=s*(3.42+1.03*j)
                disc(px,-25.55,.113,.375,1.537,'green',12)
                disc(px,-25.55,1.645,.417,.165,'jade',12)
                box(px,-25.911,1.26,.48,.105,.176,'gold')
                box(px,-25.974,1.26,.39,.039,.081,'ink')
                disc(px,-25.55,.1,.42,.22,'steel',12)
    if not far:
        for s in (-1,1):
            # Open atrium frontage, framed side lights. Keep clear of the scrolls.
            for j in (-1,1):
                bar((s*(10.2-j*.106),-22.83,4.38),(s*(10.2-j*.52),-22.83,21.34),.085,'brass')
            for j in range(6):box(s*10.1,-22.91,6+j*2.8,1.17,.145,.083,'warm')
def make(name,v,f,uv,smooth=False):
    # Collapse exact duplicates and reject slivers introduced by FBX simplification.
    v,indices=np.unique(np.asarray(v,dtype='f'),axis=0,return_inverse=True)
    f=indices.ravel()[np.asarray(f)]
    a,b,c=v[f].transpose(1,0,2)
    area=np.linalg.norm(np.cross(b-a,c-a),axis=1)
    good=(area>1.e-9)
    _,unique,counts=np.unique(np.sort(f,axis=1),axis=0,return_index=True,return_counts=True)
    if not smooth:unique=unique[counts==1]
    selected=unique[good[unique]]
    used,remap=np.unique(f[selected],return_inverse=True)
    v=v[used];f=remap.reshape(-1,3)
    uv=np.asarray(uv).reshape(-1,3,2)[selected]
    if smooth:
        sys.path.insert(0,str(Path(__file__).parent))
        from lion import clean
        v,f,uv=clean(v,f,uv)
    v=v.tolist();f=f.tolist()
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f);me.update()
    from collections import Counter
    directed=Counter((a,b) for face in f for a,b in zip(face,face[1:]+face[:1]))
    conflicts=[(tuple(v[a]),tuple(v[b])) for (a,b),n in directed.items() if n>1]
    assert not conflicts, (name,conflicts[:2])
    lay=me.uv_layers.new(name='UVMap')
    u=np.asarray(uv,dtype='f').reshape(-1,3,2)/2048
    a,b,c=u.transpose(1,0,2)
    bad=np.abs((b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]))<1e-10
    u[bad,1]=a[bad]+[.00025,0];u[bad,2]=a[bad]+[0,-.00025]
    lay.data.foreach_set('uv',np.ascontiguousarray(u).ravel())
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
    me.materials.append(mat);ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob)
    return ob
def build(level):
    global hd,near,far,seg,parts,R
    R=random.Random(331)
    hd=level==0;near=level<2;far=level==3
    seg=[8,5,3,2][level]
    parts={}
    site();wings();centre()
    objs=[make(k,*v) for k,v in parts.items()]
    d=np.load(cache/('lion%d.npz'%[132000,38000,9800,1800][level]))
    v=d['v'];v-=np.array([.006765,.02066,v[:,2].min()]);v*=15.5/v[:,2].max()
    v+=np.array([0,-11.87,1.967])
    uv=d['uv']*1408+[0,640]
    objs.append(make('10 • New Year lion',v.tolist(),d['f'].tolist(),uv,True))
    print('level',level,[(ob.name,len(ob.data.polygons)) for ob in objs],flush=True)
    return objs
def lights():
    sc.world=bpy.data.worlds.new('Sky')
    sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes.get('Background')
    bg.inputs[0].default_value=(.69,.8,1,1); bg.inputs[1].default_value=.76
    def light(pos,aim,kind,energy,tint,size):
        bpy.ops.object.light_add(type=kind,location=pos)
        l=bpy.context.object;l.rotation_euler=(Vector(aim)-l.location).to_track_quat('-Z','Y').to_euler()
        l.data.energy=energy;l.data.color=tint
        if kind=='AREA':l.data.shape='DISK';l.data.size=size
        if kind=='SUN':l.data.angle=.14
    light((38,-45,69),(0,0,0),'SUN',3.15,(1,.91,.78),1)
    light((0,-21,18),(0,-10,8),'AREA',2800,(1,.88,.71),11)
    for s in (-1,1):light((s*24,-16,5.18),(s*24,-14,1),'AREA',550,(1,.78,.54),6)
    bpy.ops.object.camera_add(location=(46,-153,48))
    sc.camera=bpy.context.object;sc.camera.rotation_euler=(Vector((0,-4,7))-sc.camera.location).to_track_quat('-Z','Y').to_euler()
    sc.camera.data.lens=45
    sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True
    sc.render.resolution_x=1600;sc.render.resolution_y=1000;sc.render.resolution_percentage=100
    sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            a.spaces.active.region_3d.view_perspective='CAMERA'
            a.spaces.active.clip_end=1000
            a.spaces.active.shading.color_type='TEXTURE'
            a.spaces.active.overlay.show_overlays=False
objects=build(0)
lights()
bpy.ops.object.select_all(action='DESELECT')
for im in bpy.data.images:
    if im.packed_file:
        im.filepath_raw='//../Art/'+base+'/'+im.name
        for p in im.packed_files:
            p.filepath=im.filepath_raw
(root/'Model').mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Model'/(base+'.blend')),compress=True,relative_remap=False)
if 'preview' not in args:
    sys.path.insert(0,str(Path(__file__).parent))
    from postal_export import export_set
    for level in range(4):
        if level:
            for ob in list(sc.objects):
                if ob.type=='MESH':bpy.data.objects.remove(ob,do_unlink=True)
            objects=build(level)
        export_set(objects,level,cache,root)
