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
shops=collection('12 • 中世纪商业步行街')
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
# Entire footprint: no prop/mesh sticks out of 320 m.
rect('320m × 320m grass lot',0,0,320,320,grass,z=.0)
# Moat ring in four bands. Stone weathered banks and planted perimeter.
for x in [-59,59]:
    rect('Long moat mirror-water',x,77,18,104,water,z=.075)
    for q in [-9,9]:box('Moat limestone coping',x+q,77,.28,1.1,106,.5,stone2,land)
for y in [24,130]:
    rect('Cross moat mirror-water',0,y,102,14,water,z=.075)
    box('Moat coping',0,y+7,.28,103,1.1,.5,stone2,land)
    box('Moat coping',0,y-7,.28,103,1.1,.5,stone2,land)
# Tiled castle island, promenade.
rect('Castle island',0,77,100,90,cobble,z=.18)
rect('Entrance bridge approach',0,-16,14,33,cobble,z=.10)
rect('Entrance avenue',0,-132,19,56,cobble,z=.08)
rect('Central civic square',0,-69,80,70,cobble,z=.08)
ring('Star fountain arcade ring',0,-69,21,1.8,.13,stone2,plaza)
ring('Star stone inlay',0,-69,24,.8,.13,stone2,plaza)
# path network, both sides of castle and around gardens.
for x in [-76,76]:
    rect('Garden promenade',x,52,9,192,cobble,z=.065)
    rect('Market connection',x*.5,-69,76,9,cobble,z=.09)
    rect('Market frontage mall',x,-72,13,68,cobble,z=.08)
    rect('Rear garden crossing',x*.5,146,76,8,cobble,z=.065)
rect('Rear garden spine',0,146,158,8,cobble,z=.065)
# Sunken look fountain courts; native fountains placed at their center.
for s in (-1,1):
    x=s*111
    rect('Formal garden walkable court',x,58,55,93,cobble,z=.04)
    for y in [26,89]:
        rect('Garden parterre',x,y,48,24,grass2,z=.08)
        ring('Circular stone walk',x,y,10,2.3,.13,stone2,ornament)
        ref('LargeFountain01' if s<0 else 'LargeFountain02',x,y,.06)
    rect('Garden central promenade',x,58,55,10,cobble,z=.09)
    rect('Garden connection',s*93,58,34,8,cobble,z=.09)
    ref('SmallFountain01',x,58,.06)
    for y in [12,43,73,104,120]:
        for dx in [-24,24]:
            ref(['OakTree01','EU_ChestnutTree01','Cypress01','SycamoreMaple01'][int(y)%4],x+dx,y)
    for y in [20,39,81,100]:
        for dx in [-15,15]:
            ref('GardenBench03',x+dx,y,.09,90)
            ref('LightpolePark01',x+dx+2,y,.09)
            ref('Flowerbed01',x+dx,y+3,.06)
    for y in [-7,130]:
        for dx in [-20,0,20]:ref('Cypress01',x+dx,y)
# Commercial half-timber houses with facade facing inward, in local XY.
def market_house(x,y,s,index):
    # Facade towards central axis at local x=-s*6.5.
    zbase=.1; fw=x-s*6
    box('Market ashlar plinth',x,y,zbase+.5,12.5,11.5,1,stone,shops)
    box('Market plaster two storeys',x,y,4.0,12,11,7.0,ivory,shops)
    box('Upper overhang',x,y,4.5,12.7,11.5,.36,wood,shops)
    # Ridge along Y; blue slate pitched roof with fascia
    a,b=x-7,x+7; u,v=y-6.5,y+6.5
    mesh('Slate gable',[(a,u,7.4),(b,u,7.4),(x,u,11.1),(a,v,7.4),(b,v,7.4),(x,v,11.1)],[(0,3,5,2),(2,5,4,1),(0,2,1),(3,4,5)],roof,shops)
    beam('Ridge flashing',(x,u,11.16),(x,v,11.16),.25,roof2,shops)
    for xx in [a,b]:beam('Eaves',(xx,u,7.4),(xx,v,7.4),.3,wood,shops)
    # Slate rows across the two roof surfaces, shadow lines.
    for i in range(1,7):
        p=i/7
        for d in [-1,1]:
            xx=x+d*7*p; zz=11.1-3.7*p
            beam('Slate row',(xx,u,zz+.04),(xx,v,zz+.04),.095,roof2,shops)
    for side in [-1,1]:
        f=x+side*6.03
        for yy in [y-5.35,y,y+5.35]:
            box('Half timber post',f,yy,4.05,.2,.23,7.55,wood,shops)
        for zz in [1.05,4,7.5]:box('Timber sill',f,y,zz,.22,11.15,.23,wood,shops)
        for yoff in [-2.65,2.65]:
            yy=y+yoff
            box('Upper window inset',f+side*.10,yy,5.75,.13,2.0,1.7,wood,shops)
            box('Lead glass',f+side*.19,yy,5.75,.09,1.68,1.40,glass,shops)
            box('Window mullion',f+side*.25,yy,5.75,.12,.1,1.4,wood,shops)
            box('Window muntin',f+side*.25,yy,5.75,.12,1.65,.1,wood,shops)
        for yy in [y-5.25,y+.12]:beam('Half timber angled brace',(f,yy,4.18),(f,yy+2.3,7.25),.18,wood,shops)
    # Cross gable with a tall stone chimney, independent silhouette per shop.
    front=x-s*6.7; gy=y
    rise=3.7+(.9 if index%2 else 0)
    # Steep dormer projecting from the primary slate roof, facade faces the promenade.
    a=(front,gy-3.4,7.25); b=(front,gy+3.4,7.25); c=(front,gy,7.25+rise)
    d=(x-s*.9,gy-3.4,9.4);e=(x-s*.9,gy+3.4,9.4);f=(x-s*.9,gy,10.8)
    mesh('Front gable plaster', [a,b,c],[(0,1,2),(2,1,0)],ivory,shops)
    mesh('Cross-gabled slate roof',[a,b,c,d,e,f],[(0,3,5,2),(2,5,4,1),(2,5,3,0),(1,4,5,2)],roof2 if index%2 else roof,shops)
    beam('Gable timber edges',a,c,.22,wood,shops);beam('Gable timber edges',c,b,.22,wood,shops)
    beam('Gable king post',(front,gy,7.3),c,.2,wood,shops)
    box('Gable lancet window',front-s*.13,gy,8.6,.18,1.2,1.4,glass,shops)
    box('Masonry chimney',x+s*2.4,y+2.6,10.25,1.15,1.15,4.0,stone,shops)
    box('Chimney cap',x+s*2.4,y+2.6,12.3,1.5,1.5,.30,stone2,shops)
    # Large recessed-look shopfront and stone entry framing; render-only decorative retail stall.
    f=fw-s*.18
    for yy in [y-3.35,y+3.35]:
        box('Shop display timber frame',f,yy,2.46,.24,3.75,2.8,wood,shops)
        box('Lead shop glass',f-s*.145,yy,2.45,.12,3.43,2.46,glass,shops)
        for dy in [-.78,.78]:box('Display mullion',f-s*.24,yy+dy,2.45,.12,.09,2.46,wood,shops)
    box('Oak entry',f,y,2.25,.27,1.9,3.1,wood,shops)
    box('Gold shop sign',f-s*.28,y,4.05,.23,4.5,.76,gold,shops)
    box('Dark sign inset',f-s*.42,y,4.05,.09,4.1,.48,wood,shops)
    # Canvas canopy pitched over arcade: alternating dark red/green/tan.
    aw=(wine,green,ochre)[index%3]; f2=f-s*3.0
    mesh('Woven market awning',[(f,y-5.3,4.35),(f,y+5.3,4.35),(f2,y+5.3,3.25),(f2,y-5.3,3.25)],[(0,1,2,3),(3,2,1,0)],aw,shops)
    for yy in [y-5.0,y+5.0]:
        box('Oak colonnade',f2,yy,1.65,.28,.28,3.25,wood,shops)
        box('Carved column foot',f2,yy,.25,.55,.55,.4,stone2,shops)
    rect('Market stone terrace',f-s*2.2,y,5.3,11.8,stone2,shops,z=.11)
    # Interior commercial cafe furniture and kiosk from base game.
    ref('TableCommercial01',x-s*14,y,.11)
    ref('ChairCommercial01',x-s*14,y-1.3,.11,0)
    ref('ChairCommercial01',x-s*14,y+1.3,.11,180)
    ref('Parasol01',x-s*14,y,.11)
    ref('Trashbin01',x-s*13,y-4,.11)
for s in [-1,1]:
    # Three adjoining medieval two storey shops each side plus two detached kiosks.
    for i,y in enumerate([-31,-44,-57,-70]):market_house(s*97,y,s,i)
    ref('Kiosk01',s*94,-87,.08,90*s)
    ref('Kiosk03',s*83,-87,.08,90*s)
    ref('LightpolePark02',s*68,-80,.08)
# Two parking lots; trees and textured stone separate them from shops and avenue.
bays=[]
for s in (-1,1):
    x=s*112
    rect('Parking court charcoal stone',x,-124,61,55,dark,parking,z=.07)
    for u in [-30.2,30.2]:
        box('Parking low carved coping',x+u,-124,.35,.75,55,.6,stone,parking)
    box('Parking garden north stone coping',x,-96.5,.35,60,.7,.6,stone2,parking)
    # car loop (left front enters, right front exits); marked parking rows along two parallel aisles
    for dx in [-18,18]:
        rect('Drive aisle cobbled stone',x+dx,-125,7,56,cobble,parking,z=.085)
        for j in range(12):
            yy=-145.5+j*3.55
            # place bays toward outer edges, no driving aisle collisions
            bx=x+dx+(-5.75 if dx<0 else 5.75)
            bays.append((bx,yy,90 if dx<0 else -90))
            rect('Parking bay muted sandstone',bx,yy,5.1,3.25,dark,parking,z=.09)
            box('Parking stripe',bx,yy-1.73,.12,5.2,.10,.025,line,parking)
            box('Wheel stop limestone',bx+(-2.15 if dx<0 else 2.15),yy,.20,.30,1.9,.25,stone2,parking)
            ref('ParkingLotDecal02',bx,yy,.10,90 if dx<0 else -90)
    rect('Parking turnaround',x,-101.5,42,7,cobble,parking,z=.08)
    # visually softened central bioswale; car lanes keep 7m clearance
    rect('Parking island bioswale',x,-126,14,39,grass2,parking,z=.10)
    for j in range(4):
        yy=-140+j*9.0
        ref('Cypress01',x,yy,.10)
        ref('Flowerbed02',x-3,yy,.10)
        ref('Flowerbed01',x+3,yy,.10)
        ref('LightpolePark03',x+5,yy,.10)
    # Pedestrian access at back of parking, paving to shops; fenced traffic boundary.
    rect('Parking pedestrian promenade',x,-91,56,7,stone2,parking,z=.09)
    for off in [-29,29]:
        ref('LightpolePark02',x+off,-99,.10)
    for yy in [-151,-93]:
        for off in [-8,8]:
            box('Gothic stone bollard',x+off,yy,.62,.55,.55,1.2,stone2,parking)
    for yy in [-142,-126,-110]:
        ref('OakTree01',s*147,yy)
    ref('Pedestrian Access Location',s*72,-159.5,0,180)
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
s=21.0/(mx.z-mn.z)
Tstar=Matrix.Translation((0,-69,3.04)) @ Matrix.Scale(s,4) @ Matrix.Translation((-(mn.x+mx.x)/2,-(mn.y+mx.y)/2,-mn.z))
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
for r,z,h,m in [(8.9,.45,.8,stone),(7.9,1.0,.4,stone2),(6.4,1.85,1.3,stone),(6.5,2.65,.35,stone2),(4.9,2.91,.18,gold)]:cyl('Octagonal star monument podium',0,-69,z,r,h,m,plaza,8)
# Ten-point star-shaped radiant bronze halo behind the mascot, upright in XZ.
def star_halo():
    n=16; back=-60.0; centerz=15.2
    for d in range(n):
        a=2*pi*d/n
        inner=5.1; outer=10.3 if d%2==0 else 6.8
        a0=a-.105;a1=a+.105
        pts=[(inner*cos(a0),back,centerz+inner*sin(a0)),(outer*cos(a),back,centerz+outer*sin(a)),(inner*cos(a1),back,centerz+inner*sin(a1))]
        vv=[(x,y+dy,z) for dy in [-.33,.33] for x,y,z in pts]
        mesh('Gilded star radiant ray',vv,[(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],gold,plaza)
    for i in range(48):
        a=2*pi*i/48;b=2*pi*(i+1)/48
        beam('Bronze astrolabe ring',(5.05*cos(a),back,centerz+5.05*sin(a)),(5.05*cos(b),back,centerz+5.05*sin(b)),.55,gold,plaza)
    for xx in [-3.9,3.9]:
        beam('Star bronze pedestal support',(xx,-60.0,.35),(xx,-60.0,12.1),.65,gold,plaza)
        box('Star support carved stone footing',xx,-60.0,.26,1.5,1.5,.50,stone2,plaza)
star_halo()
# Front gates and planted edges
# Rich planting beds, clipped hedges, ornamental inlays on the central spine.
for s in (-1,1):
    # Two front rose gardens, flanking the bridge without obscuring the castle.
    gx=s*45;gy=-16
    rect('Rose court gravel',gx,gy,38,40,cobble,z=.07)
    ring('Rose court stone ring',gx,gy,15,2.1,.12,stone2,ornament)
    cyl('Rose garden center rim',gx,gy,.25,5.2,.4,stone2,ornament,48)
    cyl('Rose garden shallow water',gx,gy,.48,4.7,.08,water2,ornament,48)
    for a in range(12):
        t=2*pi*a/12
        ref('FlowerBushCity02' if a%2 else 'GreenBushCity01',gx+10.6*cos(t),gy+10.6*sin(t),.10)
    for xx in [-16,16]:
        for yy in [-17,17]:
            ref('Cypress01',gx+xx,gy+yy,.05)
            ref('GardenBench02',gx+xx*.75,gy+yy*.70,.09,90)
    # Shrub screen and avenue of street trees, distributed as native game assets.
    for yy in range(-82,143,13):
        for xx in [s*153]:
            ref('EU_ChestnutTree01' if yy%2 else 'OakTree01',xx,yy)
    for yy in [-55,-40,-24,8,51,83,119,136]:
        ref('Cypress01',s*83,yy)
    for y in (13,44,72,105):
        for x in (s*94,s*128):
            ref('FlowerBushCity01',x,y,.07)
    for y in range(10,123,8):
        ref('GreenBushCity01',s*141,y)
    for x in range(20,66,8):
        ref('GreenBushCity01',s*x,136)
    for j in range(7):
        yy=-148+j*10
        if yy<-104:
            ref('Cypress01',s*28,yy)
        if j%2==0:ref('Flowerbed02',s*28,yy,.05)
    # Contrasting herringbone bands in the market promenade and parking pedestrian strip.
    for yy in range(-84,-19,4):
        for xx in [-3,3]:
            box('Market terrace granite inlay',s*76+xx,yy,.100,2.3,.16,.018,stone2,ornament)
    for xx in range(90,137,6):
        box('Parking promenade stone inlay',s*xx,-91,.12,.22,6.5,.025,cobble,ornament)
for i in range(16):
    t=i*2*pi/16
    x,y=26*cos(t),-69+26*sin(t)
    if abs(cos(t))>.2:box('Compass rose stone medallion',x,y,.14,2.5,.7,.028,stone2,ornament,t)
for s in [-1,1]:
    for y in [-152,-115,-92,-22,-1,19,113,141]:
        for x in [s*37,s*151]:
            if abs(x)>145 or y<0:ref('OakTree01' if y%3 else 'Cypress01',x,y)
    for y in [-124,-100,-83,-56,-28]:
        ref('LightpolePark01',s*13,y,.08)
    for y in [-148,-129]:
        ref('GardenBench03',s*19,y,.08,90)
    for x in [s*16,s*29]:
        ref('Flowerbed02',x,-112,.08)
for x in [-12,12]:
    box('Main entry dressed stone pier',x,-153,3.2,2.2,2.2,6.4,stone,ornament)
    box('Main gate cap',x,-153,6.5,2.85,2.85,.5,stone2,ornament)
    cyl('Entry finial',x,-153,7.05,.7,.7,gold,ornament,8,0.1)
# Native-only landscape props, Blender render stand-ins for the silhouette.
leaf=[material('Preview | tree %s'%i,cl) for i,cl in enumerate(['55713b','799247','375933','8a9a53'])]
for i,p in enumerate(nativeprops):
    n,x,y,z=p['name'],p['x'],p['y'],p['z']
    if 'Tree' in n or n in ('Cypress01','EU_ChestnutTree01'):
        h=8 if n=='Cypress01' else 10
        cyl('Preview tree trunk',x,y,z+h*.23,.25,h*.46,wood,preview,8)
        if n=='Cypress01':cyl('Preview cypress',x,y,z+h*.57,1.65,h*.86,leaf[i%4],preview,12,.18)
        else:
            for j in range(4):
                a=2*pi*j/4
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=2.7,location=(x+1.35*cos(a),y+1.35*sin(a),z+h*.68+(j%2)*1.25))
                t=bpy.context.object;t.scale=(1,1,1.25);link(t,preview);t.data.materials.append(leaf[(i+j)%4])
    elif 'Bush' in n:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.05,location=(x,y,z+.65))
        t=bpy.context.object;t.scale=(1.35,1.05,.75);link(t,preview);t.data.materials.append(leaf[i%4])
        if 'Flower' in n:
            for j in range(4):
                a=2*pi*j/4
                cyl('Preview flowering shrub',x+.58*cos(a),y+.58*sin(a),z+1.15,.19,.18,wine,preview,8)
    elif 'Fountain' in n:
        rr=4.5 if 'Large' in n else 2.1
        cyl('Preview fountain basin',x,y,z+.25,rr,.45,stone2,preview,32)
        cyl('Preview fountain water',x,y,z+.52,rr-.45,.10,water2,preview,32)
        cyl('Preview fountain centerpiece',x,y,z+1.5,.6,2.2,stone2,preview,16,.25)
    elif 'Lightpole' in n:
        cyl('Preview park lamp',x,y,z+2.3,.12,4.6,wood,preview,8)
        box('Preview amber lantern',x,y,z+4.6,.6,.6,.75,lamp,preview)
    elif 'Flowerbed' in n:
        box('Preview flowering planter',x,y,z+.23,2.1,1.4,.45,stone,preview)
        for j in range(3):
            cyl('Preview blooms',x+(j-1)*.62,y,z+.52,.3,.22,wine,preview,10)
    elif 'TableCommercial' in n:
        cyl('Preview cafe table',x,y,z+.75,.75,.08,wood,preview,12)
        cyl('Preview cafe stand',x,y,z+.38,.08,.72,wood,preview,8)
    elif 'Parasol' in n:
        cyl('Preview cafe sunshade',x,y,z+2.8,1.9,.45,ochre,preview,12,.15)
    elif 'Kiosk' in n:
        box('Preview game kiosk',x,y,z+1.5,3.5,2.5,3,wood,preview)
        box('Preview kiosk canopy',x,y,z+3.1,4,3,.28,wine,preview)
# Native layout data in Blender coordinates; engine mapping (-X,Z,-Y).
ped=[]
def path(*p):
    for a,b in zip(p,p[1:]):ped.append([a,b])
path((0,-160),(0,-108),(0,-96),(0,-93))
for s in [-1,1]:
    path((0,-93),(s*24,-93),(s*27,-69),(s*24,-45),(0,-45),(0,-32),(0,6),(0,29),(0,39))
    path((s*27,-69),(s*60,-69),(s*76,-69),(s*76,-42),(s*76,-7),(s*76,58),(s*76,104),(s*76,146),(0,146))
    path((s*76,-7),(s*64,-7),(s*45,-7))
    path((s*76,58),(s*93,58),(s*111,58),(s*138,58))
    path((s*76,-69),(s*76,-91),(s*112,-91),(s*140,-91))
    path((s*76,-91),(s*72,-112),(s*72,-160))
    path((s*76,-42),(s*82,-42),(s*82,-31))
    path((s*82,-42),(s*82,-57),(s*82,-70),(s*82,-87),(s*76,-91))
    ref('Pedestrian Spawn Location',s*27,-69,.08)
ref('Pedestrian Access Location',0,-159.5,0,180)
ref('Pedestrian Spawn Location',0,-108,.08)
roads=[]
for s in [-1,1]:
    x=s*112
    q=[(x-18,-160),(x-18,-102),(x+18,-102),(x+18,-160)]
    roads+=list(zip(q,q[1:]))
layout=dict(lot=[40,40],size_m=[320,320],native_objects=nativeprops,pedestrian_edges=ped,vehicle_edges=roads,parking_bays=bays,shops=8)
(DOC/'layout.json').write_text(json.dumps(layout,ensure_ascii=False,indent=2),encoding='utf8')
# Camera/lighting
def camera(name,loc,target,ortho):
    c=bpy.data.cameras.new(name);ob=bpy.data.objects.new(name,c);lights.objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();c.type='ORTHO';c.ortho_scale=ortho;c.clip_end=1600;return ob
def light_obj():
    l=bpy.data.lights.new('Late afternoon sun','SUN');l.energy=3.1;l.angle=.08;ob=bpy.data.objects.new('Late afternoon sun',l);lights.objects.link(ob);ob.rotation_euler=(.55,-.42,-.55)
light_obj()
sc.world=bpy.data.worlds.new('Warm daylight');sc.world.use_nodes=True
next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Color'].default_value=(.37,.48,.66,1);next(n for n in sc.world.node_tree.nodes if n.type=='BACKGROUND').inputs['Strength'].default_value=.7
cams=[camera('Overview', (313,-395,345),(0,0,15),475),camera('Entrance', (150,-255,115),(0,-12,13),263),camera('Market', (29,-120,52),(91,-54,6),100),camera('Starlight', (40,-124,37),(0,-69,11),48),camera('Parking', (47,-195,65),(112,-121,4),100),camera('Plan',(0,0,510),(0,0,0),335)]
sc.camera=cams[0]
sc.render.engine='BLENDER_EEVEE';sc.render.resolution_x=1500;sc.render.resolution_y=1250;sc.render.resolution_percentage=75
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
sc.view_settings.view_transform='AgX'
bpy.context.view_layer.update()
bpy.ops.file.pack_all();bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(MODEL/'CangsunCastlePark.blend'))
for cam in cams:
    sc.camera=cam
    sc.render.filepath=str(DOC/(cam.name+'.png'))
    bpy.ops.render.render(write_still=True)
print('STARLIGHT MODEL RENDER COMPLETE',len(bays),len(nativeprops),len(ped),flush=True)
