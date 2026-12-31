"""Render real geometry in the saved scene. Blender 5.3, Cycles."""
import bpy,sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
s=bpy.context.scene
c=s.camera
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True
s.cycles.samples=16;s.cycles.max_bounces=4;s.cycles.use_denoising=True
def photo(where,at,mm,w,h,path,orth=0):
    c.location=where;c.rotation_euler=(Vector(at)-c.location).to_track_quat('-Z','Y').to_euler()
    c.data.type='ORTHO' if orth else 'PERSP'
    if orth:c.data.ortho_scale=orth
    else:c.data.lens=mm
    s.render.resolution_percentage=100;s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
(root/'Menu').mkdir(exist_ok=True)
(root/'Docs').mkdir(exist_ok=True)
for i,name in enumerate(['WhaleBayPost','WhaleBayPostHD']):
    photo(((-1)**i*56,-128,68),(0,0,8),48,512,512,root/'Menu'/(name+'_Icon.png'),125)
s.render.film_transparent=False
bpy.ops.mesh.primitive_plane_add(size=2800,location=(0,0,-.026))
m=bpy.data.materials.new('Studio floor');m.diffuse_color=(.35,.42,.46,1);bpy.context.object.data.materials.append(m)
photo((47,-153,54),(0,-2,7),45,1920,1140,root/'Docs'/'Plaza.png')
photo((-.7,-50,7.8),(0,-10,10),43,1500,1100,root/'Docs'/'Atrium.png')
photo((-58,118,78),(0,4,7),40,1440,960,root/'Docs'/'Dispatch.png')
photo((-23,-31,2.62),(-23,-13,2.73),24,1300,730,root/'Docs'/'Counter.png')
# Remove render-session metadata. Keep the original PNG pixels and color profile.
def remove_metadata(p):
    data=p.read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    result=bytearray(data[:8])
    i=8
    while i<len(data):
        end=i+12+int.from_bytes(data[i:i+4],'big')
        if data[i+4:i+8] not in (b'tEXt',b'zTXt',b'iTXt',b'eXIf'):
            result+=data[i:end]
        i=end
    assert i==len(data)
    p.write_bytes(result)
for d in ['Menu','Docs']:
    for p in (root/d).glob('*.png'):remove_metadata(p)
