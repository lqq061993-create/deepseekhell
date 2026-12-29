"""Open the shipped station in a disposable Blender process. Never save the scene."""
import json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
model = root / 'Model'
art = root / 'Art' / 'WhaleBayCity'
info = json.loads((root / 'Docs/mesh.json').read_text(encoding='utf8'))


def check_assembly():
    for name, count in info['assembly'].items():
        ob = bpy.data.objects[name]
        assert len(ob.data.polygons) == count, name
        assert ob.data.uv_layers.active and ob.data.materials, name
    print('Assembly checked:', len(info['assembly']), 'parts', flush=True)


bpy.ops.wm.open_mainfile(filepath=str(model / 'WhaleBayCity.blend'), load_ui=False)
check_assembly()
packed = [image for image in bpy.data.images if image.packed_file]
assert len(packed) == 5
for image in packed:
    path = image.filepath
    assert path.startswith('//../') and Path(bpy.path.abspath(path)).is_file(), path
    assert bytes(image.packed_file.data) == Path(bpy.path.abspath(path)).read_bytes(), path

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(model / 'WhaleBayCity.glb'))
check_assembly()

for suffix in ('_LOD2', '_LOD1', ''):
    key = 'WhaleBayCity' + suffix
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(art / (key + '.fbx')), use_image_search=False)
    ob, = (ob for ob in bpy.context.scene.objects if ob.type == 'MESH')
    bpy.context.view_layer.update()
    # FBX is Y-up. Include Blender's axis conversion on the imported object.
    corners = np.asarray([tuple(ob.matrix_world @ Vector(p)) for p in ob.bound_box])
    dimensions = np.ptp(corners, axis=0)
    assert np.allclose(dimensions, info[key]['bounds_m'], atol=.001), (key, dimensions)
    assert len(ob.data.polygons) == info[key]['triangles'] and ob.data.uv_layers.active, key
    print('FBX reimport:', key, len(ob.data.polygons), dimensions, flush=True)
