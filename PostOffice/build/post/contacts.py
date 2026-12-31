"""Geometry-only contact graph; measurements are in metres."""
import numpy as np
from collections import defaultdict
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def defects(points,faces,tol=.001,contacts=True):
    v=[Vector(p) for p in points]
    f=[tuple(map(int,t)) for t in faces]
    norms=[(v[j]-v[i]).cross(v[k]-v[i]).normalized() for i,j,k in f]
    tree=BVHTree.FromPolygons(v,f,all_triangles=True)
    parent=list(range(len(v)))
    def root(i):
        while i!=parent[i]:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    def link(i,j):
        a,b=root(i),root(j)
        if a!=b:parent[max(a,b)]=min(a,b)
    if contacts:
        for i,j,k in f:link(i,j);link(i,k)
    overlaps=set()
    for i,tri in enumerate(f):
        a,b,c=(v[j] for j in tri)
        mid=(a+b+c)/3
        for p in (mid,mid.lerp(a,.6),mid.lerp(b,.6),mid.lerp(c,.6)):
            for _,_,j,_ in tree.find_nearest_range(p,tol):
                if j==i or abs(norms[i].dot(norms[j]))<.999 or any(t in tri for t in f[j]):continue
                d,e,g=(v[t] for t in f[j])
                n=norms[j];q=p-n*n.dot(p-d)
                if all((y-x).cross(q-x).dot(n)>=-1e-9 for x,y in ((d,e),(e,g),(g,d))):
                    overlaps.add((min(i,j),max(i,j)))
    if not contacts:return sorted(overlaps),{}
    for i,p in enumerate(v):
        for _,_,j,_ in tree.find_nearest_range(p,tol):
            link(i,f[j][0])
    def groups():
        bins=defaultdict(list)
        for i,t in enumerate(f):bins[root(t[0])].append(i)
        return bins
    bins=groups()
    anchor=max(bins,key=lambda a:len(bins[a]))
    for g,triangles in bins.items():
        if root(anchor)==root(g):continue
        sub=BVHTree.FromPolygons(v,[f[j] for j in triangles],all_triangles=True)
        for _,j in sub.overlap(tree):link(g,f[j][0])
    return sorted(overlaps),groups()
def audit(objects,tol=.001,verbose=False):
    verts=[];faces=[];labels=[]
    for ob in objects:
        if ob.type!='MESH':continue
        m=ob.data
        faces.extend([tuple(len(verts)+i for i in f.vertices) for f in m.polygons])
        verts.extend([tuple(ob.matrix_world@p.co) for p in m.vertices])
        labels.extend([ob.name[:2]]*len(m.polygons))
    v=np.array(verts,dtype=np.float32);f=np.array(faces)
    z,clusters=defects(v,f,tol)
    def bbox(idx):
        a=v[f[idx].ravel()];return ((a.min(0)+a.max(0))*.5).round(3).tolist()
    def fmt(t):return tuple(round(x,3) for x in t)
    def label(i):return (labels[i],fmt(bbox([i])))
    if verbose:
        for i,j in z[:80]:print('overlap',label(i),label(j))
        for ix in sorted(clusters.values(),key=len,reverse=True)[1:][:200]:
            print('detached',labels[ix[0]],len(ix),fmt(bbox(ix)))
    print('CONTACTS',len(f),'triangles',len(z),'overlaps',len(clusters)-1,'detached clusters',flush=True)
    return len(z), len(clusters)-1
