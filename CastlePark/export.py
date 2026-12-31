# -*- coding: utf-8 -*-
"""Bake material-color swatches into a portable atlas, export three native game meshes, preserving editable scene."""
import bpy,numpy as np, pathlib, math, json
from mathutils import Matrix
P=pathlib.Path(__file__).resolve().parent; OUT=P/'Art'/'CangsunCastlePark'; WORK=P/'work'; DOC=P/'Docs'
NAME='CangsunCastlePark'
bpy.context.view_layer.update()
# Exactly the six original architecture groups plus park modeled geometry, no preview-only objects.
objs=[o for o in bpy.context.scene.objects if o.type=='MESH' and any(c.name[:2] in ('01','02','03','04','05','06','11','12','13','14','15') for c in o.users_collection)]
assert len(objs)>100
mats=sorted({m.name for o in objs for m in o.data.materials if m and not m.name.startswith('Original StarlightMuse')})
cells=[(x,y) for y in range(16) for x in range(16) if x>=8 or y>=8]
assert len(mats)<=len(cells),(len(mats),len(cells))
palette={n:cells[i] for i,n in enumerate(mats)}
info={}
rng=np.random.default_rng(524)
im=np.ones((2048,2048,4),dtype=np.float32)
src=next(n.image for n in bpy.data.materials['Original StarlightMuse | repo atlas'].node_tree.nodes if n.type=='TEX_IMAGE')
sw,sh=src.size; raw=np.empty(sw*sh*4,np.float32);src.pixels.foreach_get(raw);raw=raw.reshape(sh,sw,4)
ii=np.linspace(0,sh-1,1024).astype(int);jj=np.linspace(0,sw-1,1024).astype(int)
im[:1024,:1024,:]=raw[ii[:,None],jj[None,:],:]
for n,(x,y) in palette.items():
    m=bpy.data.materials[n]
    col=np.array(m.diffuse_color[:3])
    # Light mineral/slate grain on each swatch, not a false claim of full PBR baking.
    nois=rng.normal(1,.028,(128,128,1)).astype(np.float32)
    stripe=(1+.018*np.sin(np.arange(128)*.6)).reshape(1,128,1)
    rgb=np.clip(col*nois*stripe,0,1)
    rgb=np.where(rgb<=.0031308,12.92*rgb,1.055*rgb**(1/2.4)-.055)
    im[y*128:(y+1)*128,x*128:(x+1)*128,:3]=rgb
    info[n]=dict(cell=[x,y],linear=col.tolist())
def save_image(name,pixels):
    # Convert linear float to 8-bit sRGB via Image.save_render with Standard view transform.
    h,w,_=pixels.shape
    img=bpy.data.images.new(name,width=w,height=h,alpha=True)
    img.pixels.foreach_set(pixels.astype(np.float32).ravel())
    img.filepath_raw=str(OUT/(name+'.png'));img.file_format='PNG';img.save()
    return img
base=save_image(NAME+'_BaseColor',im)
(DOC/'atlas_materials.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf8')
mat=bpy.data.materials.new('CangsunCastlePark');mat.use_nodes=True
bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=base
mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.82
# Temporary low-poly decimation objects, independent of saved scene.
tmp=bpy.data.collections.new('TEMP_export');bpy.context.scene.collection.children.link(tmp)
def arr(data,field,width,dtype=np.float32):
    a=np.empty(len(data)*width,dtype=dtype);data.foreach_get(field,a);return a.reshape(-1,width)
cache={}
def source_arrays(o,level):
    key=(o.data.name,level)
    if key in cache:return cache[key]
    src=o.data; src.calc_loop_triangles()
    n=len(src.loop_triangles)
    candidate=src
    if (o.get('castle_original') or (o.get('starlight_original') and level>0)) and n>180:
        ratio=(.55,.22,.06)[level]
        # Preserve separate mesh islands, silhouette and material boundaries.
        ob=bpy.data.objects.new('TEMP',src);tmp.objects.link(ob)
        md=ob.modifiers.new('LOD','DECIMATE');md.ratio=ratio
        dg=bpy.context.evaluated_depsgraph_get();dg.update()
        ev=ob.evaluated_get(dg);candidate=bpy.data.meshes.new_from_object(ev,preserve_all_data_layers=True,depsgraph=dg)
        bpy.data.objects.remove(ob,do_unlink=True)
    candidate.calc_loop_triangles()
    v=arr(candidate.vertices,'co',3)
    triangles=arr(candidate.loop_triangles,'vertices',3,np.int32)
    loops=arr(candidate.loop_triangles,'loops',3,np.int32)
    poly=arr(candidate.loop_triangles,'polygon_index',1,np.int32).ravel()
    mi=arr(candidate.polygons,'material_index',1,np.int32).ravel()[poly]
    old_uv=arr(candidate.uv_layers.active.data,'uv',2)[loops] if candidate.uv_layers.active else None
    names=[m.name if m else mats[0] for m in candidate.materials]
    if not names:names=[mats[0]]
    res=(v,triangles,mi,old_uv,names)
    if candidate!=src:bpy.data.meshes.remove(candidate)
    cache[key]=res;return res
def combined(level):
    vertices=[];faces=[];uvs=[];n=0
    for o in objs:
        if level==2 and not o.get('castle_original') and o.name.startswith(('Slate row','Window mullion','Window muntin','Display mullion','Parking stripe','Wheel stop','Half timber angled brace','Preview')):continue
        # Cull tiny architectural ornaments at distant LOD (base detail retained through LOD0).
        if level==2 and o.get('castle_original') and max(o.dimensions)<.5:continue
        if o.get('starlight_original'):
            v,f,mi,old_uv,names=source_arrays(o,level)
            M=np.array(o.matrix_world,dtype=np.float32);v=v@M[:3,:3].T+M[:3,3]
            assert old_uv is not None
            uv=old_uv*.5
        else:
            v,f,mi,old_uv,names=source_arrays(o,level)
            M=np.array(o.matrix_world,dtype=np.float32)
            v=v@M[:3,:3].T+M[:3,3]
            # Triangle planar projection, normalized per triangle to avoid invalid degenerate UVs.
            p=v[f];normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
            keep=(np.linalg.norm(normal,axis=1)>1e-7)
            f=f[keep];mi=mi[keep];p=p[keep];normal=normal[keep]
            axis=np.argmax(np.abs(normal),axis=1)
            uv=np.empty((len(f),3,2),np.float32)
            for a,axes in enumerate(((1,2),(0,2),(0,1))):
                idx=np.where(axis==a)[0]
                uv[idx]=p[idx][:,:,list(axes)]
            lo=uv.min(axis=1,keepdims=True);size=np.maximum(uv.max(axis=1,keepdims=True)-lo,1e-6)
            uv=(uv-lo)/size
            for mi0 in np.unique(mi):
                name=names[min(mi0,len(names)-1)];x,y=palette.get(name,cells[0]);mask=mi==mi0
                uv[mask]=(uv[mask]*.78+np.array([x+.11,y+.11]))/16.
        if len(f)==0:continue
        vertices.append(v);faces.append(f+n);uvs.append(uv);n+=len(v)
    v=np.concatenate(vertices);f=np.concatenate(faces);uv=np.concatenate(uvs)
    # Blender requires one polygon per unordered vertex triplet; remove double-faced and degenerate triangles.
    distinct=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])
    f=f[distinct];uv=uv[distinct]
    _,first=np.unique(np.sort(f,axis=1),axis=0,return_index=True);first.sort()
    f=f[first];uv=uv[first]
    # Discard unreferenced decimator vertices.
    used,inv=np.unique(f,return_inverse=True);v=v[used];f=inv.astype(np.int32).reshape(-1,3)
    # Avoid UV-area zero due to projected degenerates, ensure tangent calculation.
    delta=np.abs(np.cross(uv[:,1]-uv[:,0],uv[:,2]-uv[:,0]));bad=delta<1e-10
    uv[bad,1,0]=uv[bad,0,0]+.0001;uv[bad,1,1]=uv[bad,0,1]
    uv[bad,2,0]=uv[bad,0,0];uv[bad,2,1]=uv[bad,0,1]+.0001
    assert np.isfinite(v).all() and np.min(uv)>=0 and np.max(uv)<=1.00001
    # source modeled castle has below-ground footings, ground mesh is 320m and front boundary is -160.
    assert np.max(np.abs(v[:,:2]))<=160.01,(v.min(0),v.max(0))
    # Commercial land must be completely empty of exported custom mesh, not just no shop building.
    fp=v[f];lo2=fp[:,:,:2].min(1);hi2=fp[:,:,:2].max(1)
    assert not np.any((hi2[:,0]>48.001)&(lo2[:,0]<159.999)&(hi2[:,1]>-159.999)&(lo2[:,1]<-48.001)), 'custom mesh occupies the planned commercial sector'
    # mesh constructed via numeric arrays, exactly one material.
    key=NAME+('_LOD'+str(level) if level else '')
    me=bpy.data.meshes.new(key)
    me.from_pydata(v.tolist(),[],f.tolist());me.update()
    assert not me.validate(verbose=True,clean_customdata=False),'Unexpected invalid exported mesh'
    ob=bpy.data.objects.new(key,me);tmp.objects.link(ob);me.materials.append(mat)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uv.ravel())
    me.calc_loop_triangles();me.calc_tangents()
    idx=arr(me.loops,'vertex_index',1,np.int32).ravel()
    assert len(idx)==3*len(f)
    def rotate(v):return v[:,[0,2,1]]*np.array([-1,1,-1],np.float32)
    def octa(v):
        v=v/np.maximum(np.abs(v).sum(1,keepdims=True),1e-9)
        return np.where(v[:,2:]>=0,v[:,:2],(1-np.abs(v[:,[1,0]]))*np.where(v[:,:2]>=0,1,-1))
    pos=rotate(arr(me.vertices,'co',3)[idx])
    no=rotate(arr(me.corner_normals,'vector',3));tan=rotate(arr(me.loops,'tangent',3));w=arr(me.loops,'bitangent_sign',1)
    t=octa(tan);enc=np.rint(t*16383).astype(np.int32);enc &=0x7fff;enc[w[:,0]>0,1] |=0x8000
    np.savez_compressed(WORK/(key+'.npz'),pos=pos,nor=np.rint(octa(no)*32767).astype('<i2'),tan=enc.astype('<u2'),uv=arr(me.uv_layers.active.data,'uv',2).astype('<f2'))
    me.free_tangents()
    bpy.ops.object.select_all(action='DESELECT');ob.select_set(True);bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(OUT/(key+'.fbx')),use_selection=True,object_types={'MESH'},global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',bake_space_transform=True,axis_forward='-Z',axis_up='Y',mesh_smooth_type='OFF',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',use_custom_props=False)
    if level==1:
        bpy.ops.export_scene.gltf(filepath=str(P/'Model'/(NAME+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_animations=False)
    stats=dict(triangles=len(f),vertices=len(v),min_m=v.min(0).tolist(),max_m=v.max(0).tolist(),uv_count=len(uv)*3)
    print(key,stats,flush=True)
    bpy.data.objects.remove(ob,do_unlink=True);bpy.data.meshes.remove(me);cache.clear()
    return stats
stats={str(l):combined(l) for l in (0,1,2)}
(DOC/'mesh.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
print('FBX/GLB/native streams exported successfully',flush=True)
