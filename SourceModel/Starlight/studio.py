"""利用已导出 GLB 制作正交图和图标。只在渲染副本中替换布光。"""
import os,bpy,math
from pathlib import Path
from mathutils import Vector
from math import radians
ROOT=Path(__file__).resolve().parents[2]
DOCS=ROOT/'Docs'/'Starlight'
PROOF=os.getenv('PROOF')
def aim(cam,where,tilt):
    target=Vector(where);direction=Vector((0,math.cos(radians(tilt)),-math.sin(radians(tilt))))
    cam.location=target-direction*90
    cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
def shader(mat,floor=False):
    nd=mat.node_tree.nodes;ln=mat.node_tree.links
    def node(t):return nd.new('ShaderNode'+t)
    def plug(a,b):
        if isinstance(a,bpy.types.NodeSocket):ln.new(a,b)
        elif isinstance(a,(int,float)) and b.type=='VECTOR':b.default_value=(a,)*3
        else:b.default_value=a
    def vec(op,a,b):
        t=node('VectorMath');t.operation=op
        plug(a,t.inputs[0]);plug(b,t.inputs[1])
        return t.outputs[1 if op in ('DOT_PRODUCT','DISTANCE') else 0]
    def op(kind,a,b):
        m=node('Math');m.operation=kind
        plug(a,m.inputs[0]);plug(b,m.inputs[1]);return m.outputs[0]
    def times(a,b):return op('MULTIPLY',a,b)
    def plus(a,b):return op('ADD',a,b)
    def mul(a,b):return vec('MULTIPLY',a,b)
    def add(a,b):return vec('ADD',a,b)
    def lit(v,power):return op('POWER',op('MAXIMUM',vec('DOT_PRODUCT',N,Vector(v).normalized()),0),power)
    def connection(name):
        sock=nd.get('Principled BSDF').inputs[name]
        return sock.links[0].from_socket if sock.is_linked else sock.default_value
    G=node('NewGeometry');N=G.outputs['Normal']
    ao=node('AmbientOcclusion');ao.inputs['Distance'].default_value=1.35 if not floor else 2.8
    ao.samples=3 if PROOF else 6
    if floor:
        dist=vec('DISTANCE',G.outputs['Position'],(0,0,0))
        grad=op('MINIMUM',1,times(.016,dist))
        col=add((.66,.66,.81),mul(grad,(.25,.26,.18)))
        col=mul(col,plus(.33,times(.67,ao.outputs[1])))
        # Soft pools of shade anchor each figure to the floor.
        for x in [-10.1,10.1]:
            sep=node('SeparateXYZ');ln.new(G.outputs['Position'],sep.inputs[0])
            dx=plus(sep.outputs['X'],-x)
            dy=plus(sep.outputs['Y'],-.5)
            fall=plus(times(times(dx,dx),-.017),times(times(dy,dy),-.032))
            col=mul(col,plus(1,times(-.21,op('EXPONENT',fall,1))))
    else:
        images={t.image.name.rsplit('_',1)[-1].split('.')[0]:t.outputs[0] for t in nd if t.type=='TEX_IMAGE' and t.image}
        base=images['BaseColor'];metal=connection('Metallic')
        rough=connection('Roughness')
        key=lit((-.53,-.72,.58),1.07)
        fill=lit((.8,-.35,.23),1.45)
        rim=lit((.85,.45,.76),3.5)
        bounce=lit((-.66,-.28,-.66),2.1)
        shine=lit((-.37,-.92,.31),38)
        soft=add(add((.36,.34,.46),mul(key,(.66,.61,.55))),add(mul(fill,(.43,.45,.55)),mul(rim,(.72,.53,.67))))
        col=mul(base,add(soft,mul(bounce,(.13,.09,.10))))
        col=add(col,mul(mul(shine,plus(.015,times(.50,metal))),(.89,.84,1)))
        col=add(col,mul(rim,(.045,.036,.07)))
        col=mul(col,plus(.53,times(.47,ao.outputs[1])))
        col=add(col,mul(images.get('Emissive',(0,0,0)),.61))
    out=node('Emission');ln.new(col,out.inputs[0])
    ln.new(out.outputs[0],next(t for t in nd if t.type=='OUTPUT_MATERIAL').inputs[0])
def render(title,views,w,h,scale,target=(0,0,16),tilt=0,icon=False,quality=12):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.render.engine='CYCLES'
    sc.cycles.samples=3 if PROOF else quality;sc.cycles.use_denoising=False
    sc.cycles.max_bounces=0;sc.cycles.use_adaptive_sampling=False
    sc.view_settings.view_transform='Standard'
    sc.render.resolution_percentage=100
    sc.render.resolution_x=w;sc.render.resolution_y=h
    sc.render.image_settings.file_format='PNG' if icon else 'JPEG'
    sc.render.image_settings.color_mode='RGBA' if icon else 'RGB'
    sc.render.image_settings.quality=96
    sc.render.film_transparent=icon
    if not icon:
        sc.world=bpy.data.worlds.new('Soft grey');sc.world.use_nodes=True
        sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.91,.92,.99,1)
        if tilt>0:
            bpy.ops.mesh.primitive_plane_add(size=1700,location=(0,0,-.005))
            mat=bpy.data.materials.new('Ground');mat.use_nodes=True
            bpy.context.object.data.materials.append(mat);shader(mat,True)
    for model,yaw,dx in views:
        name='Starlight'+model
        bpy.ops.object.select_all(action='DESELECT')
        bpy.ops.import_scene.gltf(filepath=str(ROOT/'Model'/(name+'.glb')))
        objs=[o for o in bpy.context.selected_objects if o.type=='MESH']
        assert len(objs)>=21
        for obj in objs:
            obj.rotation_mode='XYZ';obj.rotation_euler.z=radians(yaw);obj.location.x=dx
        for mat in {obj.data.materials[0] for obj in objs}:shader(mat)
    bpy.ops.object.camera_add()
    cam=bpy.context.object;cam.data.type='ORTHO'
    cam.data.ortho_scale=scale;cam.data.clip_end=2200
    sc.camera=cam;aim(cam,target,tilt)
    dest=ROOT/'Menu' if icon else DOCS
    dest.mkdir(exist_ok=True,parents=True)
    sc.render.filepath=str(dest/(title+('.png' if icon else '.jpg')))
    bpy.ops.render.render(write_still=True)
def main():
    if PROOF:
        render('Check',[('Chibi',-6,-10.1),('Muse',10,10.1)],1332,1100,42,tilt=5)
        render('CheckBack',[('Chibi',180,-10.1),('Muse',180,10.1)],1066,880,42)
        return
    render('Starlight',[('Chibi',-5,-10.1),('Muse',10,10.1)],2048,1730,41.8,tilt=5,quality=14)
    for name in ['Chibi','Muse']:
        render('Starlight'+name+'_Icon',[(name,12,0)],512,512,34.6,tilt=5,icon=True,quality=12)
        render('Starlight'+name,[(name,0,-19.6),(name,-90,1.1),(name,180,19.4)],2160,1278,59.9,quality=12)
    render('Details',[('Chibi',-15,0)],1380,1120,14.2,(0,0,26.68),1,quality=14)
if __name__=='__main__':main()
