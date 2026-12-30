"""Blender 4.3.2. Run in a fresh background process after atlas.cjs."""
import bpy,os,sys,json,re
from pathlib import Path
from mathutils import Vector
import numpy as np
D=Path(__file__).resolve().parent
R=D.parents[1]
sys.path.insert(0,str(D))
import figures as F
from io_scene_fbx import export_fbx_bin
export_fbx_bin._gen_vid_path=lambda image,data:(bpy.path.basename(image.filepath),)*2
def material(name,lod=0,packed=False):
    ma=bpy.data.materials.new(name);ma.use_nodes=True
    nd=ma.node_tree.nodes;ln=ma.node_tree.links
    shader=nd.get('Principled BSDF');shader.inputs['Specular IOR Level'].default_value=.24
    shader.inputs['Roughness'].default_value=.62
    def tex(key,y,noncolor=False):
        filename=name+('_LOD'+str(lod) if lod else '')+'_'+key+'.png'
        loc=(R/'Art'/name if key!='ORM' else D)/filename
        tex=nd.new('ShaderNodeTexImage');tex.location=(-800,y)
        im=bpy.data.images.load(str(loc));tex.image=im
        if noncolor:im.colorspace_settings.name='Non-Color'
        if packed:
            im.filepath_raw='//'+os.path.relpath(loc,R/'Model').replace(os.sep,'/')
            im.pack(data=loc.read_bytes(),data_len=loc.stat().st_size)
        return tex.outputs[0]
    ln.new(tex('BaseColor',460),shader.inputs['Base Color'])
    ln.new(tex('Emissive',120),shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value=.74
    if packed:
        normal=nd.new('ShaderNodeNormalMap');normal.location=(-400,-220)
        ln.new(tex('Normal',-220,True),normal.inputs[1]);ln.new(normal.outputs[0],shader.inputs['Normal'])
        split=nd.new('ShaderNodeSeparateColor');split.location=(-400,-550)
        ln.new(tex('ORM',-580,True),split.inputs[0])
        ln.new(split.outputs[1],shader.inputs['Roughness']);ln.new(split.outputs[2],shader.inputs['Metallic'])
    return ma
def convert(name,pieces,ma,assemble=False):
    v=[];f=[];uvs=[];smooth=[]
    for g in pieces:
        if not len(g.f):continue
        f.append(np.asarray(g.f,np.int32)+len(v));v.extend(g.v);uvs.extend(g.uv);smooth.extend(g.smooth)
    v=np.array(v,np.float32);f=np.concatenate(f);uvs=np.array(uvs,np.float32)
    a,b,c=v[f].transpose((1,0,2))
    area=np.linalg.norm(np.cross(a-b,c-b),axis=1)
    if min(area)<1e-9:print('tiny geometry',name,min(area),sum(area<1e-9))
    assert np.isfinite(v).all() and np.isfinite(uvs).all() and uvs.min()>=0 and uvs.max()<=1
    d=uvs[:,1]-uvs[:,0];e=uvs[:,2]-uvs[:,0]
    bad=abs(d[:,0]*e[:,1]-d[:,1]*e[:,0])<1e-12
    assert not bad.any(),(name,'zero uv',sum(bad))
    assert (area>1e-10).all()
    me=bpy.data.meshes.new(name)
    me.from_pydata(v.tolist(),[],f.tolist());me.materials.append(ma)
    me.uv_layers.new(name='UVMap').data.foreach_set('uv',uvs.ravel())
    me.polygons.foreach_set('use_smooth',np.array(smooth,dtype=bool))
    me.update();assert not me.validate(verbose=True)
    ob=bpy.data.objects.new(name,me);co=bpy.context.scene.collection
    if assemble:
        section=bpy.data.collections.new(name);co.children.link(section);co=section
    co.objects.link(ob)
    ob.select_set(True);bpy.context.view_layer.objects.active=ob
    return ob,v
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    bpy.context.scene.unit_settings.scale_length=1
def single(name):
    (R/'Model').mkdir(exist_ok=True)
    from reduce import remesh
    levels,master=remesh(name,R,F)
    groups={};counts={"master":master}
    for lod in [2,1,0]:
        clear()
        key=name+('_LOD'+str(lod) if lod else '')
        parts=levels[lod]
        ob,v=convert(key,list(parts.values()),material(name,lod))
        bpy.context.view_layer.update()
        xyz=v[:,[0,2,1]].astype(np.float64)*[100,100,-100]
        counts[key]={'triangles':len(ob.data.polygons),'bounds_m':np.ptp(v.astype(float),axis=0).round(5).tolist(),'fbx_bounds_cm':np.stack([xyz.min(0),xyz.max(0)],1).round(4).tolist()}
        print('FIGURE',key,counts[key],flush=True)
        bpy.ops.export_scene.fbx(filepath=str(R/'Art'/name/(key+'.fbx')),use_selection=True,object_types={'MESH'},global_scale=1,apply_unit_scale=True,apply_scale_options='FBX_SCALE_NONE',bake_space_transform=True,axis_forward='-Z',axis_up='Y',mesh_smooth_type='OFF',use_mesh_modifiers=False,add_leaf_bones=False,bake_anim=False,path_mode='STRIP',use_custom_props=False)
    clear()
    ma=material(name,packed=True)
    for k,g in sorted(parts.items()):
        if not len(g.f):continue
        ob,v=convert(k,[g],ma,True);groups[k]=len(g.f)
    counts['parts']=groups
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(filepath=str(R/'Model'/(name+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_image_format='AUTO',export_cameras=False,export_lights=False,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_animations=False)
    save_project(name)
    print("PARTS",groups,flush=True)
    return counts
def save_project(name):
    bpy.ops.object.select_all(action="DESELECT")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active;sp.clip_end=500;sp.clip_start=.02
                sp.region_3d.view_distance=48;sp.region_3d.view_location=(0,0,16)
                sp.region_3d.view_perspective='ORTHO'
                sp.region_3d.view_rotation=Vector((0,1,0)).to_track_quat('-Z','Y')
                sp.shading.type='SOLID';sp.shading.light='STUDIO';sp.shading.color_type='TEXTURE'
                sp.overlay.show_overlays=False
    bpy.context.preferences.filepaths.save_version=0
    dest=R/'Model'/(name+'.blend')
    bpy.context.scene.render.filepath='//renders/'
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=False,relative_remap=False)
    data=dest.read_bytes()
    for t in (os.fsencode(R),os.fsencode(Path.home())):
        if len(t)>2:
            data=re.sub(re.escape(t)+rb'[^\0\r\n]{0,768}(?=\0)',lambda m:b'//'.ljust(len(m[0]),b'\0'),data)
    # The Blender reader also accepts a single Zstandard frame.
    import subprocess, shutil
    if shutil.which('zstd'):
        data=subprocess.run(['zstd','-q','-8','-c'],input=data,stdout=subprocess.PIPE,check=True).stdout
    dest.write_bytes(data)
if __name__=='__main__':
    info={n:single(n) for n in ['StarlightChibi','StarlightMuse']}
    target=R/'Docs'/'Starlight';target.mkdir(parents=True,exist_ok=True)
    (target/'geometry.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n','utf-8')
