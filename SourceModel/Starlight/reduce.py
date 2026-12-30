"""Build the three game meshes from a packed master and the authored UV cages.
Select samples on the master charts wherever possible. Project the remaining
coarse patches to the corresponding named surface, keeping tiny trim stable.
"""
from pathlib import Path
import json,hashlib
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

def chart_points(raw,high,low,iris):
    o,rows,n,loop,cap,tag=high
    a,m,width=low[:3]
    pts=raw[o:o+n*rows].reshape(rows,n,3)
    if iris:
        # Lens rings end in a triangle fan at the optical centre.
        pts=np.concatenate((pts,np.broadcast_to(raw[o+n*rows],(1,n,3))))
        u=np.arange(m)*(rows/m)
    else:
        u=np.arange(m)*(rows/m) if loop else np.linspace(0,rows-1,m)
    v=np.arange(width)*(n/width)
    i=np.floor(u).astype(int);j=np.floor(v).astype(int)
    du=(u-i)[:,None,None];dv=(v-j)[None,:,None]
    blend=pts[i]*(1-du)+pts[(i+1)%len(pts)]*du
    b=(blend[:,j]*(1-dv)+blend[:,(j+1)%n]*dv).reshape(-1,3)
    if cap:b=np.concatenate((b,raw[o+n*rows:o+n*rows+2]))
    if iris:b=np.concatenate((b,raw[o+n*rows:o+n*rows+1]))
    return b

def fit(piece,source,tree,level):
    mesh=source.data
    raw=np.empty((len(mesh.vertices),3),np.float32)
    mesh.vertices.foreach_get('co',raw.ravel())
    grid=json.loads(source.get('grid_layout','[]'))
    base=piece.v.copy()
    fitted=piece.v.copy()
    seen=np.zeros(len(fitted),bool)
    prefix=source.name[:2]
    limit=(.085,.16,.25)[level]
    def sample(high,low):
        o=low[0]
        if high[3:]!=list(low[3:]):return
        b=chart_points(raw,high,low,prefix=='22')
        target=slice(o,o+len(b))
        if len(b)!=len(base[target]):return
        if np.linalg.norm(b-base[target],axis=1).max()>limit:return
        fitted[target]=b;seen[target]=True
    # Articulation of the face never depends on the number of ear details.
    if prefix=='01':
        sample(grid[0],piece.charts[0])
        assert seen[0],'Master face grid mismatch'
    elif len(grid)==len(piece.charts):
        for high,low in zip(grid,piece.charts):sample(high,low)

    # Cap the displacements of unmatched sections using the shortest incident
    # edge, so a fingertip cannot collapse onto a neighbouring finger.
    edge=np.full(len(base),np.inf)
    f=np.array(piece.f,np.int32)
    for i in range(3):
        a=f[:,i];b=f[:,i-1]
        dist=np.linalg.norm(base[a]-base[b],axis=1)
        np.minimum.at(edge,a,dist);np.minimum.at(edge,b,dist)
    projected=0
    for i in np.where(~seen)[0]:
        pos,_,index,dist=tree.find_nearest(base[i],min(limit,edge[i]*.26))
        if pos is not None:
            fitted[i]=pos;projected+=1
    # Pin platform soles and tips to the same reference planes for every LOD.
    frozen=(base[:,2]<.0001)|(base[:,2]>31.9999)
    fitted[frozen,2]=base[frozen,2]
    piece.v=fitted
    return np.array([len(base),int(seen.sum()),projected,len(base)-int(seen.sum())-projected])

def remesh(name,root,figures):
    src=root/'Model'/(name+'_Master.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    objects={o.name:o for o in bpy.context.scene.objects if o.type=='MESH'}
    counts={k:len(o.data.polygons) for k,o in objects.items()}
    assert sum(counts.values())==1000000
    digest=hashlib.sha256(src.read_bytes()).hexdigest()
    meta={'source':src.name,'sha256':digest,'triangles':sum(counts.values()),'parts':dict(sorted(counts.items()))}
    levels=[figures.make(name.endswith('Chibi'),i) for i in range(3)]
    totals=np.zeros((3,4),np.int64)
    deps=bpy.context.evaluated_depsgraph_get()
    for k,source in objects.items():
        if k not in levels[0]:continue
        tree=BVHTree.FromObject(source,deps)
        for level,parts in enumerate(levels):
            if k not in parts:continue
            totals[level]+=fit(parts[k],source,tree,level)
    for part in levels:
        assert set(part).issubset(objects)
        xyz=np.concatenate([p.v for p in part.values()])
        assert xyz[:,2].min()>-.0001 and xyz[:,2].max()<32.0001
    meta['retopology']=[dict(zip(['vertices','chart_samples','projected','cage_kept'],map(int,row))) for row in totals]
    print('SAMPLED',name,meta['retopology'],flush=True)
    return levels,meta
