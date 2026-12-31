"""Native vertex conventions from build/export_whale_v091.py."""
import bpy, numpy as np
from pathlib import Path

def export_npz_and_fbx(ob, key: str, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    me.calc_tangents()
    def arr(obj, field, width, t=np.float32):
        buf = np.empty(len(obj) * width, dtype=t)
        obj.foreach_get(field, buf)
        return buf.reshape(-1, width)
    idx = arr(me.loops, 'vertex_index', 1, np.int32).ravel()
    def rotate(buf): return buf[:, [0, 2, 1]] * np.float32([-1, 1, -1])
    def octa(v):
        v = v / np.maximum(np.abs(v).sum(1, keepdims=True), 1e-9)
        return np.where(v[:, 2:] >= 0, v[:, :2], (1.0 - np.abs(v[:, [1, 0]])) * np.where(v[:, :2] >= 0, 1.0, -1.0))
    v = rotate(arr(me.vertices, 'co', 3)[idx])
    n = octa(rotate(arr(me.loops, 'normal', 3)))
    t = octa(rotate(arr(me.loops, 'tangent', 3)))
    w = arr(me.loops, 'bitangent_sign', 1)
    enc = np.rint(t * 16383).astype(np.int32); enc &= 0x7fff
    enc[w[:, 0] > 0, 1] |= 0x8000
    uv = arr(me.uv_layers.active.data, 'uv', 2).astype('<f2')
    np.savez(str(NATIVE_TMP / key), pos=v, nor=np.rint(n * 32767).astype('<i2'), tan=enc.astype('<u2'), uv=uv)
    me.free_tangents()
    with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        bpy.ops.export_scene.fbx(
            filepath=str(out_dir / (key + ".fbx")),
            use_selection=True, object_types={'MESH'}, global_scale=1,
            apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE', bake_space_transform=True,
            axis_forward='-Z', axis_up='Y', mesh_smooth_type='OFF', use_mesh_modifiers=False,
            add_leaf_bones=False, bake_anim=False, path_mode='STRIP', use_custom_props=False,
        )
    return len(ob.data.polygons)

def export_set(objects,level,cache,root):
    global NATIVE_TMP
    NATIVE_TMP=cache
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:o.select_set(True)
    bpy.context.view_layer.objects.active=objects[0]
    bpy.ops.object.join()
    ob=bpy.context.object
    for hd,lod in [(True,level),(False,level-1)]:
        if lod not in (0,1,2):continue
        name='WhaleBayPost'+('HD' if hd else '')
        key=name+('' if not lod else '_LOD%d'%lod)
        for me in bpy.data.meshes:
            if me!=ob.data and me.name==key:me.name='unused'
        ob.name=ob.data.name=key
        ob.data.materials[0].name=name
        assert len(ob.data.materials)==1 and ob.data.name==key
        export_npz_and_fbx(ob,key,root/'Art'/name)
    print('Exported level',level,flush=True)
