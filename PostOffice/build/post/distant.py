"""Make the smallest LOD from a closed voxel shell, sampling the source atlas locally."""
import bpy, numpy as np, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def distant(out,target=1800):
    with np.load(out/'lion132000.npz') as src:
        v,f,uv=src['v'],src['f'],src['uv'].reshape(-1,3,2)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    me=bpy.data.meshes.new('shell')
    me.from_pydata(v.tolist(),[],f.tolist());me.update()
    obj=bpy.data.objects.new('shell',me)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True)
    me.remesh_voxel_size=float(np.ptp(v[:,2]))/(84 if target==1800 else 150)
    me.use_remesh_preserve_volume=True
    bpy.ops.object.voxel_remesh()
    bm=bmesh.new();bm.from_mesh(obj.data)
    todo=set(bm.verts)
    shells=[]
    while todo:
        q=[todo.pop()]
        for a in q:
            for e in a.link_edges:
                b=e.other_vert(a)
                if b in todo:q.append(b);todo.remove(b)
        shells.append(q)
    shells.sort(key=len,reverse=True)
    bmesh.ops.delete(bm,geom=[p for s in shells[1:] for p in s],context='VERTS')
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.to_mesh(obj.data);bm.free()
    mod=obj.modifiers.new('far','DECIMATE')
    mod.ratio=target/len(obj.data.polygons)
    mod.use_collapse_triangulate=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    me=obj.data
    p=np.array([a.co[:] for a in me.vertices],dtype='f')
    t=np.array([a.vertices[:] for a in me.polygons],dtype='i')
    tree=BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    # Project each corner back onto the source. Only combine samples from
    # the same UV chart. Across a seam use the local face at the centroid.
    def surface(xyz):
        hits=[tree.find_nearest(Vector(x)) for x in xyz]
        ids=[h[2] for h in hits]
        delta=np.array([h[0][:] for h in hits])-v[f[ids,0]]
        bary=(np.linalg.pinv((v[f[ids,1:]]-v[f[ids,:1]]).transpose(0,2,1))@delta[:,:,None])[:,:,0]
        weights=np.column_stack((1-bary.sum(1),bary))
        return (weights[:,:,None]*uv[ids]).sum(axis=1),np.array(ids)
    center=p[t].mean(axis=1)
    mid,ids=surface(center)
    coords,_=surface(p)
    spread=np.linalg.norm(coords[t]-mid[:,None],axis=2)
    lim=.006+.9*np.linalg.norm(p[t]-center[:,None],axis=2)
    sampled=np.where((spread<lim)[:,:,None],coords[t],mid[:,None]+(uv[ids]-mid[:,None])*.27)
    # Avoid projecting the flat fronts of the two thin scrolls onto the
    # reverse side. Fit their atlas charts in the original FBX coordinates.
    normals=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]])
    x,y,z=center.T
    front=(normals[:,1]<0)&(y<-.157)&(y>-.215)&(z>.082)&(z<.445)
    right=front&(x>.217)&(x<.323)
    a,_,b=p[t[right]].transpose(2,0,1)
    sampled[right, :,0]=.302-.37*np.clip(a,.22,.319)
    sampled[right, :,1]=.244-.37*np.clip(b,.078,.419)
    left=front&(x<-.213)&(x>-.326)
    a,_,b=p[t[left]].transpose(2,0,1)
    sampled[left,:,0]=.335*b+.097*(a+.27)-.006
    sampled[left,:,1]=.032+.013*b-.371*(a+.27)
    sampled=np.clip(sampled,0,1).astype('f')
    print('Far',len(t),'triangles',np.ptp(p,axis=0))
    assert len(t)<=target+50 and np.all(np.ptp(p,axis=0)>.85*np.ptp(v,axis=0))
    np.savez_compressed(out/('lion%d.npz'%target),v=p,f=t,uv=sampled.reshape(-1,2))

if __name__=='__main__':
    import sys
    from pathlib import Path
    distant(Path(sys.argv[-1]),9800)
    distant(Path(sys.argv[-1]))
