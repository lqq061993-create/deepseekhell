"""Build the two editable high masters before generating the three production tiers.
Use the same continuous sculpt profiles as build.py. Denser tessellation is
analytic (spline/lathe/grid evaluation), not disconnected triangle subdivision.
"""
import sys,json,gc
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
D=Path(__file__).resolve().parent
R=D.parents[1]
sys.path.insert(0,str(D))
from build import clear,material,convert
import figures as F
names=['StarlightChibi','StarlightMuse']
selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else names
info={}
for name in selected:
    clear()
    print('START HIGH',name,flush=True)
    groups=F.make(name.endswith('Chibi'),0,high=True)
    total=sum(len(g.f) for g in groups.values())
    print('HIGH COUNT',name,total,flush=True)
    assert total>=1000000,(name,total)
    ma=material(name,packed=True)
    report={}
    mins=[];maxs=[]
    for k,g in sorted(groups.items()):
        if not g.f:continue
        ob,v=convert(k,[g],ma,True)
        report[k]=len(g.f)
        mins.append(v.min(0));maxs.append(v.max(0))
    del groups;gc.collect()
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.clip_end=500
                sp.region_3d.view_distance=48
                sp.region_3d.view_location=(0,0,16)
                sp.region_3d.view_perspective='ORTHO'
                sp.region_3d.view_rotation=Vector((0,1,0)).to_track_quat('-Z','Y')
                sp.shading.type='SOLID';sp.shading.color_type='TEXTURE'
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene.render.filepath='//renders/'
    out=R/'Model'/(name+'_High.blend')
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=False)
    lo=np.min(mins,axis=0);hi=np.max(maxs,axis=0)
    info[name]={'triangles':total,'parts':report,'bounds_m':(hi-lo).astype(float).round(5).tolist(),'min_m':lo.astype(float).round(5).tolist(),'max_m':hi.astype(float).round(5).tolist(),'master':str(out.relative_to(R))}
    print('HIGH SAVED',name,out.stat().st_size,flush=True)
    data=R/'Docs'/'Starlight'/'high_geometry.json'
    existing=json.loads(data.read_text()) if data.exists() else {}
    existing.update(info)
    data.write_text(json.dumps(existing,ensure_ascii=False,indent=2)+'\n','utf-8')
