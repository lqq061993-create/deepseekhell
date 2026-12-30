"""Blender -b exporter for v0.9.1 WhaleBayCityHD & WhaleBayCity (Procedural Clean Lite) ONLY.
Renders 6 targeted HD verification previews + 512 Menu Icon, and exports all 6 FBX/NPZ LODs.
"""
import bpy
import bmesh
import math
import json
import os
import sys
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(r"e:\gemini\deepseekhell")
sys.path.insert(0, str(ROOT / "SourceModel"))
from station import build as build_station, shell as station_shell
from io_scene_fbx import export_fbx_bin
export_fbx_bin._gen_vid_path = lambda image, data: (bpy.path.basename(image.filepath),) * 2

ART = ROOT / "Art"
MENU = ROOT / "Menu"
RENDER_DIR = Path(r"e:\gemini\renders")
NATIVE_TMP = Path(os.environ.get("NATIVE_TMP", str(ROOT / "tmp_native")))
NATIVE_TMP.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene

def make_mat(mat_name: str, tex_base_name: str, with_normal_emissive=False):
    for old in list(bpy.data.materials):
        if old.name == mat_name or old.name.startswith(mat_name + "."):
            bpy.data.materials.remove(old, do_unlink=True)
    mat = bpy.data.materials.new(mat_name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs['Roughness'].default_value = 0.78
    if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = 0.14
    if 'Coat Weight' in bsdf.inputs: bsdf.inputs['Coat Weight'].default_value = 0.0
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(ART / tex_base_name / f"{tex_base_name}_BaseColor.png"))
    tex.image.pack()
    tex.image.filepath = f"//../Art/{tex_base_name}/{tex_base_name}_BaseColor.png"
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    if with_normal_emissive:
        ntex = nt.nodes.new('ShaderNodeTexImage')
        ntex.image = bpy.data.images.load(str(ART / tex_base_name / f"{tex_base_name}_Normal.png"))
        ntex.image.colorspace_settings.name = 'Non-Color'
        nmap = nt.nodes.new('ShaderNodeNormalMap'); nmap.inputs['Strength'].default_value = 0.85
        nt.links.new(ntex.outputs['Color'], nmap.inputs['Color'])
        nt.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
        etex = nt.nodes.new('ShaderNodeTexImage')
        etex.image = bpy.data.images.load(str(ART / tex_base_name / f"{tex_base_name}_Emissive.png"))
        nt.links.new(etex.outputs['Color'], bsdf.inputs['Emission Color'])
        bsdf.inputs['Emission Strength'].default_value = 1.65
    return mat

def station_parts_to_obj(key: str, parts, mat):
    vv, ff, uv, smooth = [], [], [], []
    for part in parts:
        if not part.f: continue
        ff.append(np.array(part.f, dtype=np.int32) + len(vv))
        vv.extend(part.v); uv.extend(part.uv); smooth.extend(part.smooth)
    v = np.asarray(vv, dtype=np.float32)
    f = np.concatenate(ff)
    uv = np.asarray(uv, dtype=np.float32).reshape(-1, 3, 2)
    a, b, c = v[f].transpose(1, 0, 2)
    t = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-9
    _, keep = np.unique(np.sort(f, axis=1), axis=0, return_index=True)
    clean = np.zeros(len(f), dtype=bool); clean[keep] = True
    t &= clean
    u0, u1, u2 = uv.transpose(1, 0, 2)
    du = u1 - u0; dv = u2 - u0
    bad = np.abs(du[:, 0]*dv[:, 1] - du[:, 1]*dv[:, 0]) < 1e-11
    if np.any(bad):
        uv[bad, 1, 0] = np.minimum(uv[bad, 0, 0] + 0.0001, 0.99999)
        uv[bad, 1, 1] = uv[bad, 0, 1]
        uv[bad, 2, 1] = np.minimum(uv[bad, 0, 1] + 0.0001, 0.99999)
    me = bpy.data.meshes.new(key)
    me.from_pydata(v.tolist(), [], f[t].tolist())
    me.materials.append(mat)
    lay = me.uv_layers.new(name='UVMap')
    lay.data.foreach_set('uv', uv[t].ravel())
    me.polygons.foreach_set('use_smooth', np.array(smooth, dtype=bool)[t])
    me.update()
    assert not me.validate(verbose=False)
    ob = bpy.data.objects.new(key, me)
    bpy.context.scene.collection.objects.link(ob)
    print(f"  [{key}] raw bounds: X=[{v[:,0].min():.3f}, {v[:,0].max():.3f}] Y=[{v[:,1].min():.3f}, {v[:,1].max():.3f}] Z=[{v[:,2].min():.3f}, {v[:,2].max():.3f}]", flush=True)
    return ob

def clean_and_clamp(ob, key: str, bounds_m, mat):
    me = ob.data
    me.name = key; ob.name = key
    co = np.empty(len(me.vertices) * 3, dtype=np.float32)
    me.vertices.foreach_get('co', co)
    pts = co.reshape(-1, 3)
    for ax, (lo, hi) in enumerate(bounds_m):
        cmin, cmax = float(pts[:, ax].min()), float(pts[:, ax].max())
        if abs(cmin - lo) > 1e-4 or abs(cmax - hi) > 1e-4:
            span = max(cmax - cmin, 1e-6)
            pts[:, ax] = lo + (pts[:, ax] - cmin) * ((hi - lo) / span)
    me.vertices.foreach_set('co', pts.ravel())
    me.update()
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bad = [f for f in bm.faces if f.calc_area() < 1e-6]
    if bad: bmesh.ops.delete(bm, geom=bad, context='FACES')
    bm.to_mesh(me); bm.free()
    uv_l = me.uv_layers.active
    buf = np.empty(len(me.loops) * 2, dtype=np.float32)
    uv_l.data.foreach_get('uv', buf)
    buf = np.clip(buf, 0.0002, 0.9998)
    uvt = buf.reshape(-1, 3, 2)
    du = uvt[:, 1] - uvt[:, 0]; dv = uvt[:, 2] - uvt[:, 0]
    bad_uv = np.abs(du[:, 0]*dv[:, 1] - du[:, 1]*dv[:, 0]) < 1e-9
    if np.any(bad_uv):
        uvt[bad_uv, 1, 0] = np.minimum(uvt[bad_uv, 0, 0] + 0.0005, 0.9998)
        uvt[bad_uv, 1, 1] = uvt[bad_uv, 0, 1]
        uvt[bad_uv, 2, 0] = uvt[bad_uv, 0, 0]
        uvt[bad_uv, 2, 1] = np.minimum(uvt[bad_uv, 0, 1] + 0.0005, 0.9998)
    uv_l.data.foreach_set('uv', uvt.ravel())
    me.materials.clear(); me.materials.append(mat)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    me.update(); me.validate(verbose=False)
    bm2 = bmesh.new(); bm2.from_mesh(me)
    bmesh.ops.triangulate(bm2, faces=bm2.faces[:])
    bad2 = [f for f in bm2.faces if f.calc_area() < 1e-6]
    if bad2: bmesh.ops.delete(bm2, geom=bad2, context='FACES')
    bm2.to_mesh(me); bm2.free()
    me.update()
    assert not me.validate(verbose=False)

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

def setup_render_studio(scene):
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 20; scene.cycles.use_denoising = True
    scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = 0.0
    w = bpy.data.worlds.new("W"); scene.world = w; w.use_nodes = True
    wnt = w.node_tree; wnt.nodes.clear()
    wout = wnt.nodes.new('ShaderNodeOutputWorld'); wbg = wnt.nodes.new('ShaderNodeBackground')
    wbg.inputs['Color'].default_value = (0.70, 0.76, 0.85, 1.0); wbg.inputs['Strength'].default_value = 1.05
    wnt.links.new(wbg.outputs['Background'], wout.inputs['Surface'])
    sd = bpy.data.lights.new("Sun", 'SUN'); sd.energy = 2.4; sd.angle = math.radians(10.0)
    so = bpy.data.objects.new("Sun", sd); so.rotation_euler = (math.radians(46), math.radians(14), math.radians(-30))
    scene.collection.objects.link(so)
    cd = bpy.data.cameras.new("Cam"); cd.clip_end = 5000.0
    co = bpy.data.objects.new("Cam", cd); scene.collection.objects.link(co); scene.camera = co
    return co, so

def snap(scene, cam, loc, tgt, lens, filepath, w, h, transparent=False):
    cam.location = Vector(loc); cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.film_transparent = transparent
    scene.render.resolution_x = w; scene.render.resolution_y = h
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA' if transparent else 'RGB'
    scene.render.filepath = str(filepath)
    bpy.ops.render.render(write_still=True)

stats = {}
W_BOUNDS = [(-200.0, 200.0), (-304.0, 304.0), (0.0, 154.4599)]
W_BOUNDS_L2 = [(-200.0, 200.0), (-304.0, 304.0), (0.0, 154.4598)]

print("=== Building v0.9.1 WhaleBayCityHD & WhaleBayCity (Procedural Clean Lite) ===", flush=True)
for lev in (0, 1, 2):
    scene = clear_scene()
    M = build_station(lev)
    parts = [part for n, part in M.items() if station_shell(n)]
    hd_suf = "" if lev == 0 else f"_LOD{lev}"
    hd_key = "WhaleBayCityHD" + hd_suf
    mat_preview = make_mat("WhaleBayCityHD_Preview", "WhaleBayCity", with_normal_emissive=(lev == 0))
    ob = station_parts_to_obj(hd_key, parts, mat_preview)

    if lev == 0 and "--skip-renders" not in sys.argv:
        cam, sun = setup_render_studio(scene)
        if "--quick-polish" in sys.argv:
            snap(scene, cam, (18, -280, 8.6), (-4, -246, 7.2), 38, RENDER_DIR / "v091_lanterns_strings_closeup.png", 1100, 760, False)
            sl_v = np.array(M['33 • Floating sky lanterns'].v)
            sl0 = sl_v[:280].mean(axis=0)
            snap(scene, cam, (float(sl0[0])+5.5, float(sl0[1])-6.5, float(sl0[2])+0.5), (float(sl0[0]), float(sl0[1]), float(sl0[2])+0.4), 52, RENDER_DIR / "v091_skylantern_closeup.png", 900, 900, False)
        else:
            # 1) Full station overview
            snap(scene, cam, (365, -605, 300), (0, 10, 44), 36, RENDER_DIR / "v091_whale_overview.png", 1280, 860, False)
            # 2) Close-up of HD 4-style lanterns + draped catenary lantern strings along arrival promenade & metro plaza!
            snap(scene, cam, (18, -280, 8.6), (-4, -246, 7.2), 38, RENDER_DIR / "v091_lanterns_strings_closeup.png", 1100, 760, False)
            # 3) Close-up of HD bamboo-ribbed Kongming Sky Lantern
            sl_v = np.array(M['33 • Floating sky lanterns'].v)
            sl0 = sl_v[:280].mean(axis=0)
            snap(scene, cam, (float(sl0[0])+5.5, float(sl0[1])-6.5, float(sl0[2])+0.5), (float(sl0[0]), float(sl0[1]), float(sl0[2])+0.4), 52, RENDER_DIR / "v091_skylantern_closeup.png", 900, 900, False)
            # 4) Exact before/after view of front canyon escalators, covered bridges & regional transfer towers!
            snap(scene, cam, (62, -205, 34), (58, -98, 22), 34, RENDER_DIR / "v091_canyon_escalator_fixed.png", 1100, 740, False)
            # 5) Exact before/after view of redesigned rear imperial staircase & zero-conflict landings!
            snap(scene, cam, (58, 84, 42), (0, 16, 26), 32, RENDER_DIR / "v091_rear_stairs_fixed.png", 1100, 740, False)
            # 6) Exact before/after view of covered upper skybridges & seamless rear palace joints!
            snap(scene, cam, (-140, 68, 86), (0, -25, 62), 32, RENDER_DIR / "v091_upper_seams_fixed.png", 1100, 740, False)
            # 7) 512 Menu Icon
            snap(scene, cam, (380, -640, 340), (0, 35, 38), 42, MENU / "WhaleBayCity_Icon.png", 512, 512, True)
        bpy.data.objects.remove(cam, do_unlink=True); bpy.data.objects.remove(sun, do_unlink=True)

    mat_hd = make_mat("WhaleBayCityHD", "WhaleBayCity", with_normal_emissive=False)
    ob.data.materials.clear(); ob.data.materials.append(mat_hd)
    ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
    tris_hd = export_npz_and_fbx(ob, hd_key, ART / "WhaleBayCityHD")
    stats[hd_key] = tris_hd
    print(f"  Exported {hd_key:26s}: {tris_hd:7,d} tris", flush=True)

    if lev == 1:
        mat_l = make_mat("WhaleBayCity", "WhaleBayCity", with_normal_emissive=False)
        ob.name = "WhaleBayCity"; ob.data.name = "WhaleBayCity"
        ob.data.materials.clear(); ob.data.materials.append(mat_l)
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        tris_l0 = export_npz_and_fbx(ob, "WhaleBayCity", ART / "WhaleBayCity")
        stats["WhaleBayCity"] = tris_l0
        print(f"  Exported {'WhaleBayCity':26s}: {tris_l0:7,d} tris (procedural clean LOD0!)", flush=True)
    elif lev == 2:
        mat_l = make_mat("WhaleBayCity", "WhaleBayCity", with_normal_emissive=False)
        ob.name = "WhaleBayCity_LOD1"; ob.data.name = "WhaleBayCity_LOD1"
        ob.data.materials.clear(); ob.data.materials.append(mat_l)
        ob.data.polygons.foreach_set("material_index", [0] * len(ob.data.polygons))
        clean_and_clamp(ob, "WhaleBayCity_LOD1", W_BOUNDS, mat_l)
        tris_l1 = export_npz_and_fbx(ob, "WhaleBayCity_LOD1", ART / "WhaleBayCity")
        stats["WhaleBayCity_LOD1"] = tris_l1
        print(f"  Exported {'WhaleBayCity_LOD1':26s}: {tris_l1:7,d} tris (procedural clean LOD1!)", flush=True)

        cur_f = len(ob.data.polygons)
        if cur_f > 25000:
            mod = ob.modifiers.new("Dec", 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = 23000.0 / cur_f
            mod.use_collapse_triangulate = True
            with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
                bpy.ops.object.modifier_apply(modifier=mod.name)
        clean_and_clamp(ob, "WhaleBayCity_LOD2", W_BOUNDS_L2, mat_l)
        tris_l2 = export_npz_and_fbx(ob, "WhaleBayCity_LOD2", ART / "WhaleBayCity")
        stats["WhaleBayCity_LOD2"] = tris_l2
        print(f"  Exported {'WhaleBayCity_LOD2':26s}: {tris_l2:7,d} tris", flush=True)

(NATIVE_TMP / "export_whale_v091_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf8")
print("\n=== WhaleBayCity v0.9.1 Export Complete ===", flush=True)
print(json.dumps(stats, indent=2), flush=True)
