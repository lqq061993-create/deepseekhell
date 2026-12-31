import bpy, pathlib
from mathutils import Vector
p=pathlib.Path(__file__).resolve().parent
sc=bpy.context.scene
o=[a for a in sc.objects if a.name.startswith('Star bronze pedestal support')]
assert len(o)==2
for ob in o:
    xx=ob.location.x
    ob.location=(xx,-60,6.225);ob.scale.z=11.75/5.7
    bpy.ops.mesh.primitive_cube_add(size=1,location=(xx,-60,.26))
    foot=bpy.context.object;foot.name='Star support carved stone footing';foot.scale=(1.5,1.5,.5)
    for c in list(foot.users_collection):c.objects.unlink(foot)
    next(c for c in bpy.data.collections if c.name.startswith('14')).objects.link(foot)
    foot.data.materials.append(bpy.data.materials['Park | ivory carved trim'])
for i in bpy.data.images:
    if i.packed_file and 'StarlightMuse_BaseColor.png' in i.filepath:i.filepath='//../SourceAsset/StarlightMuse/StarlightMuse_BaseColor.png'
sc.camera=bpy.data.objects['Overview'];bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(p/'Model'/'CangsunCastlePark.blend'))
for n in ('Overview','Entrance','Starlight'):
    sc.camera=bpy.data.objects[n]
    sc.render.filepath=str(p/'Docs'/(n+'.png'))
    bpy.ops.render.render(write_still=True)
print('Halo supports grounded and rerendered',flush=True)
