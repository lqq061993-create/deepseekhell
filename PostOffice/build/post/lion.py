"""Repair the simplified sculpture at building scale, retaining face-corner UVs."""
from mathutils.bvhtree import BVHTree
from mathutils import Vector
import numpy as np
from contacts import defects

def orient(v,f,uv):
    # The source has distinct nested shells. Check the sign for each
    # topological island independently, preserving the texture winding.
    from collections import defaultdict,Counter
    parent=list(range(len(v)))
    def root(x):
        while parent[x]!=x:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    for a,b,c in f.tolist():
        parent[root(b)]=root(a)
        parent[root(c)]=root(a)
    groups=defaultdict(list)
    for i,a in enumerate(f[:,0]):groups[root(int(a))].append(i)
    for ids in groups.values():
        tris=f[ids]
        counts=Counter((min(x,y),max(x,y)) for i,j,k in tris.tolist() for x,y in ((i,j),(j,k),(k,i)))
        if any(n!=2 for n in counts.values()):continue
        xyz=v[tris].astype(float)-v[tris[0,0]]
        a,b,c=xyz.transpose(1,0,2)
        if (a*np.cross(b,c)).sum() < -6e-9:
            f[ids]=tris[:,::-1]
            uv[ids]=uv[ids,::-1]
            print('Outward winding restored:',len(ids),flush=True)

def clean(v,f,uv):
    v=v.copy()
    _,groups=defects(v,f)
    large,*loose=sorted(groups.values(),key=len,reverse=True)
    core=BVHTree.FromPolygons(v.tolist(),f[large].tolist(),all_triangles=True)
    keep=np.ones(len(f),bool)
    offsets=[]
    for ids in loose:
        idx=np.unique(f[ids])
        size=np.linalg.norm(np.ptp(v[idx],axis=0))
        if size < .075 and len(ids)<15:
            keep[ids]=False
            continue
        # Seat each detached shell on its nearest point on the body.
        # Move it rigidly; key facial features retain their proportions.
        dist,vi,hit=min((r[3],i,r[0]) for i in idx for r in [core.find_nearest(Vector(v[i]))])
        delta=np.array(hit)-v[vi]
        offsets.append((len(ids),round(float(size),3),round(float(dist),5)))
        v[idx]+=delta*1.015
    print("Lion: removed loose slivers",int((~keep).sum()),"seated",offsets[:16],flush=True)
    f=f[keep];uv=uv[keep]
    orient(v,f,uv)
    used,remap=np.unique(f,return_inverse=True)
    return v[used],remap.reshape(-1,3),uv
