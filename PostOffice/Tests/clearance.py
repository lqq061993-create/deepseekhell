"""Static van envelope against the exported FBX triangles, in native metres."""
import numpy as np
from postal_service import components, shipped, edges, sample, markers, vector

# A conservative test body, not measured vehicle dimensions. Pavement and
# painted lines below the chassis are deliberately outside the test volume.
HALF=np.array([2.9,1.3,1.6])
BOTTOM=.18

def hit(tris):
    # Triangle-box separating axes, including triangles contained inside the box.
    candidates=tris[((tris.min(1)<=HALF)&(tris.max(1)>=-HALF)).all(1)]
    if not len(candidates):return False
    e=np.roll(candidates,1,axis=1)-candidates
    normal=np.cross(e[:,0],e[:,1])
    axes=np.concatenate([normal[:,None],*(np.cross(e,u) for u in np.eye(3))],axis=1)
    r=np.abs(axes)@HALF
    proj=candidates@axes.transpose(0,2,1)
    return bool(((proj.min(1)<=r)&(proj.max(1)>=-r)).all(1).any())

def clearance(ob,name):
    pts=np.array([tuple(ob.matrix_world@p.co) for p in ob.data.vertices])
    pts=pts[:,[0,2,1]]*[-1,1,-1]
    idx=np.array([tuple(p.vertices) for p in ob.data.polygons])
    tris=pts[idx]
    low,high=tris.min(1),tris.max(1)
    # Broad phase for the swept side drives and back lane.
    keep=(high[:,1]>=BOTTOM)&(low[:,1]<=BOTTOM+3.25)&(
        (high[:,0]>32)|(low[:,0]<-32)|(low[:,2]<-21))
    tris=tris[keep];low=low[keep];high=high[keep]
    def clear(p,tan):
        f=np.array([tan[0],0,tan[2]],dtype=float)
        f/=np.linalg.norm(f)
        up=np.array([0,1,0])
        mat=np.stack([f,np.cross(up,f),up],axis=1)
        centre=p+up*(BOTTOM+HALF[2])
        ext=np.abs(mat)@HALF
        close=((low<=centre+ext)&(high>=centre-ext)).all(1)
        assert not hit((tris[close]-centre)@mat),(name,'blocked van clearance',p)
    c=components(shipped(name))
    count=0
    for edge in edges(c):
        for p,tan in zip(*sample(edge)):
            clear(p,tan)
            count+=1
    for m in markers(c):clear(vector(m['m_Position']),[1,0,0])
    print(name,'clear poses',count,'plus both markers',flush=True)

# Include a contained fragment, a crossing triangle with all corners outside,
# and a triangle beyond the side wall as controls.
assert hit(np.array([[[0,0,0],[.1,0,0],[0,.1,0]]]))
assert hit(np.array([[[-5,-6,0],[5,-6,0],[0,8,0]]]))
assert not hit(np.array([[[-5,2,0],[5,2,0],[0,8,0]]]))
