# -*- coding: utf-8 -*-
"""Re-import the precise shipped FBX LODs and medium GLB, compare the offline manifest."""
import pathlib,json,bpy, numpy as np
from mathutils import Vector
P=pathlib.Path(__file__).resolve().parent; art=P/'Art'/'CangsunCastlePark';name='CangsunCastlePark'
expected=json.loads((P/'Docs'/'mesh.json').read_text(encoding='utf8'))
out={}
for l in (0,1,2,'glb'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if l=='glb':bpy.ops.import_scene.gltf(filepath=str(P/'Model'/(name+'.glb')))
    else:bpy.ops.import_scene.fbx(filepath=str(art/(name+('_LOD%d'%l if l else '')+'.fbx')))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1,len(objs)
    bpy.context.view_layer.update()
    corners=[o.matrix_world@Vector(v) for o in objs for v in o.bound_box]
    mins=[min(v[k] for v in corners) for k in range(3)];maxs=[max(v[k] for v in corners) for k in range(3)]
    for d in range(2):assert abs(maxs[d]-mins[d]-320)<.02,(mins,maxs)
    assert abs(maxs[2]-70.9711)<.02,(mins,maxs)
    o=objs[0];me=o.data;me.calc_loop_triangles();count=len(me.loop_triangles)
    e=expected[str(1 if l=='glb' else l)]['triangles']
    v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    M=np.array(o.matrix_world,dtype=np.float32);v=v@M[:3,:3].T+M[:3,3]
    tri=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tri);pts=v[tri.reshape(-1,3)];lo2=pts[:,:,:2].min(1);hi2=pts[:,:,:2].max(1)
    assert not np.any((hi2[:,0]>48.001)&(lo2[:,0]<159.999)&(hi2[:,1]>-159.999)&(lo2[:,1]<-48.001)), 're-imported mesh overlaps commercial reserve'
    assert count==e,(l,count,e)
    assert len(me.materials)==1 and me.uv_layers.active
    uv=np.empty(len(me.uv_layers.active.data)*2,np.float32);me.uv_layers.active.data.foreach_get('uv',uv)
    assert np.isfinite(uv).all() and min(uv)>-.001 and max(uv)<1.001
    out[str(l)]=dict(triangles=count,bounds_min=mins,bounds_max=maxs,materials=len(me.materials),commercial_reserve_clear=True,uv_range=[float(uv.min()),float(uv.max())])
    if l==0:
        # Preview the actual game FBX geometry + corrected atlas, not the original procedural scene.
        m=me.materials[0];m.use_nodes=True
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        tx=m.node_tree.nodes.new('ShaderNodeTexImage');tx.image=bpy.data.images.load(str(art/(name+'_BaseColor.png')),check_existing=True)
        m.node_tree.links.new(tx.outputs['Color'],bs.inputs['Base Color']);bs.inputs['Roughness'].default_value=.82
        sc=bpy.context.scene;sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1200;sc.render.resolution_y=1000;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
        sc.world=bpy.data.worlds.new('Daylight');sc.world.use_nodes=True;bg=next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs['Color'].default_value=(.4,.51,.68,1);bg.inputs['Strength'].default_value=.6
        ld=bpy.data.lights.new('Sun','SUN');ld.energy=3;lo=bpy.data.objects.new('Sun',ld);sc.collection.objects.link(lo);lo.rotation_euler=(.55,-.42,-.55)
        cd=bpy.data.cameras.new('Export');co=bpy.data.objects.new('Export',cd);sc.collection.objects.link(co);co.location=(313,-395,345);co.rotation_euler=(Vector((0,0,15))-co.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=475;cd.clip_end=1600;sc.camera=co
        sc.render.filepath=str(P/'Docs'/'GameMesh.png');bpy.ops.render.render(write_still=True)
    print('PASS REIMPORT',l,out[str(l)],flush=True)
(P/'Docs'/'reimport.json').write_text(json.dumps(out,indent=2),encoding='utf8')
