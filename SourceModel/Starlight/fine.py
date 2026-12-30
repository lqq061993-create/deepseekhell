"""Master-only modelling at the hairline and jewellery. No bitmap billboards."""
from math import pi,sin,cos
from mathutils import Vector as V

def hair(F):
    X,Y,Z=F.X,F.Y,F.Z
    F.grp('25 Hair • wisps')
    def wisp(data,mat='h0',u=X):
        F.sweep(data,mat,7,3,ref=u)
    for d in [-1,1]:
        def mirrored(data,col='h0'):
            wisp([(d*x,y,z,r,.73*r) for x,y,z,r in data],col)
        # Flyaways around the outer contour and the cheek.
        mirrored([(36,-54,256,.35),(93,-77,216,2.7),(133,-67,158,3.1),(143,-50,103,1.75),(140,-42,73,1),(132,-48,64,.2)])
        mirrored([(91,-64,205,.55),(129,-44,164,3.25),(147,-29,120,2.15),(146,-18,81,1.4),(151,-6,72,.18)])
        mirrored([(107,-61,172,.4),(127,-65,110,3.7),(117,-54,52,3.2),(92,-59,13,1.7),(89,-63,-9,.77),(101,-78,-21,.19)])
        mirrored([(88,-111,179,.4),(108,-108,126,2.25),(108,-99,86,2),(101,-98,56,1.7),(88,-96,41,.16)])
        mirrored([(31,-104,228,.3),(54,-137,186,1.8),(69,-135,157,1.15),(82,-129,135,.9),(89,-120,124,.17)])
        # Separate ribbons of hair nested in the braided knots.
        C=V((d*146,4,172))
        for i in range(5):
            phi=F.TAU*(i+.05)/5
            u=V((cos(phi),0,sin(phi)));w=V((-sin(phi),0,cos(phi)))
            pts=[]
            for j in range(8):
                a=.31+j*.39
                v=C+u*(50.75*sin(a))+w*(14*sin(1.9*a+.2))+Y*(48.5*cos(a))
                pts.append((*v,.24+1.58*sin(pi*j/7)))
            wisp(pts,u=w)
        # A fine captive chain over the knot and three gold star pins.
        for i in range(2):
            pts=[]
            for j in range(9):
                a=-1.07+j*.274
                v=C+V((d*47*sin(a),-47*cos(a),(-1 if i else 1)*15*sin(a)+6-10*i))
                pts.append(v)
                if not i and j in (2,5,7):
                    F.gem(v,2.3,4.3,(d*sin(a),-cos(a),.1),kind=1)
            F.line(pts,.66,4,n=6,steps=2)
        # Lip of the outer ear and the three overlapping rows of velvet.
        F.grp('04 Ears • velvet')
        mirrored([(128,-25,296,.31),(135,-28,277,2.55),(139,-32,254,3.4),(139,-34,232,3.05),(136,-34,211,2.5),(131,-36,196,.28)])
        for j in range(8):
            z=247-j*5;x=116+12*sin(j*.44)
            F.sweep([(d*(x-9),-50,z-16,4.1,3.4),(d*(x-4),-52,z-4,4.3,2.55),(d*(x+6),-52,z+3.5,.19,.17)],7 if j%3 else 'snow',7,3)
        F.grp('25 Hair • wisps')
    wisp([(-15,-114,211,.18),(-18,-151,167,1.75),(-15,-156,134,1.3),(-9,-149,113,.97),(1,-141,103,.16)])
    wisp([(14,-102,231,.23),(28,-139,189,1.55),(33,-145,153,1.2),(30,-144,121,1.04),(23,-138,109,.21)])
    wisp([(-6,-3,271,.3),(-22,-2,288,1.9),(-24,3,308,1.5),(-12,5,322,.89),(3,6,325,.26)])
    F.grp('06 Star • temple')
    for i in range(3):
        C=V((89-3*i,-134,161-9*i));u=V((.91,-.25,-.2)).normalized()
        ring(F,C,u,Z+X*.23,2.15,5.1,.58)
    # Four polished prongs along the inner bezel.
    for a,b in [(-1,0),(0,1),(1,0),(0,-1)]:
        p=V((110,-105,182))+V((.805,.59,0))*(a*34-b*4.5)+Z*(b*42+a*4)+V((.59,-.805,.04))*11
        F.ell(p,(1.9,1.62,2.25),5,8,5)

def ring(F,c,u,v,a,b,gauge):
    F.line([c+u*(a*cos(j*F.TAU/12))+v*(b*sin(j*F.TAU/12)) for j in range(12)],gauge,4,n=6,steps=1,loop=True)

def embellish(F):
    X,Y,Z=F.X,F.Y,F.Z
    F.grp('26 Metal • linked chain')
    anchor=V((0,0,482)) if F.Q else V((-14,4,591))
    def chain(t):
        r=115-24*abs(t)
        return anchor+V((r*sin(.89*t),-.76*r*cos(.89*t)-1,-48+31*t*t))
    for j in range(29):
        t=2*j/28-1
        c=chain(t);u=(chain(t+.005)-chain(t-.005)).normalized()
        n=V((sin(.89*t),-cos(.89*t),0))
        v=n.cross(u).normalized()
        v=v*cos(.77)+n*(sin(.77)*(-1)**j)
        ring(F,c,u,v,4.35,2.76,.89)
    for d in (-1,1):
        c=anchor+V((d*71,-49,-14))
        F.gem(c,5.65,8.5,(d*.5,-.84,.07))
        ring(F,c-Z*7,V((.8,d*.6,0)),Z,2.9,5,.76)
    F.grp('27 Hair • guard curls')
    for d in (-1,1):
        for j in range(3):
            arr=[]
            for x,y,z,w in [(109,39,756,.37),(141,32,665,2.3),(184,44,605,4.4),(235,55,571,4.6),(258,76,528,3.2),(250,88,492,1.7),(228,102,486,.25)]:
                x+=j*7*sin((756-z)/96);y+=j*6;z+=j*10
                if not F.Q:
                    k=min(1,max(0,(840-z)/330))
                    x,y,z=-11+47*k+d*x*(.54+.26*k),y*(.55+.4*k)+14*k,859+(z-817)*1.05
                else:x*=d
                arr.append((x,y,z,w,w*.8))
            F.sweep(arr,'h1',8,3,fan=d*.3,ref=X)
