# -*- coding: utf-8 -*-
"""Cangsun Castle Park. Run with Blender 5.3: -b SOURCE.blend -P create.py -- OUTPUT_ROOT."""
import bpy, math, random, sys, json, pathlib, numpy as np
from mathutils import Vector, Matrix
from math import pi, sin, cos
P=pathlib.Path(__file__).resolve().parent
ROOT=P.parent
W=P/'work'; OUT=P/'Art'/'CangsunCastlePark'; OUT.mkdir(parents=True,exist_ok=True)
MODEL=P/'Model'; MODEL.mkdir(exist_ok=True)
DOC=P/'Docs'; DOC.mkdir(exist_ok=True)
random.seed(143)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
# Preserve only the castle's architecture from the input; mountains, artificial woods and scene water are omitted.
castle=[]
for c in list(bpy.data.collections):
    if c.name[:2] in ('01','02','03','04','05','06'):
        castle.extend([o for o in c.objects if o.type=='MESH'])
    else:
        for o in list(c.objects):
            bpy.data.objects.remove(o,do_unlink=True)
        if c.users: bpy.data.collections.remove(c)
# Transform the castle as an assembly, preserving original child transforms.
bpy.context.view_layer.update()
T=Matrix.Translation((0,72,.38)) @ Matrix.Scale(1.8,4)
for o in castle:
    o['castle_original']=True
for o in list(sc.objects):
    if o.parent is None and (o.type=='EMPTY' or o in castle):
        o.matrix_world=T @ o.matrix_world
bpy.context.view_layer.update()
def collection(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
land=collection('11 • 40×40 场地和护城河')
shops=collection('12 • 商业区预留（不建实体）')
parking=collection('13 • 森林停车庭院')
plaza=collection('14 • 星芒广场 · 星芒常规版')
ornament=collection('15 • 木石桥栏与园林')
preview=collection('90 • 本机渲染示意（不导出，原生树木和喷泉由游戏生成）')
lights=collection('91 • 渲染与相机')
def material(name,h,rough=.75,metal=0):
    m=bpy.data.materials.new(name);m.diffuse_color=tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 if int(h[i:i+2],16)>10 else int(h[i:i+2],16)/255/12.92 for i in (0,2,4))+(1,)
    m.use_nodes=True;bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    return m
stone=material('Park | honey limestone','ad9d81')
stone2=material('Park | ivory carved trim','d6c8a9')
cobble=material('Park | warm granite paving','968b7b')
dark=material('Park | charcoal cobblestone','666866')
grass=material('Park | emerald lawn','5d7441')
grass2=material('Park | darker forest grass','435c36')
water=material('Park | moat dark jade','345d64',.21)
water2=material('Park | basin reflective teal','547f82',.24)
wood=material('Park | aged walnut','49342c')
roof=material('Park | blue slate','344f63')
roof2=material('Park | oxidised slate trim','526f7b')
ivory=material('Park | white plaster','e6d7b3')
gold=material('Park | gilded bronze star','c29b55',.33,.65)
glass=material('Park | museum windows','3b525b',.24,.15)
wine=material('Park | burgundy woven awning','9c3b3c')
green=material('Park | forest woven awning','4e6548')
ochre=material('Park | ochre woven awning','bd8845')
lamp=material('Park | amber lamp','f5d7a1',.25)
line=material('Park | parking granite markings','ded5bc')
nativeprops=[]
def ref(name,x,y,z=0,yaw=0):
    nativeprops.append(dict(name=name,x=x,y=y,z=z,yaw=yaw))
def link(o,c):
    for cc in list(o.users_collection):cc.objects.unlink(o)
    c.objects.link(o)
def mesh(n,verts,faces,m,c):
    me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(n,me);c.objects.link(ob);me.materials.append(m)
    return ob
# batch boxes with mesh data rather than slow per-box operators.
def box(n,x,y,z,dx,dy,dz,m,c,angle=0):
    v=[]
    for zz in [-dz/2,dz/2]:
        for xx,yy in [(-dx/2,-dy/2),(dx/2,-dy/2),(dx/2,dy/2),(-dx/2,dy/2)]:
            v.append((x+xx*cos(angle)-yy*sin(angle),y+xx*sin(angle)+yy*cos(angle),z+zz))
    return mesh(n,v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m,c)
def cyl(n,x,y,z,r,h,m,c,nseg=24,r2=None):
    r2=r if r2 is None else r2
    v=[(x+rr*cos(2*pi*i/nseg),y+rr*sin(2*pi*i/nseg),z+zz) for rr,zz in ((r,-h/2),(r2,h/2)) for i in range(nseg)]
    f=[tuple(reversed(range(nseg))),tuple(range(nseg,2*nseg))]
    f.extend((i,(i+1)%nseg,(i+1)%nseg+nseg,i+nseg) for i in range(nseg))
    return mesh(n,v,f,m,c)
def beam(n,a,b,w,m,c):
    a,b=Vector(a),Vector(b); mid=(a+b)/2
    o=box(n,0,0,0,w,w,(b-a).length,m,c);o.location=mid;o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def rect(n,x,y,dx,dy,m,c=land,z=.03):return box(n,x,y,z-.05,dx,dy,.10,m,c)
def ring(n,x,y,r,w,z,m,c,nseg=64):
    v=[(x+rr*cos(2*pi*i/nseg),y+rr*sin(2*pi*i/nseg),z) for rr in (r-w/2,r+w/2) for i in range(nseg)]
    return mesh(n,v,[(i,i+nseg,(i+1)%nseg+nseg,(i+1)%nseg) for i in range(nseg)],m,c)
# No lot-wide mesh: leave the east commercial area truly empty.
# Only the north park, west parking and central plaza have custom ground mesh.
rect('North park lawn only',0,65,320,190,grass,z=.0)
rect('South civic lawn only',-5,-104,74,112,grass,z=.0)
# Existing architectural moat, stone bridge and old castle structure retained.
for x in (-59,59):
    rect('Long moat mirror-water',x,77,18,104,water,z=.075)
    for q in (-9,9):box('Moat limestone coping',x+q,77,.28,1.1,106,.5,stone2,land)
for y in (24,130):
    rect('Cross moat mirror-water',0,y,102,14,water,z=.075)
    box('Moat coping',0,y+7,.28,103,1.1,.5,stone2,land)
    box('Moat coping',0,y-7,.28,103,1.1,.5,stone2,land)
rect('Castle island',0,77,100,90,cobble,z=.18)
rect('Castle bridge forecourt',0,-8,20,44,cobble,z=.10)
rect('Pedestrian front access',0,-148,16,24,cobble,z=.10)
rect('Star plaza',-4,-98,67,75,cobble,z=.08)
rect('Star plaza north promenade',0,-53,18,15,cobble,z=.08)
ring('Star compass inlay',0,-98,24,1.4,.14,stone2,plaza)
ring('Star compass inlay exterior',0,-98,27,.75,.14,stone2,plaza)
for i in range(16):
    t=2*pi*i/16
    box('Compass rose radial inlay',26*cos(t),-98+26*sin(t),.145,2.6,.5,.04,stone2,ornament,t)
# Real visible small roads: generated by native game prefabs, not exported as visual geometry.
# All junctions split explicitly; engine local coordinates calculated by native_build.py.
roads=[]
def road(kind,*coords):
    for a,b in zip(coords,coords[1:]):roads.append(dict(kind=kind,a=list(a),b=list(b)))
# Public two-way boulevard links park gate, parking loop, commercial loop and southern approach.
road('Small Road',(-160,-40),(-140,-40),(-65,-40),(0,-40),(40,-40),(72,-40),(144,-40),(160,-40))
road('Small Road',(40,-160),(40,-144),(40,-72),(40,-40))
road('Small Road',(40,-72),(72,-72),(144,-72))
road('Small Road',(40,-144),(72,-144),(144,-144))
road('Small Road',(72,-40),(72,-72),(72,-144))
road('Small Road',(144,-40),(144,-72),(144,-144))
# West parking serpent: a single directed chain, entry and egress join public boulevard.
road('Invisible Road Path - 1xOneway',(-140,-40),(-140,-57),(-140,-139),(-115,-139),(-115,-57),(-90,-57),(-90,-139),(-65,-139),(-65,-57),(-65,-40))
zoneplots=[
    dict(name='East commercial large block',x0=80,x1=136,y0=-136,y1=-80,grid_m=8,purpose='商业自定义'),
    dict(name='Commercial north block',x0=80,x1=136,y0=-64,y1=-48,grid_m=8,purpose='商业自定义'),
    dict(name='Commercial entrance strip',x0=48,x1=64,y0=-136,y1=-80,grid_m=8,purpose='商业自定义'),
    dict(name='Commercial southeast edge',x0=80,x1=136,y0=-160,y1=-152,grid_m=8,purpose='商业自定义')
]
# West parking: four long aisles, 17 stalls on either side of each = 136 spaces.
bays=[]
rect('West parking stone court',-102.5,-100,101,91,dark,parking,z=.06)
rect('North parking pedestrian forecourt',-102.5,-51,101,9,stone2,parking,z=.085)
for xx in (-140,-65):rect('Parking driveway connection',xx,-52.5,7,11,cobble,parking,z=.12)
rect('Parking outer walk',-49,-102,5,92,cobble,parking,z=.08)
for xx in (-153,-52):
    box('Parking boundary limestone curb',xx,-102,.35,.6,87,.6,stone2,parking)
for xx in (-140,-115,-90,-65):
    rect('Parking aisle cobbled asphalt',xx,-98,7,84,cobble,parking,z=.08)
    for s in (-1,1):
        for j in range(17):
            yy=-129.8+j*3.7; bx=xx+s*5.85
            bays.append((bx,yy,90 if s<0 else -90))
            rect('Parking bay stone surface',bx,yy,5.1,3.5,dark,parking,z=.093)
            box('Parking stripe',bx,yy-1.83,.12,5.15,.1,.025,line,parking)
            box('Wheel stop limestone',bx+s*2.18,yy,.20,.30,2,.24,stone2,parking)
            ref('ParkingLotDecal02',bx,yy,.10,90 if s<0 else -90)
for a,b,y in [(-140,-115,-139),(-115,-90,-57),(-90,-65,-139)]:
    rect('Parking turnaround',(a+b)/2,y,b-a+7,8,cobble,parking,z=.08)
# Three planted stormwater islands, native trees and flowerbeds. No mock shrub in export.
for xx in (-127.5,-102.5,-77.5):
    rect('Planted bioswale island',xx,-98,6.4,68,grass2,parking,z=.10)
    for i,yy in enumerate(range(-126,-64,10)):
        ref('Cypress01' if i%2 else 'OakTree01',xx,yy,.10)
        ref('Flowerbed02' if i%2 else 'Flowerbed01',xx,yy+3.8,.10)
        if i%2==0:ref('LightpolePark03',xx+1.8,yy-3,.10)
    for yy in (-132,-61):ref('GardenBench02',xx,yy,.12,90)
for yy in range(-142,-59,11):
    ref('EU_ChestnutTree01',-155,yy)
    ref('GreenBushCity01',-155,yy+4)
for xx in range(-148,-56,10):
    ref('LightpolePark02',xx,-51,.10)
    ref('Flowerbed01',xx,-47,.08)
# Public park promenades: different west and east characters.
rect('West woodland promenade',-78,60,8,177,cobble,z=.08)
rect('East formal promenade',78,60,8,177,cobble,z=.08)
rect('Rear promenade',0,146,160,8,cobble,z=.08)
rect('Forecourt cross path',0,-15,156,9,cobble,z=.10)
# Western woodland all native trees, open curved walking spaces and native cafe terrace.
rect('Woodland garden main path',-118,57,8,166,cobble,z=.08)
for y in (-12,37,91,133):
    rect('Woodland cross path',-113,y,71,6,cobble,z=.08)
for x,y,r in [(-106,13,12),(-132,63,15),(-101,111,12)]:
    ring('Woodland promenade circle',x,y,r,3,.12,stone2,ornament)
    # Native fountain water and elements rather than new sculpted decoration.
    ref('SmallFountain01',x,y,.06)
    for i in range(10):
        t=i*2*pi/10
        if i%3!=0:ref('FlowerBushCity02' if i%2 else 'GreenBushCity01',x+(r-3)*cos(t),y+(r-3)*sin(t))
    for d in (-1,1):
        ref('GardenBench03',x+d*(r-3),y,.07,90)
        ref('LightpolePark01',x+d*(r+1),y,.07)
# strategically placed shaded cafe/rest terrace; native Kiosk and furniture only.
rect('West park cafe terrace',-104,-10,41,19,stone2,z=.1)
ref('Kiosk03',-117,-10,.11,90)
ref('Kiosk01',-91,-10,.11,-90)
def cafe(x,y):
    ref('TableCommercial01',x,y,.10)
    ref('ChairCommercial01',x-1.35,y,.10,90)
    ref('ChairCommercial01',x+1.35,y,.10,-90)
    ref('Parasol01',x,y,.10)
for xx in (-111,-104,-97):
    for yy in (-15,-6):cafe(xx,yy)
for y in (47,75,103,127):
    for x in (-145,-135,-94):
        ref('OakTree01' if (x+y)%2 else 'EU_ChestnutTree01',x,y)
        ref('FlowerBushCity01',x+2.2,y+2.2)
for i,y in enumerate(range(-23,146,12)):
    ref(('EU_ChestnutTree01','OakTree01','SycamoreMaple01')[i%3],-154,y)
    ref('GreenBushCity01',-148,y+2)
for y in range(0,137,11):
    ref('Cypress01',-87,y)
    if y%2==0:ref('Flowerbed02',-87,y+3)
# East French/medieval formal garden: asymmetrical long axes and many native props.
rect('East garden court',115,41,58,90,cobble,z=.055)
rect('East long garden axis',115,86,9,142,cobble,z=.09)
rect('East garden connecting walkway',98,58,40,7,cobble,z=.09)
for x,y in ((102,16),(128,16),(102,67),(128,67)):
    rect('Formal grass parterre',x,y,21,26,grass2,z=.08)
    ring('Parterre gravel ring',x,y,8,1.5,.13,stone2,ornament)
    ref('LargeFountain02' if x>115 else 'SmallFountain02',x,y,.06)
    for k,t in enumerate(np.linspace(0,2*pi,12,endpoint=False)):
        ref(('FlowerBushCity01','GreenBushCity01','FlowerBushCity03')[k%3],x+9*cos(t),y+10*sin(t))
    for xx in (x-9,x+9):
        ref('GardenBench02',xx,y,.09,90)
        ref('LightpolePark02',xx,y+4,.09)
rect('East rest lawn',124,116,44,34,grass2,z=.075)
for x in (116,129,136):
    for y in (105,120):
        ref('DeckChair01',x,y,.09,0)
        ref('DeckChair01',x+1.65,y,.09,12)
        ref('Parasol01',x+.8,y+2.2,.09)
for x,y in [(100,93),(109,93),(100,108),(109,108)]:cafe(x,y)
ref('Kiosk01',101,121,.10,180)
for y in range(-23,146,11):
    ref('Cypress01' if y%2 else 'EU_ChestnutTree01',153,y)
    ref('GreenBushCity01',147,y+2)
for y in range(-10,141,15):
    ref('SycamoreMaple01',85,y)
for x in range(-137,140,10):
    ref('OakTree01' if x%3 else 'Cypress01',x,155)
    if x%2:ref('FlowerBushCity02',x,140)
# Extra native perennial borders outside the castle moat and under the tree allees.
for side in (-1,1):
    for y in range(36,124,6):
        ref('FlowerBushCity03' if y%2 else 'GreenBushCity01',side*70.5,y)
    for y in range(41,121,16):
        ref('GardenBench02',side*71.8,y,.09,90)
        ref('Flowerbed01',side*86.2,y+3,.08)
    for x in range(12,66,8):
        ref('FlowerBushCity01',side*x,138.5,.05)
    for y in (7,13):
        for x in range(31,66,8):
            ref('Flowerbed01' if (x+y)%2 else 'Flowerbed02',side*x,y)
for y in (-21,32,83,123):
    ref('EU_ChestnutTree01',-139,y)
    ref('FlowerBushCity02',-137,y+3)
for x,y in [(127,97),(137,96),(137,132),(116,132)]:
    ref('OakTree01',x,y)
    ref('FlowerBushCity02',x+2,y)
# Plaza landscaping – dense enough to frame the statue but preserve the castle sightline.
for yy in (-139,-123,-75,-60):
    for xx in (-34,27):
        ref('CherryBlossom01',xx,yy,.05)
        ref('Flowerbed01' if xx<0 else 'Flowerbed02',xx,yy+3,.06)
        ref('GardenBench03',xx*.85,yy,.09,90)
        ref('LightpolePark01',xx*.83,yy-3,.09)
for s0 in (-1,1):
    for i in range(9):
        t=(-.67+i*.167)*pi
        ref('FlowerBushCity02' if i%2 else 'GreenBushCity01',s0*31*cos(t),-98+29*sin(t))
for x,y in [(-21,-127),(-29,-108),(24,-126),(27,-78)]:
    ref('GardenBench02',x,y,.10,90)
    ref('Trashbin02',x+1.8,y,.1)
# Entry gate and north forecourt, low stone piers distinguish civic avenue.
for x in (-11,11):
    box('Main entry dressed limestone pier',x,-153,3,2.2,2.2,6,stone,ornament)
    box('Entry carved cap',x,-153,6.1,2.85,2.85,.5,stone2,ornament)
    cyl('Entry finial',x,-153,6.65,.7,.7,gold,ornament,8,.1)
for x in (-24,24):
    ref('LargeFountain01',x,-4,.1)
    for y in (-24,5,14):
        ref('Flowerbed02',x,y,.08)
        ref('LightpolePark02',x+3,y,.08)
    ref('GardenBench01',x,-5,.1,90)
# Pedestrian lanes: all public routes connect to frontage; a marked crossing is intended at x=0.
ped=[]
def path(*pts):
    for a,b in zip(pts,pts[1:]):ped.append([list(a),list(b)])
path((0,-160),(0,-138),(0,-129))
for s0 in (-1,1):
    path((0,-129),(s0*23,-125),(s0*29,-98),(s0*23,-72),(0,-68))
path((0,-68),(0,-53),(0,-40),(0,-28),(0,-15),(0,6),(0,29),(0,39))
path((0,-15),(-78,-15),(-78,37),(-78,58),(-78,91),(-78,133),(-78,146),(0,146))
path((0,-15),(78,-15),(78,41),(78,58),(78,91),(78,133),(78,146),(0,146))
path((-78,-15),(-118,-15),(-118,13),(-118,37),(-118,63),(-118,91),(-118,111),(-118,133),(-78,133))
path((-118,13),(-109,13));path((-118,63),(-128,63));path((-118,111),(-105,111))
path((-118,-15),(-104,-15),(-104,-10),(-97,-10))
path((78,58),(98,58),(115,58),(115,41),(115,16))
path((115,58),(115,91),(115,112),(124,112),(124,126))
path((115,91),(101,91),(101,121))
# Parking walking aisle joins public plaza; both ends are explicit.
path((-29,-98),(-49,-98),(-49,-51),(-60,-51),(-85,-51),(-110,-51),(-135,-51),(-150,-51))
path((-49,-51),(-49,-40),(-49,-28),(-78,-15))
for x in (-127.5,-102.5,-77.5):
    # Native walking links enter planted central islands from the parking north promenade; no vehicle lanes used as walks.
    # Add junctions via existing nodes using an approach parallel to north curb.
    path((-110,-51),(x+2.3,-50),(x+2.3,-61),(x+2.3,-98),(x+2.3,-132))
    rect('Parking island pedestrian strip',x+2.35,-96.5,1.6,71,cobble,parking,z=.13)
for x,y in [(0,-159.5),(0,-27),(-49,-51)]:
    ref('Pedestrian Access Location',x,y,0,180 if y<-100 else 0)
for x,y in [(0,-129),(-104,-10),(115,112),(-110,-51),(0,6)]:ref('Pedestrian Spawn Location',x,y,.08)
areas=[
    dict(name='Walking Area',x0=-8,x1=8,y0=-160,y1=-138),
    dict(name='Walking Area',x0=-9,x1=9,y0=-60,y1=-48),
    dict(name='Walking Area',x0=-150,x1=-52,y0=-55,y1=-47),
    dict(name='Hangaround Area',x0=-33,x1=-24,y0=-113,y1=-88),
    dict(name='Hangaround Area',x0=24,x1=31,y0=-113,y1=-86),
    dict(name='Hangaround Area',x0=-115,x1=-94,y0=-19,y1=-2),
    dict(name='Hangaround Area',x0=113,x1=140,y0=101,y1=127),
    dict(name='Hangaround Area',x0=110,x1=120,y0=36,y1=57)
]
# Plaza statue: actual StarlightMuse (regular) from four-character-assets-r3.
# Import original FBX geometry and original atlas, not a reconstructed character.
art=P/'SourceAsset'/'StarlightMuse'
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=str(art/'StarlightMuse.fbx'))
stat=[o for o in bpy.data.objects if o not in before and o.type=='MESH']
assert stat, 'Starlight FBX had no meshes'
bpy.context.view_layer.update()
coords=[o.matrix_world@Vector(v) for o in stat for v in o.bound_box]
mn=Vector([min(v[i] for v in coords) for i in range(3)])
mx=Vector([max(v[i] for v in coords) for i in range(3)])
s=31.0/(mx.z-mn.z)
Tstar=Matrix.Translation((0,-98,3.45)) @ Matrix.Scale(s,4) @ Matrix.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-mn.z))
gm=bpy.data.materials.new('Original StarlightMuse | repo atlas');gm.use_nodes=True
gn=gm.node_tree.nodes.new('ShaderNodeTexImage');gn.image=bpy.data.images.load(str(art/'StarlightMuse_BaseColor.png'),check_existing=True)
bs=next(n for n in gm.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
gm.node_tree.links.new(gn.outputs['Color'],bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value=.65
for o in stat:
    mw=o.matrix_world.copy();o.parent=None;o.matrix_world=Tstar@mw;link(o,plaza);o.name='StarlightMuse statue | '+o.name
    o.data.materials.clear();o.data.materials.append(gm)
    for q in o.data.polygons:q.material_index=0
    o['starlight_original']=True;o['source']='e5f6ccef7a3bdc296dd1dd3ff6fd74fca72e0be6 Art/StarlightMuse/StarlightMuse.fbx'

# Enlarged original StarlightMuse, 31m above 3.45m stone plinth, star radiance grounded.
for r,z,h,m in [(12.2,.45,.8,stone),(11,1.01,.4,stone2),(9.1,2.05,1.65,stone),(9.3,3.0,.35,stone2),(7.3,3.30,.28,gold)]:
    cyl('Octagonal star monument podium',0,-98,z,r,h,m,plaza,8)
for i in range(16):
    a=2*pi*i/16;ri=7.7;ro=14.4 if i%2==0 else 10
    points=[(ri*cos(a-.095),-85,19.4+ri*sin(a-.095)),(ro*cos(a),-85,19.4+ro*sin(a)),(ri*cos(a+.095),-85,19.4+ri*sin(a+.095))]
    vs=[(x,y+dy,z) for dy in (-.43,.43) for x,y,z in points]
    mesh('Gilded constellation ray',vs,[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],gold,plaza)
for i in range(64):
    a,b=2*pi*i/64,2*pi*(i+1)/64
    beam('Constellation bronze ring',(7.7*cos(a),-85,19.4+7.7*sin(a)),(7.7*cos(b),-85,19.4+7.7*sin(b)),.65,gold,plaza)
for xx in (-5.9,5.9):
    beam('Bronze ring grounded support',(xx,-85,.45),(xx,-85,14.6),.85,gold,plaza)
    box('Ring limestone plinth',xx,-85,.38,2.3,2.3,.7,stone2,plaza)
# Preview-only native roads, planning grid and game object stand-ins. Never exported.
rect('Preview only: full terrain backdrop, excluded from exported model',0,0,320,320,grass,preview,z=-.15)
rect('Preview only: bare ground under east reserved land',102,-104,116,112,grass,preview,z=-.022)
rect('Preview only: remainder of lot beneath roads',0,-40,320,16,grass,preview,z=-.02)
for e in roads:
    if e['kind']!='Small Road':continue
    a,b=e['a'],e['b'];cx=(a[0]+b[0])/2;cy=(a[1]+b[1])/2;dx=abs(a[0]-b[0]);dy=abs(a[1]-b[1])
    rect('Preview native public road',cx,cy,dx if dx else 13,dy if dy else 13,dark,preview,z=.092)
    # Visual only center marks, not duplicated in native export.
    if dx:
        for x in np.arange(min(a[0],b[0])+5,max(a[0],b[0])-2,9):
            box('Preview road lane stripe',x,cy,.115,3,.14,.025,line,preview)
    else:
        for y in np.arange(min(a[1],b[1])+5,max(a[1],b[1])-2,9):
            box('Preview road lane stripe',cx,y,.115,.14,3,.025,line,preview)
    for q in (-1,1):
        if dx:rect('Preview road sidewalk',cx,cy+q*7,dx,1.3,stone2,preview,z=.11)
        else:rect('Preview road sidewalk',cx+q*7,cy,1.3,dy,stone2,preview,z=.11)
for pz in zoneplots:
    # Pale green grid is a planning overlay in the Blender-only preview.
    for xx in range(pz['x0'],pz['x1']+1,8):
        box('Preview zoning guide',xx,(pz['y0']+pz['y1'])/2,.035,.12,pz['y1']-pz['y0'],.015,line,preview)
    for yy in range(pz['y0'],pz['y1']+1,8):
        box('Preview zoning guide',(pz['x0']+pz['x1'])/2,yy,.035,pz['x1']-pz['x0'],.12,.015,line,preview)
# Pedestrian crosswalk preview marks at park approach, native pedestrian links separately serialized.
for i in range(7):
    box('Preview public zebra crossing',-5+i*1.65,-40,.14,.85,10,.025,line,preview)
# Native prop preview using efficient low-detail data, rather than authored final flora.
leaf=[material('Preview | tree %s'%i,cl) for i,cl in enumerate(['55713b','799247','375933','8a9a53','a38f56','c3a3a6'])]
def ellipsoid(n,x,y,z,rx,ry,rz,m):
    verts=[];faces=[];N=9;L=5
    for j in range(L+1):
        t=pi*j/L
        for k in range(N):
            a=2*pi*k/N
            verts.append((x+rx*cos(a)*sin(t),y+ry*sin(a)*sin(t),z+rz*cos(t)))
    for j in range(L):
        for k in range(N):faces.append((j*N+k,j*N+(k+1)%N,(j+1)*N+(k+1)%N,(j+1)*N+k))
    return mesh(n,verts,faces,m,preview)
for i,p0 in enumerate(nativeprops):
    n,x,y,z=p0['name'],p0['x'],p0['y'],p0['z']
    if 'Tree' in n or n in ('Cypress01','EU_ChestnutTree01','CherryBlossom01'):
        h=8.5 if n=='Cypress01' else 10.5
        cyl('Preview native tree trunk',x,y,z+h*.23,.24,h*.46,wood,preview,8)
        if n=='Cypress01':cyl('Preview native cypress',x,y,z+h*.57,1.65,h*.86,leaf[i%4],preview,12,.18)
        else:
            for j in range(4):
                a=2*pi*j/4
                ellipsoid('Preview native tree crown',x+1.35*cos(a),y+1.35*sin(a),z+h*.68+(j%2)*1.25,2.8,2.7,3.3,leaf[5 if n=='CherryBlossom01' else (i+j)%5])
    elif 'Bush' in n:
        ellipsoid('Preview native bush',x,y,z+.65,1.25,1,.75,leaf[i%5])
        if 'Flower' in n:
            for j in range(4):
                a=2*pi*j/4
                cyl('Preview native flowering shrub',x+.58*cos(a),y+.58*sin(a),z+1.15,.19,.18,wine,preview,8)
    elif 'Fountain' in n:
        r=4.3 if 'Large' in n else 2.1
        cyl('Preview native fountain basin',x,y,z+.25,r,.45,stone2,preview,32)
        cyl('Preview native fountain water',x,y,z+.52,r-.4,.10,water2,preview,32)
        cyl('Preview native fountain centerpiece',x,y,z+1.5,.6,2.2,stone2,preview,16,.25)
    elif 'Lightpole' in n:
        cyl('Preview native lamp',x,y,z+2.35,.12,4.7,wood,preview,8)
        box('Preview native amber lantern',x,y,z+4.7,.6,.6,.75,lamp,preview)
    elif 'Flowerbed' in n:
        box('Preview native flowerbed',x,y,z+.23,2.1,1.4,.45,stone,preview)
        for j in range(3):cyl('Preview native blooms',x+(j-1)*.62,y,z+.52,.3,.22,wine,preview,10)
    elif 'TableCommercial' in n:
        cyl('Preview native cafe table',x,y,z+.75,.75,.08,wood,preview,12)
        cyl('Preview native cafe stand',x,y,z+.38,.08,.72,wood,preview,8)
    elif 'ChairCommercial' in n:
        box('Preview native bistro chair',x,y,z+.5,.55,.5,.1,wood,preview)
    elif 'Parasol' in n:
        cyl('Preview native parasol',x,y,z+2.8,1.9,.45,ochre,preview,12,.15)
    elif 'Kiosk' in n:
        box('Preview native kiosk',x,y,z+1.5,3.4,2.5,3,wood,preview)
        box('Preview native kiosk canopy',x,y,z+3.1,4,3,.28,wine,preview)
    elif 'DeckChair' in n:
        box('Preview native deckchair',x,y,z+.52,.85,2,.17,stone2,preview)
        box('Preview native deckchair back',x,y+.75,z+.85,.85,.2,.7,wood,preview)
    elif 'GardenBench' in n:
        box('Preview native garden bench',x,y,z+.5,1.8,.6,.15,wood,preview)
        box('Preview native garden bench back',x,y+.24,z+.85,1.8,.13,.55,wood,preview)
# Preserve provenance and make layout machine-readable.
layout=dict(version='2.0-asymmetric',lot=[40,40],size_m=[320,320],native_objects=nativeprops,pedestrian_edges=ped,vehicle_edges=roads,parking_bays=bays,commercial_plots=zoneplots,native_areas=areas,shops=0,statue_height_m=31)
(DOC/'layout.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2),encoding='utf8')
# Camera/lighting
def camera(name,loc,target,ortho):
    c=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,c);lights.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=ortho;c.clip_end=1600;return ob
def light_obj():
    l=bpy.data.lights.new('Late afternoon sun','SUN');l.energy=3.1;l.angle=.08;ob=bpy.data.objects.new('Late afternoon sun',l);lights.objects.link(ob);ob.rotation_euler=(.55,-.42,-.55)
light_obj()
sc.world=bpy.data.worlds.new('Warm daylight');sc.world.use_nodes=True
next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Color'].default_value=(.37,.48,.66,1);next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Strength'].default_value=.7
cams=[camera('Overview',(290,-390,360),(0,-2,14),475),camera('Entrance',(140,-259,145),(0,0,17),300),camera('Market',(210,-210,140),(105,-101,0),135),camera('Starlight',(52,-170,49),(0,-98,16),65),camera('Parking',(-190,-226,144),(-102,-97,0),160),camera('Garden',(-220,42,93),(-111,48,7),145),camera('Plan',(0,0,510),(0,0,0),405)]
sc.camera=cams[0]
sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1500;sc.render.resolution_y=1250;sc.render.resolution_percentage=75
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
bpy.context.view_layer.update()
bpy.ops.file.pack_all()
for im in bpy.data.images:
    if im.packed_file and 'StarlightMuse_BaseColor.png' in im.filepath:im.filepath='//../SourceAsset/StarlightMuse/StarlightMuse_BaseColor.png'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(MODEL/'CangsunCastlePark.blend'))
for cam in cams:
    sc.camera=cam
    sc.render.filepath=str(DOC/(cam.name+'.png'))
    bpy.ops.render.render(write_still=True)
print('STARLIGHT MODEL RENDER COMPLETE',len(bays),len(nativeprops),len(ped),flush=True)
