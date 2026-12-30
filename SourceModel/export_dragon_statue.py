"""Export 4M-poly Drooling Dragon Statue (v2: rounder face, larger head, matte finish, gray tile + patterned marble plaza)
to 10x10 CS2 3-LOD FBX, 2K/512 PBR PNGs, 512 Menu Icon & native .npz."""
import bpy
import bmesh
import math
import os
import sys
import json
import numpy as np
from pathlib import Path
from mathutils import Vector, Matrix

ROOT = Path(r"e:\gemini\deepseekhell")
SRC_BLEND = Path(r"e:\gemini\chibi_christmas_dragon_4m.blend")
NAME = "DroolingDragonStatue"
ART_DIR = ROOT / "Art" / NAME
MENU_DIR = ROOT / "Menu"
RENDER_DIR = Path(r"e:\gemini\renders")
NATIVE_TMP = Path(os.environ.get("NATIVE_TMP", str(ROOT / "tmp_native")))
ART_DIR.mkdir(parents=True, exist_ok=True)
MENU_DIR.mkdir(parents=True, exist_ok=True)
RENDER_DIR.mkdir(parents=True, exist_ok=True)
NATIVE_TMP.mkdir(parents=True, exist_ok=True)

TARGET_HALF_LOT = 40.0   # 10x10 cells = 80m x 80m -> [-40, +40]
TARGET_HEIGHT = 46.0     # 46.00m grand monumental statue height!

# Open our updated 4M-poly master sculpt
bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1.0

# Remove studio setup objects (we'll create fresh clean lights/camera for icon & preview)
if "Studio_Setup" in bpy.data.collections:
    col_s = bpy.data.collections["Studio_Setup"]
    for o in list(col_s.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(col_s)

# 1. Measure current statue bounds and compute exact monumental scale to 46.00m tall (pedestal bottom at Z = 0.08m!)
mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
min_z = min(min((o.matrix_world @ v.co).z for v in o.data.vertices) for o in mesh_objs)
max_z = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in mesh_objs)
cur_h = max_z - min_z
scale_factor = (TARGET_HEIGHT - 0.08) / cur_h
z_offset = 0.08 - min_z * scale_factor

# 2. Collapse modifiers cleanly to game-ready base resolution (preserving 100% of sculpted geometry!)
subsurf_budget = {
    "CH_Head": 1,
    "CH_SantaHat_Trim": 1,
    "CH_SantaHat_PomPom": 1,
    "CH_SantaHat_Cloth": 1,
    "CH_Drool_Connected": 1,
    "CH_Eye_L": 1, "CH_Eye_R": 1,
    "CH_EyeRim_L": 1, "CH_EyeRim_R": 1,
    "CH_Mouth_Inner": 1, "CH_Mouth_Rim": 1,
    "CH_Base_Pedestal": 1,
    "CH_Base_Snow": 1,
}

for o in list(mesh_objs):
    sub = o.modifiers.get("Subsurf")
    if sub:
        lvl = subsurf_budget.get(o.name, 0)
        sub.levels = lvl
        sub.render_levels = lvl
bpy.context.view_layer.update()
deps = bpy.context.evaluated_depsgraph_get()

baked_objs = []
for o in list(mesh_objs):
    eo = o.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(eo)
    mw = o.matrix_world.copy()
    for v in me.vertices:
        wp = mw @ v.co
        v.co = Vector((wp.x * scale_factor, wp.y * scale_factor, wp.z * scale_factor + z_offset))
    me.update()
    no = bpy.data.objects.new(o.name + "_Baked", me)
    scene.collection.objects.link(no)
    baked_objs.append(no)
    bpy.data.objects.remove(o, do_unlink=True)

# Replace white snow disc (Mat_Snow_Base) with real-world honed dark warm-gray granite plinth deck!
m_snow = bpy.data.materials.get("Mat_Snow_Base")
if m_snow and m_snow.use_nodes:
    snt = m_snow.node_tree
    snt.nodes.clear()
    sout = snt.nodes.new('ShaderNodeOutputMaterial')
    sbsdf = snt.nodes.new('ShaderNodeBsdfPrincipled')
    sbsdf.inputs['Roughness'].default_value = 0.86
    sbsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in sbsdf.inputs:
        sbsdf.inputs['Specular IOR Level'].default_value = 0.08
    if 'Coat Weight' in sbsdf.inputs:
        sbsdf.inputs['Coat Weight'].default_value = 0.0
    stc = snt.nodes.new('ShaderNodeTexCoord')
    sno1 = snt.nodes.new('ShaderNodeTexNoise')
    sno1.inputs['Scale'].default_value = 2.4
    sno1.inputs['Detail'].default_value = 8.0
    sno1.inputs['Roughness'].default_value = 0.65
    snt.links.new(stc.outputs['Object'], sno1.inputs['Vector'])
    sramp = snt.nodes.new('ShaderNodeValToRGB')
    sramp.color_ramp.elements[0].position = 0.25
    sramp.color_ramp.elements[0].color = (0.11, 0.108, 0.115, 1.0)
    sramp.color_ramp.elements[1].position = 0.78
    sramp.color_ramp.elements[1].color = (0.19, 0.184, 0.190, 1.0)
    snt.links.new(sno1.outputs['Fac'], sramp.inputs['Fac'])
    snt.links.new(sramp.outputs['Color'], sbsdf.inputs['Base Color'])
    sbump = snt.nodes.new('ShaderNodeBump')
    sbump.inputs['Strength'].default_value = 0.12
    sbump.inputs['Distance'].default_value = 0.01
    snt.links.new(sno1.outputs['Fac'], sbump.inputs['Height'])
    snt.links.new(sbump.outputs['Normal'], sbsdf.inputs['Normal'])
    snt.links.new(sbsdf.outputs['BSDF'], sout.inputs['Surface'])

# 3. Build 10x10 Real-World Civic Granite Paving Tile Plaza + Warm Travertine & Basalt Patterned Marble Borders!
def make_gray_tile_mat(name="Mat_Plaza_GrayTiles"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.86
    bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.08
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.0

    tc = nt.nodes.new('ShaderNodeTexCoord')
    # Scale world meters (80m lot) -> ~1.6m x 1.6m staggered gray stone tiles!
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.31, 0.31, 0.31)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.squash = 1.0
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.022
    brick.inputs['Mortar Smooth'].default_value = 0.15
    brick.inputs['Bias'].default_value = 0.0
    brick.inputs['Brick Width'].default_value = 0.50
    brick.inputs['Row Height'].default_value = 0.50
    # Real-world flamed medium-dark civic granite pavers (Tokyo/Vienna plaza tone — no white glare!)
    brick.inputs['Color1'].default_value = (0.21, 0.215, 0.23, 1.0)
    brick.inputs['Color2'].default_value = (0.14, 0.145, 0.16, 1.0)
    brick.inputs['Mortar'].default_value = (0.065, 0.068, 0.075, 1.0)
    nt.links.new(mp.outputs['Vector'], brick.inputs['Vector'])

    # Subtle natural granite micro-speckle
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 18.0
    noise.inputs['Detail'].default_value = 6.0
    noise.inputs['Roughness'].default_value = 0.65
    nt.links.new(mp.outputs['Vector'], noise.inputs['Vector'])

    mix_grain = nt.nodes.new('ShaderNodeMix')
    mix_grain.data_type = 'RGBA'
    mix_grain.blend_type = 'SOFT_LIGHT'
    mix_grain.inputs['Factor'].default_value = 0.18
    nt.links.new(brick.outputs['Color'], mix_grain.inputs['A'])
    nt.links.new(noise.outputs['Color'], mix_grain.inputs['B'])
    nt.links.new(mix_grain.outputs['Result'], bsdf.inputs['Base Color'])

    # Subtle recessed mortar bevel in normal map
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.22
    bump.inputs['Distance'].default_value = 0.015
    nt.links.new(brick.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

def make_veined_marble_mat(name, base_col, vein_col, vein_scale=0.14, rough=0.78):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.10
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.0

    tc = nt.nodes.new('ShaderNodeTexCoord')
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.wave_profile = 'SIN'
    wave.inputs['Scale'].default_value = vein_scale
    wave.inputs['Distortion'].default_value = 8.5
    wave.inputs['Detail'].default_value = 6.0
    wave.inputs['Detail Scale'].default_value = 2.0
    wave.inputs['Detail Roughness'].default_value = 0.62
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (*base_col, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.70)
    el_mid.color = (*base_col, 1.0)
    ramp.color_ramp.elements[-1].position = 0.92
    ramp.color_ramp.elements[-1].color = (*vein_col, 1.0)
    nt.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])

    # Secondary fine cloudy mineral variation
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 0.35
    noise.inputs['Detail'].default_value = 5.0
    nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])

    math_n = nt.nodes.new('ShaderNodeMath')
    math_n.operation = 'MULTIPLY'
    math_n.inputs[1].default_value = 0.16
    nt.links.new(noise.outputs['Fac'], math_n.inputs[0])

    mix_v = nt.nodes.new('ShaderNodeMix')
    mix_v.data_type = 'RGBA'
    mix_v.blend_type = 'MIX'
    nt.links.new(math_n.outputs['Value'], mix_v.inputs['Factor'])
    nt.links.new(ramp.outputs['Color'], mix_v.inputs['A'])
    mix_v.inputs['B'].default_value = (*vein_col, 1.0)
    nt.links.new(mix_v.outputs['Result'], bsdf.inputs['Base Color'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.06
    bump.inputs['Distance'].default_value = 0.008
    nt.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

def make_patterned_marble_frieze_mat(name="Mat_Marble_Mosaic_Frieze"):
    """Ornamental inlaid geometric diamond-mosaic veined marble border pattern."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.78
    bsdf.inputs['Metallic'].default_value = 0.0
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.10
    if 'Coat Weight' in bsdf.inputs:
        bsdf.inputs['Coat Weight'].default_value = 0.0

    tc = nt.nodes.new('ShaderNodeTexCoord')
    # Rotate 45 deg for classic diamond marble inlay border along X & Y edges!
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(45.0))
    mp.inputs['Scale'].default_value = (0.65, 0.65, 0.65)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])

    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Scale'].default_value = 1.0
    nt.links.new(mp.outputs['Vector'], chk.inputs['Vector'])

    # Veined light Carrara marble + veined dark slate marble blended by diamond pattern
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs['Scale'].default_value = 0.22
    wave.inputs['Distortion'].default_value = 7.5
    wave.inputs['Detail'].default_value = 5.0
    nt.links.new(tc.outputs['Object'], wave.inputs['Vector'])

    ramp_light = nt.nodes.new('ShaderNodeValToRGB')
    ramp_light.color_ramp.elements[0].position = 0.0
    ramp_light.color_ramp.elements[0].color = (0.37, 0.35, 0.32, 1.0)
    ramp_light.color_ramp.elements[1].position = 0.88
    ramp_light.color_ramp.elements[1].color = (0.20, 0.19, 0.18, 1.0)
    nt.links.new(wave.outputs['Fac'], ramp_light.inputs['Fac'])

    ramp_dark = nt.nodes.new('ShaderNodeValToRGB')
    ramp_dark.color_ramp.elements[0].position = 0.0
    ramp_dark.color_ramp.elements[0].color = (0.085, 0.09, 0.10, 1.0)
    ramp_dark.color_ramp.elements[1].position = 0.86
    ramp_dark.color_ramp.elements[1].color = (0.26, 0.25, 0.24, 1.0)
    nt.links.new(wave.outputs['Fac'], ramp_dark.inputs['Fac'])

    mix_m = nt.nodes.new('ShaderNodeMix')
    mix_m.data_type = 'RGBA'
    nt.links.new(chk.outputs['Fac'], mix_m.inputs['Factor'])
    nt.links.new(ramp_light.outputs['Color'], mix_m.inputs['A'])
    nt.links.new(ramp_dark.outputs['Color'], mix_m.inputs['B'])
    nt.links.new(mix_m.outputs['Result'], bsdf.inputs['Base Color'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.01
    nt.links.new(chk.outputs['Fac'], bump.inputs['Height'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat

mat_gray_tiles   = make_gray_tile_mat("Mat_Plaza_GrayTiles")
mat_marble_light = make_veined_marble_mat("Mat_Marble_Light", (0.36, 0.34, 0.31), (0.18, 0.17, 0.16), vein_scale=0.14, rough=0.80)
mat_marble_dark  = make_veined_marble_mat("Mat_Marble_Dark",  (0.085, 0.09, 0.10), (0.26, 0.25, 0.24), vein_scale=0.18, rough=0.78)
mat_marble_frieze = make_patterned_marble_frieze_mat("Mat_Marble_Mosaic_Frieze")

def add_box_mesh(name, x0, x1, y0, y1, z0, z1, mat, sub_xy=1):
    bm = bmesh.new()
    if sub_xy <= 1:
        cx, cy, cz = 0.5*(x0+x1), 0.5*(y0+y1), 0.5*(z0+z1)
        sx, sy, sz = (x1-x0), (y1-y0), (z1-z0)
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
    else:
        # Subdivided slab for crisp, distortion-free UV baking of paving tiles!
        xs = [x0 + (x1 - x0) * i / sub_xy for i in range(sub_xy + 1)]
        ys = [y0 + (y1 - y0) * j / sub_xy for j in range(sub_xy + 1)]
        top = [[bm.verts.new(Vector((x, y, z1))) for x in xs] for j, y in enumerate(ys)]
        bot = [[bm.verts.new(Vector((x, y, z0))) for x in xs] for j, y in enumerate(ys)]
        for j in range(sub_xy):
            for i in range(sub_xy):
                bm.faces.new((top[j][i], top[j][i+1], top[j+1][i+1], top[j+1][i]))
                bm.faces.new((bot[j][i], bot[j+1][i], bot[j+1][i+1], bot[j][i+1]))
        # 4 outer sides
        for i in range(sub_xy):
            bm.faces.new((bot[0][i], bot[0][i+1], top[0][i+1], top[0][i]))
            bm.faces.new((bot[-1][i+1], bot[-1][i], top[-1][i], top[-1][i+1]))
        for j in range(sub_xy):
            bm.faces.new((bot[j+1][0], bot[j][0], top[j][0], top[j+1][0]))
            bm.faces.new((bot[j][-1], bot[j+1][-1], top[j+1][-1], top[j][-1]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob

def add_ring_slab(name, r_in, r_out, z0, z1, segs, mat):
    bm = bmesh.new()
    b_in, b_out, t_in, t_out = [], [], [], []
    for k in range(segs):
        a = 2.0 * math.pi * k / segs
        ca, sa = math.cos(a), math.sin(a)
        b_in.append(bm.verts.new(Vector((ca*r_in, sa*r_in, z0))))
        b_out.append(bm.verts.new(Vector((ca*r_out, sa*r_out, z0))))
        t_in.append(bm.verts.new(Vector((ca*r_in, sa*r_in, z1))))
        t_out.append(bm.verts.new(Vector((ca*r_out, sa*r_out, z1))))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((t_in[k], t_out[k], t_out[kn], t_in[kn]))
        bm.faces.new((b_out[k], b_in[k], b_in[kn], b_out[kn]))
        bm.faces.new((b_out[k], b_out[kn], t_out[kn], t_out[k]))
        bm.faces.new((b_in[kn], b_in[k], t_in[k], t_in[kn]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob

# Exact 80m x 80m matte gray stone tile plaza base (Z = 0.00 -> 0.08)
baked_objs.append(add_box_mesh("Plaza_BaseSlab", -40.0, 40.0, -40.0, 40.0, 0.0, 0.08, mat_gray_tiles, sub_xy=4))

# Outer 3-band Patterned Veined Marble Perimeter Border around the 80m x 80m lot (zero overlapping geometry!)
# North, East, West full spans between corner plinths (±36.0..±40.0); South split cleanly around the front entrance (±5.3)!
# 1) Outer honed light veined marble curb (±38.7..±40.0)
baked_objs.append(add_box_mesh("Plaza_MarbleOuter_N",  -36.0,  36.0,  38.7, 40.0, 0.08, 0.125, mat_marble_light))
baked_objs.append(add_box_mesh("Plaza_MarbleOuter_SL", -36.0,  -5.3, -40.0,-38.7, 0.08, 0.125, mat_marble_light))
baked_objs.append(add_box_mesh("Plaza_MarbleOuter_SR",   5.3,  36.0, -40.0,-38.7, 0.08, 0.125, mat_marble_light))
baked_objs.append(add_box_mesh("Plaza_MarbleOuter_W",  -40.0, -38.7, -36.0, 36.0, 0.08, 0.125, mat_marble_light))
baked_objs.append(add_box_mesh("Plaza_MarbleOuter_E",   38.7,  40.0, -36.0, 36.0, 0.08, 0.125, mat_marble_light))
# 2) Patterned diamond-mosaic marble frieze (±36.7..±38.7)
baked_objs.append(add_box_mesh("Plaza_MarbleFrieze_N",  -36.0,  36.0,  36.7, 38.7, 0.08, 0.114, mat_marble_frieze))
baked_objs.append(add_box_mesh("Plaza_MarbleFrieze_SL", -36.0,  -5.3, -38.7,-36.7, 0.08, 0.114, mat_marble_frieze))
baked_objs.append(add_box_mesh("Plaza_MarbleFrieze_SR",   5.3,  36.0, -38.7,-36.7, 0.08, 0.114, mat_marble_frieze))
baked_objs.append(add_box_mesh("Plaza_MarbleFrieze_W",  -38.7, -36.7, -36.0, 36.0, 0.08, 0.114, mat_marble_frieze))
baked_objs.append(add_box_mesh("Plaza_MarbleFrieze_E",   36.7,  38.7, -36.0, 36.0, 0.08, 0.114, mat_marble_frieze))
# 3) Inner dark veined marble accent trim (±36.0..±36.7)
baked_objs.append(add_box_mesh("Plaza_MarbleInner_N",  -36.0,  36.0,  36.0, 36.7, 0.08, 0.120, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_MarbleInner_SL", -36.0,  -5.3, -36.7,-36.0, 0.08, 0.120, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_MarbleInner_SR",   5.3,  36.0, -36.7,-36.0, 0.08, 0.120, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_MarbleInner_W",  -36.7, -36.0, -36.0, 36.0, 0.08, 0.120, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_MarbleInner_E",   36.0,  36.7, -36.0, 36.0, 0.08, 0.120, mat_marble_dark))
# 4) Four corner marble plinth medallions (exact ±36.0..±40.0 corners, zero overlap!)
for sx in (-1, 1):
    for sy in (-1, 1):
        cx0, cx1 = (36.0, 40.0) if sx > 0 else (-40.0, -36.0)
        cy0, cy1 = (36.0, 40.0) if sy > 0 else (-40.0, -36.0)
        baked_objs.append(add_box_mesh(f"Plaza_Corner_{sx}_{sy}", cx0, cx1, cy0, cy1, 0.08, 0.130, mat_marble_light))
        ix0, ix1 = (36.8, 39.2) if sx > 0 else (-39.2, -36.8)
        iy0, iy1 = (36.8, 39.2) if sy > 0 else (-39.2, -36.8)
        baked_objs.append(add_box_mesh(f"Plaza_CornerIn_{sx}_{sy}", ix0, ix1, iy0, iy1, 0.130, 0.140, mat_marble_dark))

# Front Entrance Marble-Edged Promenade (X in [-5.3, +5.3], Y from -40.0 cleanly to outer marble ring -26.8!)
baked_objs.append(add_box_mesh("Plaza_Avenue_Walk",    -3.6,  3.6, -40.0, -24.2, 0.08, 0.126, mat_marble_light))
baked_objs.append(add_box_mesh("Plaza_Avenue_Trim_W",  -4.4, -3.6, -40.0, -26.8, 0.08, 0.132, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_Avenue_Trim_E",   3.6,  4.4, -40.0, -26.8, 0.08, 0.132, mat_marble_dark))
baked_objs.append(add_box_mesh("Plaza_Avenue_Mosaic_W",-5.3, -4.4, -40.0, -26.8, 0.08, 0.118, mat_marble_frieze))
baked_objs.append(add_box_mesh("Plaza_Avenue_Mosaic_E", 4.4,  5.3, -40.0, -26.8, 0.08, 0.118, mat_marble_frieze))

# Concentric Patterned Veined Marble Apron around the giant statue pedestal (r=16.4..27.4m, distinct Z heights!)
baked_objs.append(add_ring_slab("Plaza_Ring_DarkIn",   16.4, 17.5, 0.08, 0.126, 64, mat_marble_dark))
baked_objs.append(add_ring_slab("Plaza_Ring_Walk",     17.5, 24.4, 0.08, 0.110, 64, mat_marble_light))
baked_objs.append(add_ring_slab("Plaza_Ring_Mosaic",   24.4, 26.5, 0.08, 0.116, 64, mat_marble_frieze))
baked_objs.append(add_ring_slab("Plaza_Ring_DarkOut",  26.5, 27.4, 0.08, 0.122, 64, mat_marble_dark))

# ------------------------------------------------------------------
# 3.5 Render fresh 512x512 Menu Icon + Plaza Overview Preview BEFORE collapsing materials!
# ------------------------------------------------------------------
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.exposure = 0.0

# Clean neutral outdoor sky world + soft sunlight for realistic architectural preview
if not scene.world:
    scene.world = bpy.data.worlds.new("PreviewWorld")
scene.world.use_nodes = True
wnt = scene.world.node_tree
wnt.nodes.clear()
wout = wnt.nodes.new('ShaderNodeOutputWorld')
wbg = wnt.nodes.new('ShaderNodeBackground')
wbg.inputs['Color'].default_value = (0.72, 0.78, 0.86, 1.0)
wbg.inputs['Strength'].default_value = 1.05
wnt.links.new(wbg.outputs['Background'], wout.inputs['Surface'])

sun_d = bpy.data.lights.new("PreviewSun", 'SUN')
sun_d.energy = 2.6
sun_d.angle = math.radians(12.0)
sun_o = bpy.data.objects.new("PreviewSun", sun_d)
sun_o.rotation_euler = (math.radians(48), math.radians(12), math.radians(-32))
scene.collection.objects.link(sun_o)

cam_d = bpy.data.cameras.new("PreviewCam")
cam_o = bpy.data.objects.new("PreviewCam", cam_d)
scene.collection.objects.link(cam_o)
scene.camera = cam_o

def aim_cam(loc, target, lens=42):
    cam_o.location = Vector(loc)
    cam_o.data.lens = lens
    cam_o.rotation_euler = (Vector(target) - cam_o.location).to_track_quat('-Z', 'Y').to_euler()

# A) Overview of entire 10x10 gray-tile + marble-border plaza & statue
scene.render.film_transparent = False
scene.render.resolution_x = 1024
scene.render.resolution_y = 768
scene.render.image_settings.file_format = 'PNG'
aim_cam((54.0, -76.0, 52.0), (0.0, -2.0, 16.0), lens=38)
scene.render.filepath = str(RENDER_DIR / "v070_dragon_overview.png")
bpy.ops.render.render(write_still=True)

# B) Crisp 512x512 Transparent RGBA CS2 Menu Icon!
scene.render.film_transparent = True
scene.render.resolution_x = 512
scene.render.resolution_y = 512
scene.render.image_settings.color_mode = 'RGBA'
aim_cam((34.0, -68.0, 32.0), (0.0, 0.0, 21.0), lens=44)
scene.render.filepath = str(MENU_DIR / f"{NAME}_Icon.png")
bpy.ops.render.render(write_still=True)

# Remove temporary preview camera & sun before joining/baking
bpy.data.objects.remove(cam_o, do_unlink=True)
bpy.data.objects.remove(sun_o, do_unlink=True)
scene.render.film_transparent = False

# Helper for rock-solid Blender 5.x operator context override (both GUI and headless -b!)
def run_op(op_fn, active, selected=None, **kwargs):
    if selected is None:
        selected = [active]
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(o in selected)
    bpy.context.view_layer.objects.active = active
    if bpy.app.background:
        with bpy.context.temp_override(active_object=active, object=active,
                                       selected_objects=list(selected),
                                       selected_editable_objects=list(selected)):
            return op_fn(**kwargs)
    win = bpy.context.window or bpy.context.window_manager.windows[0]
    area = next((a for a in win.screen.areas if a.type == 'VIEW_3D'), win.screen.areas[0])
    reg = next((r for r in area.regions if r.type == 'WINDOW'), area.regions[0])
    with bpy.context.temp_override(window=win, area=area, region=reg, active_object=active,
                                   object=active, selected_objects=list(selected),
                                   selected_editable_objects=list(selected)):
        return op_fn(**kwargs)

# 4. Join all meshes into ONE clean LOD0 candidate, triangulate, verify exact [46.00m] height & triangle budget
run_op(bpy.ops.object.join, baked_objs[0], baked_objs)
lod0 = baked_objs[0]
lod0.name = NAME
lod0.data.name = NAME

# Normalize exact height to 46.00m cleanly
zs = [v.co.z for v in lod0.data.vertices]
minz, maxz = min(zs), max(zs)
if abs(maxz - TARGET_HEIGHT) > 1e-4:
    for v in lod0.data.vertices:
        if v.co.z > 0.15:
            v.co.z = 0.15 + (v.co.z - 0.15) * ((TARGET_HEIGHT - 0.15) / (maxz - 0.15))
    lod0.data.update()

bm_t = bmesh.new()
bm_t.from_mesh(lod0.data)
bmesh.ops.triangulate(bm_t, faces=bm_t.faces[:])
bm_t.to_mesh(lod0.data)
bm_t.free()
lod0.data.update()

raw_tris = len(lod0.data.polygons)
print(f"HD LOD0 pre-decimate tris: {raw_tris}", flush=True)
if raw_tris > 148000:
    dec = lod0.modifiers.new("DecimateHD", 'DECIMATE')
    dec.ratio = 145000.0 / raw_tris
    dec.use_collapse_triangulate = True
    run_op(bpy.ops.object.modifier_apply, lod0, [lod0], modifier=dec.name)
    print(f"HD LOD0 post-decimate tris: {len(lod0.data.polygons)}", flush=True)

# 5. Clean Single-Atlas UV Unwrap on LOD0 (Preserves existing Skirt UV in UV_Orig for baking!)
me0 = lod0.data
if not me0.uv_layers:
    me0.uv_layers.new(name="UV_Orig")
else:
    me0.uv_layers[0].name = "UV_Orig"
for mat in me0.materials:
    if mat and mat.use_nodes:
        nt = mat.node_tree
        for l in list(nt.links):
            if l.from_node.type == 'TEX_COORD' and l.from_socket.name == 'UV':
                uvn = nt.nodes.new('ShaderNodeUVMap')
                uvn.uv_map = "UV_Orig"
                nt.links.new(uvn.outputs['UV'], l.to_socket)

bake_uv = me0.uv_layers.new(name="UVMap")
me0.uv_layers.active = bake_uv
me0.uv_layers.active_index = len(me0.uv_layers) - 1

run_op(bpy.ops.object.mode_set, lod0, [lod0], mode='EDIT')
run_op(bpy.ops.mesh.select_all, lod0, [lod0], action='SELECT')
run_op(bpy.ops.uv.smart_project, lod0, [lod0], angle_limit=math.radians(66.0), island_margin=0.003, area_weight=0.0, correct_aspect=True, scale_to_bounds=True)
run_op(bpy.ops.object.mode_set, lod0, [lod0], mode='OBJECT')

uv_buf = np.empty(len(me0.loops) * 2, dtype=np.float32)
bake_uv.data.foreach_get('uv', uv_buf)
uv_buf = np.clip(uv_buf, 0.001, 0.998)
uv_tris = uv_buf.reshape(-1, 3, 2)
u0, u1, u2 = uv_tris[:, 0], uv_tris[:, 1], uv_tris[:, 2]
du, dv = u1 - u0, u2 - u0
bad_uv = np.abs(du[:, 0]*dv[:, 1] - du[:, 1]*dv[:, 0]) < 1e-9
if np.any(bad_uv):
    uv_tris[bad_uv, 1, 0] = uv_tris[bad_uv, 0, 0] + 0.0008
    uv_tris[bad_uv, 1, 1] = uv_tris[bad_uv, 0, 1]
    uv_tris[bad_uv, 2, 0] = uv_tris[bad_uv, 0, 0]
    uv_tris[bad_uv, 2, 1] = uv_tris[bad_uv, 0, 1] + 0.0008
bake_uv.data.foreach_set('uv', uv_tris.ravel())
me0.update()

# 6. Bake 2048x2048 CS2 PBR Textures (BaseColor, Normal, Emissive, Matte MaskMap, ControlMask)
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.bake.margin = 12
scene.render.bake.use_clear = True
scene.view_settings.view_transform = 'Standard'
scene.view_settings.exposure = 0.0

def make_bake_img(img_name, size=2048, is_data=False):
    if img_name in bpy.data.images:
        bpy.data.images.remove(bpy.data.images[img_name])
    im = bpy.data.images.new(img_name, width=size, height=size, alpha=True, float_buffer=False)
    if is_data:
        im.colorspace_settings.name = 'Non-Color'
    return im

def set_active_bake_node(img):
    for mat in me0.materials:
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bn = nt.nodes.get("__BAKE_TARGET__")
        if bn is None:
            bn = nt.nodes.new('ShaderNodeTexImage')
            bn.name = "__BAKE_TARGET__"
        bn.image = img
        for n in nt.nodes:
            n.select = False
        bn.select = True
        nt.nodes.active = bn

# A) Bake BaseColor
saved_metallic = {}
for mat in me0.materials:
    if mat and mat.use_nodes:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf and bsdf.inputs['Metallic'].default_value > 0.01:
            saved_metallic[mat.name] = bsdf.inputs['Metallic'].default_value
            bsdf.inputs['Metallic'].default_value = 0.0

img_bc = make_bake_img(NAME + "_BaseColor", 2048, is_data=False)
set_active_bake_node(img_bc)
scene.render.bake.use_pass_direct = False
scene.render.bake.use_pass_indirect = False
scene.render.bake.use_pass_color = True
run_op(bpy.ops.object.bake, lod0, [lod0], type='DIFFUSE')
# Soft HDR albedo shoulder: prevent pure-white blowout under CS2 noon sunlight (compress >0.78 -> max 0.84 sRGB)
px_bc = np.empty(2048 * 2048 * 4, dtype=np.float32)
img_bc.pixels.foreach_get(px_bc)
bc_arr = px_bc.reshape((2048, 2048, 4))
rgb = bc_arr[:, :, :3]
over = np.maximum(0.0, rgb - 0.78)
bc_arr[:, :, :3] = np.clip(np.minimum(rgb, 0.78) + over * (0.06 / 0.22), 0.0, 0.84)
bc_arr[:, :, 3] = 1.0
img_bc.pixels.foreach_set(bc_arr.ravel())
bc_path = ART_DIR / f"{NAME}_BaseColor.png"
img_bc.filepath_raw = str(bc_path)
img_bc.file_format = 'PNG'
img_bc.save()
print("Baked BaseColor (HDR-safe albedo):", bc_path, flush=True)

for mname, mval in saved_metallic.items():
    mat = bpy.data.materials[mname]
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf:
        bsdf.inputs['Metallic'].default_value = mval

# B) Bake Emissive (ONLY night warm tree bulbs)
for mat in me0.materials:
    if mat and mat.use_nodes:
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf and 'Emission Strength' in bsdf.inputs:
            bsdf.inputs['Emission Strength'].default_value = 1.0 if mat.name == "Mat_Warm_Bulb" else 0.0

img_em = make_bake_img(NAME + "_Emissive", 2048, is_data=False)
set_active_bake_node(img_em)
run_op(bpy.ops.object.bake, lod0, [lod0], type='EMIT')
em_path = ART_DIR / f"{NAME}_Emissive.png"
img_em.filepath_raw = str(em_path)
img_em.file_format = 'PNG'
img_em.save()
print("Baked Emissive:", em_path, flush=True)

# C) Bake Tangent-Space Normal Map (includes tile mortar seams & marble veins!)
img_nm = make_bake_img(NAME + "_Normal", 2048, is_data=True)
set_active_bake_node(img_nm)
scene.render.bake.normal_space = 'TANGENT'
run_op(bpy.ops.object.bake, lod0, [lod0], type='NORMAL')
nm_path = ART_DIR / f"{NAME}_Normal.png"
img_nm.filepath_raw = str(nm_path)
img_nm.file_format = 'PNG'
img_nm.save()
print("Baked Normal:", nm_path, flush=True)

# D) Bake Matte CS2 MaskMap (R=Metallic, G=0 Coat (NO lacquer gloss!), B=0, A=Low Architectural Smoothness)
img_mm_tmp = make_bake_img(NAME + "_MaskTmp", 2048, is_data=True)
for mat in me0.materials:
    if not mat or not mat.use_nodes:
        continue
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    metal = float(bsdf.inputs['Metallic'].default_value) if bsdf else 0.0
    rough = float(bsdf.inputs['Roughness'].default_value) if bsdf else 0.84
    # Strictly suppress unnecessary CS2 specular highlights:
    # Coat = 0.0 everywhere; non-metals capped <= 0.30 smoothness (drool <= 0.45, gold <= 0.48)
    if mat.name == "Mat_Gold":
        metal = 0.72
        smooth = 0.48
    elif mat.name == "Mat_Drool":
        metal = 0.0
        smooth = 0.45
    else:
        metal = 0.0
        smooth = max(0.08, min(0.30, 1.0 - rough))
    coat = 0.0
    out_n = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    em_n = nt.nodes.new('ShaderNodeEmission')
    em_n.inputs['Color'].default_value = (metal, coat, smooth, 1.0)
    em_n.inputs['Strength'].default_value = 1.0
    if out_n:
        nt.links.new(em_n.outputs['Emission'], out_n.inputs['Surface'])
set_active_bake_node(img_mm_tmp)
run_op(bpy.ops.object.bake, lod0, [lod0], type='EMIT')

px_mm = np.empty(2048 * 2048 * 4, dtype=np.float32)
img_mm_tmp.pixels.foreach_get(px_mm)
mm_arr = px_mm.reshape((2048, 2048, 4))
mm_out = np.zeros((2048, 2048, 4), dtype=np.float32)
mm_out[:, :, 0] = np.clip(mm_arr[:, :, 0], 0.0, 1.0)  # R: Metallic
mm_out[:, :, 1] = 0.0                                  # G: Coat = 0 (no plastic clearcoat!)
mm_out[:, :, 2] = 0.0                                  # B: 0
mm_out[:, :, 3] = np.clip(mm_arr[:, :, 2], 0.08, 0.50) # A: Smoothness (matte architectural!)

img_mm = make_bake_img(NAME + "_MaskMap", 2048, is_data=True)
img_mm.pixels.foreach_set(mm_out.ravel())
img_mm.filepath_raw = str(ART_DIR / f"{NAME}_MaskMap.png")
img_mm.file_format = 'PNG'
img_mm.save()

ctrl_out = np.zeros((2048, 2048, 4), dtype=np.float32)
ctrl_out[:, :, 3] = 1.0
img_ctrl = make_bake_img(NAME + "_ControlMask", 2048, is_data=True)
img_ctrl.pixels.foreach_set(ctrl_out.ravel())
img_ctrl.filepath_raw = str(ART_DIR / f"{NAME}_ControlMask.png")
img_ctrl.file_format = 'PNG'
img_ctrl.save()

# 7. Strip extra UV layers & replace all materials with ONE single CS2 material named DroolingDragonStatue!
while len(me0.uv_layers) > 1:
    for uvl in list(me0.uv_layers):
        if uvl.name != "UVMap":
            me0.uv_layers.remove(uvl)
            break

mat_single = bpy.data.materials.new(NAME)
mat_single.use_nodes = True
snt = mat_single.node_tree
sbsdf = next(n for n in snt.nodes if n.type == 'BSDF_PRINCIPLED')
tex_bc = snt.nodes.new('ShaderNodeTexImage')
tex_bc.image = bpy.data.images.load(str(ART_DIR / f"{NAME}_BaseColor.png"))
tex_bc.image.filepath = f"//../Art/{NAME}/{NAME}_BaseColor.png"
snt.links.new(tex_bc.outputs['Color'], sbsdf.inputs['Base Color'])

me0.materials.clear()
me0.materials.append(mat_single)
me0.polygons.foreach_set("material_index", [0] * len(me0.polygons))
me0.polygons.foreach_set("use_smooth", [True] * len(me0.polygons))
me0.update()

def clean_mesh_for_cs2(obj, key_name):
    me = obj.data
    me.name = key_name
    obj.name = key_name
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bad_f = [f for f in bm.faces if f.calc_area() < 1e-6]
    if bad_f:
        bmesh.ops.delete(bm, geom=bad_f, context='FACES')
    bm.to_mesh(me)
    bm.free()
    uv_l = me.uv_layers.active
    buf = np.empty(len(me.loops) * 2, dtype=np.float32)
    uv_l.data.foreach_get('uv', buf)
    buf = np.clip(buf, 0.001, 0.998)
    uvt = buf.reshape(-1, 3, 2)
    du = uvt[:, 1] - uvt[:, 0]
    dv = uvt[:, 2] - uvt[:, 0]
    bad = np.abs(du[:, 0]*dv[:, 1] - du[:, 1]*dv[:, 0]) < 1e-9
    if np.any(bad):
        uvt[bad, 1, 0] = uvt[bad, 0, 0] + 0.0008
        uvt[bad, 1, 1] = uvt[bad, 0, 1]
        uvt[bad, 2, 0] = uvt[bad, 0, 0]
        uvt[bad, 2, 1] = uvt[bad, 0, 1] + 0.0008
    uv_l.data.foreach_set('uv', uvt.ravel())
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    me.update()
    me.validate(verbose=False)
    bm2 = bmesh.new()
    bm2.from_mesh(me)
    bmesh.ops.triangulate(bm2, faces=bm2.faces[:])
    bad_f2 = [f for f in bm2.faces if f.calc_area() < 1e-6]
    if bad_f2:
        bmesh.ops.delete(bm2, geom=bad_f2, context='FACES')
    bm2.to_mesh(me); bm2.free()
    me.update()
    assert not me.validate(verbose=False)

from io_scene_fbx import export_fbx_bin
export_fbx_bin._gen_vid_path = lambda image, data: (bpy.path.basename(image.filepath),) * 2

def export_native_npz(ob, key):
    me = ob.data
    me.calc_tangents()
    def arr(obj, field, width, t=np.float32):
        buf = np.empty(len(obj) * width, dtype=t)
        obj.foreach_get(field, buf)
        return buf.reshape(-1, width)
    idx = arr(me.loops, 'vertex_index', 1, np.int32).ravel()
    def rotate(buf):
        return buf[:, [0, 2, 1]] * np.float32([-1, 1, -1])
    def octa(v):
        v = v / np.maximum(np.abs(v).sum(1, keepdims=True), 1e-9)
        return np.where(v[:, 2:] >= 0, v[:, :2], (1.0 - np.abs(v[:, [1, 0]])) * np.where(v[:, :2] >= 0, 1.0, -1.0))
    v = rotate(arr(me.vertices, 'co', 3)[idx])
    n = octa(rotate(arr(me.loops, 'normal', 3)))
    t = octa(rotate(arr(me.loops, 'tangent', 3)))
    w = arr(me.loops, 'bitangent_sign', 1)
    enc = np.rint(t * 16383).astype(np.int32)
    enc &= 0x7fff
    enc[w[:, 0] > 0, 1] |= 0x8000
    uv = arr(me.uv_layers.active.data, 'uv', 2).astype('<f2')
    np.savez(str(NATIVE_TMP / key), pos=v, nor=np.rint(n * 32767).astype('<i2'), tan=enc.astype('<u2'), uv=uv)
    me.free_tangents()

def export_fbx_and_npz(ob, key, out_dir=None, mat_name=None):
    if out_dir is None:
        out_dir = ART_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    if mat_name and ob.data.materials:
        ob.data.materials[0].name = mat_name
    # Guarantee exact [-40, 40] x [-40, 40] x [0, 46] bounds FIRST, then clean any collapsed sliver triangles!
    co = np.empty(len(ob.data.vertices) * 3, dtype=np.float32)
    ob.data.vertices.foreach_get('co', co)
    pts = co.reshape(-1, 3)
    for ax, (lo, hi) in enumerate([(-40.0, 40.0), (-40.0, 40.0), (0.0, TARGET_HEIGHT)]):
        cmin, cmax = float(pts[:, ax].min()), float(pts[:, ax].max())
        if abs(cmin - lo) > 1e-4 or abs(cmax - hi) > 1e-4:
            span = max(cmax - cmin, 1e-6)
            pts[:, ax] = lo + (pts[:, ax] - cmin) * ((hi - lo) / span)
    ob.data.vertices.foreach_set('co', pts.ravel())
    ob.data.update()
    clean_mesh_for_cs2(ob, key)
    run_op(bpy.ops.object.transform_apply, ob, [ob], location=True, rotation=True, scale=True)
    export_native_npz(ob, key)
    run_op(
        bpy.ops.export_scene.fbx, ob, [ob],
        filepath=str(out_dir / (key + ".fbx")),
        use_selection=True,
        object_types={'MESH'},
        global_scale=1,
        apply_unit_scale=True,
        apply_scale_options='FBX_SCALE_NONE',
        bake_space_transform=True,
        axis_forward='-Z',
        axis_up='Y',
        mesh_smooth_type='OFF',
        use_mesh_modifiers=False,
        add_leaf_bones=False,
        bake_anim=False,
        path_mode='STRIP',
        use_custom_props=False,
    )
    return len(ob.data.polygons), list(ob.dimensions)

def make_lod_clone(src_obj, key, target_tris, delimit_uv=False):
    me_c = src_obj.data.copy()
    ob_c = bpy.data.objects.new(key, me_c)
    scene.collection.objects.link(ob_c)
    cur = len(ob_c.data.polygons)
    if cur > target_tris:
        dec = ob_c.modifiers.new("Decimate", 'DECIMATE')
        dec.ratio = float(target_tris) / float(cur)
        dec.use_collapse_triangulate = True
        if delimit_uv:
            dec.delimit = {'UV'}
        run_op(bpy.ops.object.modifier_apply, ob_c, [ob_c], modifier=dec.name)
    return ob_c

# Export BOTH DroolingDragonStatueHD (145k/35k/4.2k) AND DroolingDragonStatue Lite (58k/14k/2.2k) sharing ONE UV atlas!
HD_NAME = NAME + "HD"
HD_DIR = ROOT / "Art" / HD_NAME
HD_DIR.mkdir(parents=True, exist_ok=True)

hd0 = lod0
hd1 = make_lod_clone(hd0, HD_NAME + "_LOD1", 35000)
hd2 = make_lod_clone(hd0, HD_NAME + "_LOD2", 4200)

lite0 = make_lod_clone(hd0, NAME, 58000)
lite1 = make_lod_clone(hd0, NAME + "_LOD1", 14000)
lite2 = make_lod_clone(hd0, NAME + "_LOD2", 2200)

stats = {}
for ob, key, out_d, mname in [
    (hd0,   HD_NAME,           HD_DIR,  HD_NAME),
    (hd1,   HD_NAME + "_LOD1", HD_DIR,  HD_NAME),
    (hd2,   HD_NAME + "_LOD2", HD_DIR,  HD_NAME),
    (lite0, NAME,              ART_DIR, NAME),
    (lite1, NAME + "_LOD1",    ART_DIR, NAME),
    (lite2, NAME + "_LOD2",    ART_DIR, NAME),
]:
    tris, dims = export_fbx_and_npz(ob, key, out_dir=out_d, mat_name=mname)
    stats[key] = {"triangles": tris, "dimensions_m": [round(x, 3) for x in dims]}
    print("Exported", key, stats[key], flush=True)

(NATIVE_TMP / f"{NAME}_export_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf8")

# Reload the 4M-poly master sculpt back into Blender so viewport stays clean!
bpy.ops.wm.open_mainfile(filepath=str(SRC_BLEND))
print("EXPORT_ALL_DONE:", json.dumps(stats), flush=True)
