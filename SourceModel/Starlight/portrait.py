"""Separate profile sculpts, in the same local frame as the head.
The front depth, back depth and half-width curves are independent. Positive h points away from camera.
"""
import numpy as np
from math import pi,cos,sin,sqrt,exp
from mathutils import Vector as V
# z, half-width, depth at centre front (before local shaping), back.
# Round chin with predominantly vertical front surface above a smoothly rolled
# lower rim: no shelf from the earlier depth profile. Muse retains a narrower
# oval cheek than Chibi, with a larger, rounder chin and softer nose.
CHIBI=[
 (0,5,-84,-68),(.9,14,-89,-50),(4,30,-95,-12),(10,49,-99,27),(19,70,-102,65),
 (29,85,-103.4,81),(42,96,-104.2,92),(53,105,-104.9,101),(63,108,-105.2,106),
 (77,111,-105.6,110),(95,115,-107.5,116),(113,118,-112,119),
 (145,120,-117,118),(175,114,-108,111),(213,95,-82,90),(245,46,-39,43)]
MUSE=[
 (0,5,-82,-67),(.9,13,-88,-48),(4,26,-94,-10),(10,41,-98,25),(19,57,-101,56),
 (29,72,-102.6,76),(39,83,-103.5,89),(51,93,-104.1,98),(59,100,-104.7,103),
 (71,105,-105.1,111),(84,109,-105.5,114),(101,113,-107,116),(120,116,-111,118),
 (149,119,-117,119),(178,113,-107,109),(213,94,-84,88),(245,44,-40,44)]
def profile(q):
    a=np.array(CHIBI if q else MUSE)
    z=a[:,0];v=a[:,1:];diff=np.diff(v,axis=0)/np.diff(z)[:,None]
    # Harmonic-mean Hermite slopes avoid folds at the chin and the bridge.
    t=np.zeros_like(v)
    t[0]=diff[0];t[-1]=diff[-1]
    t[1:-1]=np.where(diff[:-1]*diff[1:]>0,2*diff[:-1]*diff[1:]/(diff[:-1]+diff[1:]+1e-18),0)
    def get(h):
        j=max(0,min(len(z)-2,np.searchsorted(z,h)-1))
        r=z[j+1]-z[j];s=(h-z[j])/r
        return v[j]+(v[j+1]-v[j])*s*s*(3-2*s)+r*s*(1-s)*((1-s)*t[j]-s*t[j+1])
    return get

def sculpt(F):
    q=F.Q; H=F.H; L=F.L; count=F.count
    grp=F.grp;uv=F.uv;sweep=F.sweep
    get=profile(q)
    nose=53 if q else 59
    eyes=75 if q else 85
    mouth=28 if q else 34
    def detail(x,z):
        u=abs(x);a=u-49;z0=z-eyes
        # Local cheek pads, inset orbits and orbital rim.
        pad=-(3.8 if q else 3.1)*exp(-((u-60)/31)**2-((z0+31)/20)**2)
        orbit=(7.3 if q else 8.6)*exp(-(a/33)**2-(z0/23)**2)
        brow=-2.5*exp(-(a/35)**2-((z0-30)/14)**2)
        # Tapered bridge and a small defined tip, distinct from the mouth.
        b=z-nose
        tip=-(3.65 if q else 4.8)*exp(-(x/10.4)**2-(b/(6 if b<0 else 8.9))**2)
        bridge=-1.75*exp(-(x/12.5)**2-((b-7)/16.2)**2)
        philtrum=.25*exp(-(x/3.3)**2-((b+9)/5)**2)
        c=z-mouth-.009*x*x
        # Extremely low, broad lip relief; no sharp ridge or ledge under the mouth.
        lips=-.38*exp(-(x/15)**2-(c/8.8)**2)+.11*exp(-(x/10.8)**4-(c/2.2)**2)
        return pad+orbit+brow+tip+bridge+philtrum+lips
    def front(x,z):
        rx,front,back=get(z)
        k=sqrt(max(0,1-(x/rx)**2))
        return (front+back)/2-k*(back-front)/2+detail(x,z)*min(1,2.5*k)
    grp('01 Face • visage')
    n=352 if H else count(104,52,20)
    m=257 if H else count(70,43,13)
    rr=[]
    # Concentrate longitudinal samples on eyes and lips. Crown is hidden by bangs.
    samples=np.interp(np.linspace(0,1,m),[0,.18,.45,.75,.90,1],[0,12,57,109,162,245])
    for z in samples[::-1]:
        rx,fr,back=get(z)
        ring=[]
        for i in range(n):
            a=(i/n-.5)*2*pi
            a-=.28*sin(2*a) if abs(a)>pi*.5 else .135*sin(2*a)
            x=rx*sin(a);k=cos(a)
            y=(fr+back)/2-k*(back-fr)/2
            if k>0:y+=detail(x,z)*min(1,2.5*k)
            ring.append(V((x,y,z)))
        rr.append(ring)
    def facial_uv(j,i,c):
        if c=='face':
            x,y,z=rr[j][i%n];return uv(c,x,z)
        return uv(c,i/n,j/m)
    F.grid(rr,lambda j,i:'face' if n//4<=i<3*n//4 else 10,custom=facial_uv,capmat=10)
    for d in (-1,1):
        F.ell((d*111,-3,67),(17,12,28),10)
        if L<2:
            F.ell((d*117,-11,66),(9,6,18),11)
            if not L:
                sweep([(d*115,-16,47,1),(d*126,-13,61,3.4),(d*125,-12,76,3.6),(d*118,-13,84,2.8),(d*112,-14,80,.5)],10,8,3)
                sweep([(d*114,-17,65,1),(d*120,-17.4,71,2.4),(d*117,-18,73,.4)],10,7,3)
    if L==2:return
    sy=1 if q else .84
    def rim(a):
        t=.5-.5*cos(a);b=sin(a)
        return 22+57*t,eyes+sy*(5+(1.5 if q else 5.8)*t+(14*(.77+.46*t) if b>=0 else 27*(1.04-.08*t))*b)
    for d in (-1,1):
        grp('22 Eyes • corneal domes')
        # Each closed perimeter describes the actual almond-shaped eye opening.
        n=192 if H else count(56,24,0)
        m=66 if H else count(15,6,0)
        rr=[]
        for j in range(m):
            r=(m-j)/m
            row=[]
            for i in range(n):
                x,z=rim(2*pi*i*d/n)
                x=d*(49+(x-49)*r);z=eyes+(z-eyes)*r
                depth=1.01+4.55*(1-r*r)+.8*exp(-((abs(x)-48)/15)**2-((z-eyes)/16)**2)
                row.append(V((x,front(x,z)-depth,z)))
            rr.append(row)
        base=len(F.p.v)
        def ink(j,i,c):
            x,y,z=rr[j][i%n];return uv('face',x,z)
        F.grid(rr,'face',cap=False,custom=ink)
        center=F.p.new([V((49*d,front(49*d,eyes)-6.36,eyes))])[0]
        first=base+(m-1)*n
        for i in range(n):
            F.p.tri((center,first+(i+1)%n,first+i),(uv('face',49*d,eyes),ink(m-1,i+1,None),ink(m-1,i,None)))
        grp('23 Lids • wing & brow')
        def stroke(path,col,segments=8,steps=2):
            points=[]
            for x,z,r,t,b in path:
                points.append((d*x,front(d*x,z)-t,z,r,b))
            sweep(points,col,segments if not L else 5,steps if not L else 1,ref=F.Z)
        # Thin ellipses with a rolled upper lip, a turned-up tip and separate outer lashes.
        top=[]
        for i in range(13 if not L else 9):
            u=i/(12 if not L else 8)
            x,z=rim(pi*u)
            w=.2+(3.55 if q else 3.9)*sin(pi*u)**.79*(.45+.84*u)
            top.append((x,z+max(0,w-1.1),w,1.75+sin(pi*u)*1.0,max(.2,w*.45)))
        stroke(top,32,9)
        base=eyes+(7 if q else 10)
        stroke([(70,base+7,1.15,1.2,.55),(76,base+5,4.35,1.75,2.5),(82,base+3,5.35,1.7,1.65),(89,base+4.2,2.95,1.6,1.4),(96,base+(6 if q else 8),.21,2,.21)],32)
        if not L:
            for x,z,s in [(60,eyes+23,1),(71,eyes+19,.82),(77,eyes+14,.68)]:
                stroke([(x-1,z-3,.44,1.6,.36),(x+2,z-.5,1.75*s,2.6,1.3*s),(x+4,z+3.3*s,1.18*s,3,.94*s),(x+5,z+7*s,.18,3.4,.16)],32,7,3)
            stroke([(35,eyes+61*sy,.35,.6,.22),(42,eyes+64*sy,1.65,.56,.82),(54,eyes+65*sy,1.33,.69,.72),(67,eyes+63*sy,1.02,.46,.66),(78,eyes+58*sy,.17,.48,.18)],34,7,3)
            low=[]
            for i in range(7):
                x,z=rim(pi*(1.25+i*.061))
                low.append((x,z-.3,.16+.53*sin(i*pi/6),1.03,.21+.18*sin(i*pi/6)))
            stroke(low,33,6)
    if not L:
        grp('24 Lips • smile')
        paths=[[(-11.3,29.35,.22),(-8,28.62,.37),(-4.5,28.19,.34),(-1.9,28.03,.16)],[(1.7,28.02,.16),(5,28.22,.34),(8.5,28.65,.37),(11.4,29.34,.22)]] if q else [[(-11.8,35.32,.23),(-6.7,34.46,.37),(0,34,.43),(6.6,34.43,.37),(11.9,35.34,.24)]]
        for path in paths:
            sweep([(x,front(x,z)-.15,z,r,.16) for x,z,r in path],33,8,4,ref=F.Z)
