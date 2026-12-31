# -*- coding: utf-8 -*-
"""Independent CangsunCastlePark CS2 native package. Based on the repository's existing v0.6 native encoding.
No installation, no edits to existing Native/ or installers. Run after export.py.
"""
from pathlib import Path
import hashlib, json, struct, subprocess, re, copy, math, sys
from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageOps
P=Path(__file__).resolve().parent; ROOT=P.parent
ART=P/'Art'/'CangsunCastlePark'; TMP=P/'work'; NATIVE=P/'Native'; SUB=NATIVE/'CangsunCastlePark'
NATIVE.mkdir(exist_ok=True);SUB.mkdir(exist_ok=True)
NAME='CangsunCastlePark'
TPL=ROOT/'Native'
def digest(s):return hashlib.md5(('DFY.Cangsun.v1.'+s).encode()).hexdigest()
def cid(s):return digest('CID.'+s)
def h(s):return digest('filename.'+s)
def write(path,data,ident):
    if isinstance(data,str):data=data.encode('utf8')
    path.write_bytes(data);path.with_name(path.name+'.cid').write_text(ident,encoding='ascii')
def nibbles(s):return bytes.fromhex(''.join(s[i:i+2][::-1] for i in range(0,32,2)))
# Reuse repository BC7 encoder's standalone functions, no module-level side effects.
source=(ROOT/'build'/'dragon_native.py').read_text(encoding='utf8')
isolated=source[source.index('WEIGHTS4 ='):source.index('if __name__ == "__main__":')]
exec(compile(isolated,'existing repository BC7 functions','exec'),globals())
# Texture atlas is shared by all LOD; neutral PBR control/normal and matte masked.
base=ART/(NAME+'_BaseColor.png')
assert Image.open(base).size==(2048,2048)
# Correct original character region using exact source atlas PNG; the rest is material swatch bake.
# Blender RGB-file orientation: lower-left quadrant corresponds to bottom-left of image.
im=Image.open(base).convert('RGBA')
star=Image.open(P/'SourceAsset'/'StarlightMuse'/'StarlightMuse_BaseColor.png').convert('RGBA').resize((1024,1024),Image.Resampling.LANCZOS)
im.paste(star,(0,1024));im.save(base)
for suffix,rgba in [('ControlMask',(0,0,0,255)),('Emissive',(0,0,0,255)),('MaskMap',(0,255,0,30)),('Normal',(128,128,255,255))]:
    img=Image.new('RGBA',(2048,2048),rgba)
    orig=Image.open(P/'SourceAsset'/'StarlightMuse'/('StarlightMuse_'+suffix+'.png')).convert('RGBA').resize((1024,1024),Image.Resampling.LANCZOS)
    img.paste(orig,(0,1024));img.save(ART/(NAME+'_'+suffix+'.png'))
for l in (1,2):
    for suffix in ('BaseColor','ControlMask','Emissive','MaskMap','Normal'):
        Image.open(ART/(NAME+'_'+suffix+'.png')).resize((1024,1024),Image.Resampling.LANCZOS).save(ART/(NAME+'_LOD%d_'%l+suffix+'.png'))
surface=bytearray(next(TPL.glob('BlueWhalePavilionPark_[a-f0-9]*.Surface')).read_bytes())
assert len(surface)==206
for suffix,prop,srgb in [('BaseColor','_BaseColorMap',True),('ControlMask','_ControlMask',False),('Emissive','_EmissiveColorMap',True),('MaskMap','_MaskMap',False),('Normal','_NormalMap',False)]:
    key=NAME+'_'+suffix+'.Texture';ident=cid(key)
    write(NATIVE/(NAME+'_'+suffix+'_'+h(key)+'.Texture'),encode_cs2_texture(ART/(NAME+'_'+suffix+'.png'),srgb),ident)
    marker=prop.encode()+b'\xff';i=surface.index(marker)+len(marker);surface[i:i+16]=nibbles(ident)
sfkey=NAME+'.Surface';sfcid=cid(sfkey);write(NATIVE/(NAME+'_'+h(sfkey)+'.Surface'),bytes(surface),sfcid)
# Native geometry streams with exact attribute and cyclic triangle verification.
geom={}
header=next(TPL.glob('WhaleBayCity_[a-f0-9]*.Geometry')).read_bytes()[:138]
assert struct.unpack_from('<HII',header)==(1,1,3)
for lod in ('','_LOD1','_LOD2'):
    key=NAME+lod;d=np.load(TMP/(key+'.npz'))
    assert len(d['pos'])%3==0 and np.isfinite(d['pos']).all()
    order=np.arange(len(d['pos']),dtype='<u4').reshape(-1,3)[:,[0,2,1]].ravel()
    arrays={k:np.ascontiguousarray(d[k][order]) for k in ('pos','nor','tan','uv')}
    p=arrays['pos'];a,b,c=p.reshape(-1,3,3).transpose(1,0,2)
    area=float(np.linalg.norm(np.cross(b-a,c-a),axis=1).sum()/2)
    mn=p.min(0);mx=p.max(0);ni=len(p)
    packed=np.concatenate([arrays[k].view(np.uint8).reshape(ni,w) for k,w in [('pos',12),('nor',4),('tan',4),('uv',4)]],axis=1)
    row=np.ascontiguousarray(packed).view(np.dtype((np.void,24))).ravel()
    _,unique,inv=np.unique(row,return_index=True,return_inverse=True)
    inds=np.argsort(unique);remap=np.empty_like(inds);remap[inds]=np.arange(len(inds));unique=unique[inds];indices=remap[inv].astype('<u4')
    nv=len(unique)
    for k in arrays:np.ascontiguousarray(arrays[k][unique]).tofile(TMP/(key+'.'+k))
    indices.tofile(TMP/(key+'.index'))
    hd=bytearray(header);struct.pack_into('<7I6f',hd,86,nv,ni,1,0,ni,0,nv,*((mn+mx)/2),*((mx-mn)/2))
    (TMP/(key+'.header')).write_bytes(hd)
    keyg=key+'.Geometry';gpath=NATIVE/(key+'_'+h(keyg)+'.Geometry')
    gpath.with_name(gpath.name+'.cid').write_text(cid(keyg),encoding='ascii')
    geom[key]=dict(path=str(gpath),cid=cid(keyg),verts=nv,indices=ni,tris=ni//3,area=area,min=mn.tolist(),max=mx.tolist())
    print(key,ni//3,'triangles',nv,'indexed vertices',flush=True)
# Pull the repository's existing indexed encoder, run only on the three new streams.
s=(ROOT/'build'/'compile_all_native_v080.py').read_text(encoding='utf8')
a=s.index('"""import { createRequire }');b=s.index('""",',a+3)
encoder=TMP/'encode_castle.mjs';encoder.write_text(s[a+3:b],encoding='utf8')
meta=TMP/'geometry_meta.json';meta.write_text(json.dumps(geom,indent=2),encoding='utf8')
subprocess.run(['node',str(encoder),str(meta),str(TMP/'node_modules'/'meshoptimizer'),str(TMP)],check=True)
# Construct three render prefabs with fresh CIDs; no shared prefab identities with original mods.
meshcids={}
for lod in ('_LOD2','_LOD1',''):
    key=NAME+lod;gm=geom[key]
    template=next((TPL/'BlueWhalePavilionPark').glob('BlueWhalePavilionPark'+lod+' Mesh_*.Prefab')).read_text(encoding='utf8')
    template=template.replace('BlueWhalePavilionPark'+lod+' Mesh',key+' Mesh')
    template=re.sub(r'("m_GeometryAsset": \$fstrref:"CID:)[a-f0-9]{32}"',lambda m:m[1]+gm['cid']+'"',template)
    template=re.sub(r'("m_SurfaceAssets": \{[\s\S]*?CID:)[a-f0-9]{32}"',lambda m:m[1]+sfcid+'"',template)
    if not lod:
        template=re.sub(r'("m_LodMeshes": \{[\s\S]*?"\$rcontent": \[\s*\$fstrref:"CID:)[a-f0-9]{32}(",\s*\$fstrref:"CID:)[a-f0-9]{32}"',lambda m:m[1]+meshcids[NAME+'_LOD1']+m[2]+meshcids[NAME+'_LOD2']+'"',template)
    for prop,num in [('m_SurfaceArea',gm['area']),('m_VertexCount',gm['verts']),('m_IndexCount',gm['indices'])]:
        template=re.sub('"'+prop+'": [0-9.eE+-]+','"'+prop+'": '+str(num),template)
    for pt,vs in [('min',gm['min']),('max',gm['max'])]:
        for axis,val in zip('xyz',vs):
            template=re.sub(f'("{pt}": \\{{[^}}]*?"{axis}": )[-0-9.eE+]+',lambda m,c=val:m[1]+str(float(c)),template)
    k=key+' Mesh.Prefab';meshcids[key]=cid(k);write(SUB/(key+' Mesh_'+h(k)+'.Prefab'),template,meshcids[key])
icon=Image.open(P/'Docs'/'Entrance.png').convert('RGB')
icon=ImageOps.fit(icon,(512,512),method=Image.Resampling.LANCZOS)
iconfile=SUB/(NAME+'_Icon.png');icon.save(iconfile)
iconcid=cid('icon');iconfile.with_name(iconfile.name+'.cid').write_text(iconcid,encoding='ascii')
# Locale binary format, same as native repository.
def put(buf,s):
    b=s.encode('utf8');n=len(b)
    while n>=128:buf.append((n&127)|128);n>>=7
    buf.append(n);buf.extend(b)
def locale(loc,lang,title,desc,code):
    b=bytearray(struct.pack('<H',1))
    for x in (lang,loc,title):put(b,x)
    b.extend(struct.pack('<I',2));put(b,'Assets.NAME['+NAME+']');put(b,code);put(b,'Assets.DESCRIPTION['+NAME+']');put(b,desc);b.extend(struct.pack('<I',0))
    k=NAME+'_'+loc+'.loc';write(SUB/(NAME+'_'+h(NAME+'.Prefab')+'_'+loc+'.loc'),bytes(b),cid(k))
locale('zh-HANS','ChineseSimplified','汉语','占地40×40格，中世纪苍隼堡、31米星芒广场、西侧136车位停车庭院、东侧预留商业道路和用地、原生喷泉及园林。', '苍隼堡 · 星芒商业公园')
locale('zh-HANT','ChineseTraditional','繁體中文','佔地40×40格，中世紀蒼隼堡、31米星芒廣場、西側136車位停車庭院、東側預留商業用地。','蒼隼堡 · 星芒商業公園')
locale('en-US','English','English','A 40x40 medieval castle park with a 31 m Starlight Muse, west 136-bay parking court, vacant east commercial road blocks and native gardens.','Cangsun Castle · Starlight Park')
# Odin type references are local to each input template. Expand them before combining to prevent type index collisions.
def walk(x):
    yield x
    if isinstance(x,dict):
        for v in x.values():yield from walk(v)
    elif isinstance(x,list):
        for v in x:yield from walk(v)
def parse(path):
    j=json.loads(path.read_text(encoding='utf8').replace('$fstrref:',''))
    t={int(x['$type'].split('|',1)[0]):x['$type'].split('|',1)[1] for x in walk(j) if isinstance(x,dict) and isinstance(x.get('$type'),str)}
    for x in walk(j):
        if isinstance(x,dict) and '$type' in x:x['$type']=t[int(str(x['$type']).split('|',1)[0])]
    return j
def components(j):return {x['name']:x for x in j['components']['$rcontent']}
park=parse(next(f for f in (TPL/'BlueWhalePavilionPark').glob('BlueWhalePavilionPark_*.Prefab') if ' Mesh' not in f.name))
station=parse(next(f for f in (TPL/'WhaleBayCity').glob('WhaleBayCity_*.Prefab') if ' Mesh' not in f.name))
park.update(name=NAME,m_LotWidth=40,m_LotDepth=40,m_AccessType=0,m_Circular=False)
park['m_Meshes']['$rcontent'][0]['m_Mesh']='CID:'+meshcids[NAME]
c=components(park)
c['ServiceConsumption'].update(m_Upkeep=36000,m_ElectricityConsumption=2200,m_WaterConsumption=1600,m_GarbageAccumulation=900,m_TelecomNeed=0)
c['PlaceableObject'].update(m_ConstructionCost=2100000,m_XPReward=1800)
c['ServiceCoverage'].update(m_Range=1800,m_Capacity=1800,m_Magnitude=17)
c['Park'].update(m_MaintenancePool=3000,m_AllowHomeless=False)
c['Attraction']['m_Attractiveness']=140
c['LeisureProvider'].update(m_Efficiency=35,m_Resources=0,m_LeisureType=3)
c['LeisureProfile'].update(m_LeisureTier=100,m_CustomLeisurePoints=30)
c['VisitLocation']['m_Capacity']=400
c['UIObject'].update(m_Priority=247,m_Icon='assetdb://global/'+iconcid,m_IsDebugObject=False)
guids=json.loads((ROOT/'Network'/'vanilla.json').read_text(encoding='utf8'))
layout=json.loads((P/'Docs'/'layout.json').read_text(encoding='utf8'))
def rec(x):return copy.deepcopy(x)
def point(x,y,z=0):return (-float(x),float(z),-float(y))
def fill(v,p):v.update(zip('xyz',p))
def fresh_refs(tag,proto,edges,refkey,refname):
    out=[];nodes={};seen=set()
    for a,b in edges:
        a=point(*a);b=point(*b)
        if a==b or (a,b) in seen or (b,a) in seen:continue
        seen.add((a,b));o=rec(proto);o[refkey]='UnityGUID:'+guids[refname]
        o['m_NodeIndex'].update(x=nodes.setdefault(a,len(nodes)),y=nodes.setdefault(b,len(nodes)))
        o['m_ParentMesh'].update(x=-1,y=-1)
        for i,k in enumerate('abcd'):fill(o['m_BezierCurve'][k],tuple(round((u*(3-i)+v*i)/3,6) for u,v in zip(a,b)))
        out.append(o)
    return out,nodes
lcomp=c['ObjectSubLanes'];lproto=lcomp['m_SubLanes']['$rcontent'][0]
lanes,lnodes=fresh_refs('ped',lproto,layout['pedestrian_edges'],'m_LanePrefab','Invisible Pedestrian Lane 2')
lcomp['m_SubLanes']['$rcontent']=lanes
ncomp=rec(components(station)['ObjectSubNets']);nproto=ncomp['m_SubNets']['$rcontent'][0]
# Both public small roads and invisible parking aisles share the same actual node IDs.
nets=[];nnodes={};nseen=set();roadtype=[]
for row in layout['vehicle_edges']:
    a,b=point(*row['a']),point(*row['b'])
    kind=row['kind'];assert kind in ('Small Road','Invisible Road Path - 1xOneway')
    assert (a,b) not in nseen and (b,a) not in nseen and a!=b
    assert math.dist(a,b)<=192
    nseen.add((a,b));o=rec(nproto);o['m_NetPrefab']='UnityGUID:'+guids[kind]
    o['m_NodeIndex'].update(x=nnodes.setdefault(a,len(nnodes)),y=nnodes.setdefault(b,len(nnodes)))
    o['m_ParentMesh'].update(x=-1,y=-1)
    for i,k in enumerate('abcd'):fill(o['m_BezierCurve'][k],tuple(round((u*(3-i)+v*i)/3,6) for u,v in zip(a,b)))
    nets.append(o);roadtype.append(kind)
ncomp['m_SubNets']['$rcontent']=nets;park['components']['$rcontent'].append(ncomp)
# Native trees, base-game fountains, seating, parking bay decals and access markers.
oc=c['ObjectSubObjects'];oproto=oc['m_SubObjects']['$rcontent'][0];objects=[]
for row in layout['native_objects']:
    name=row['name'];assert name in guids,name
    o=rec(oproto);o['m_Object']='UnityGUID:'+guids[name]
    fill(o['m_Position'],point(row['x'],row['y'],row['z']))
    yaw=math.radians(row['yaw'])
    o['m_Rotation']['value'].update(x=0,y=round(math.sin(yaw/2),8),z=0,w=round(math.cos(yaw/2),8))
    o['m_ParentMesh']=-1
    o['m_PreserveAge']=name in ('OakTree01','EU_ChestnutTree01','Cypress01','SycamoreMaple01')
    o['m_Age']=.65 if o['m_PreserveAge'] else 0
    objects.append(o)
oc['m_SubObjects']['$rcontent']=objects
ac=c['ObjectSubAreas'];aproto=ac['m_SubAreas']['$rcontent'][0];areas=[]
def area(name,x0,x1,y0,y1):
    o=rec(aproto);o['m_AreaPrefab']='UnityGUID:'+guids[name]
    for k,(x,y) in enumerate([(x0,y0),(x1,y0),(x1,y1),(x0,y1)]):fill(o['m_NodePositions']['$rcontent'][k],point(x,y))
    o['m_ParentMeshes']['$pcontent']=[-1]*4
    areas.append(o)
for row in layout['native_areas']:area(row['name'],row['x0'],row['x1'],row['y0'],row['y1'])
ac['m_SubAreas']['$rcontent']=areas
# Odin serializer: all types normalized, IDs and array lengths rebuilt.
types={};ids=0
for o in walk(park):
    if not isinstance(o,dict):continue
    if '$type' in o:
        k=o['$type']
        if k in types:o['$type']=types[k]
        else:types[k]=len(types);o['$type']=str(types[k])+'|'+k
    if '$id' in o:o['$id']=ids;ids+=1
    if '$rlength' in o:o['$rlength']=len(o['$rcontent'])
    if '$plength' in o:o['$plength']=len(o['$pcontent'])
ptext=json.dumps(park,ensure_ascii=False,indent=4)
ptext=re.sub(r'"((?:UnityGUID|CID):[a-f0-9]{32})"',r'$fstrref:"\1"',ptext)+'\n'
k=NAME+'.Prefab';write(SUB/(NAME+'_'+h(k)+'.Prefab'),ptext,cid(k))
# Verify native generated refs, CIDs and connected pedestrian graph.
files=list(NATIVE.rglob('*.cid'));cids={f.read_text().strip() for f in files}
assert len(cids)==len(files)
for f in files:assert f.with_name(f.name[:-4]).is_file()
for f in SUB.glob('*.Prefab'):
    contents=f.read_text(encoding='utf8')
    assert set(re.findall('CID:([a-f0-9]{32})',contents))<=cids
    assert set(re.findall('UnityGUID:([a-f0-9]{32})',contents))<=set(guids.values())|set(re.findall('UnityGUID:([a-f0-9]{32})',next((TPL/'BlueWhalePavilionPark').glob('BlueWhalePavilionPark_*.Prefab')).read_text()))
g=defaultdict(set)
for e in lanes:
    a,b=(e['m_NodeIndex'][k] for k in 'xy');g[a].add(b);g[b].add(a)
q=[0];seen={0}
while q:
    for n in g[q.pop()]-seen:seen.add(n);q.append(n)
assert len(seen)==len(lnodes)
counts=Counter(x['name'] for x in layout['native_objects'])
assert counts['ParkingLotDecal02']==len(layout['parking_bays'])==136
assert layout['shops']==0
# Verify public road connection to every parking lane and commercial road node.
ng=defaultdict(set);direct=defaultdict(set)
for e,k in zip(nets,roadtype):
    a,b=(e['m_NodeIndex'][x] for x in 'xy')
    ng[a].add(b);ng[b].add(a);direct[a].add(b)
    if k=='Small Road':direct[b].add(a)
entry=nnodes[point(40,-160)]
def reachable(graph,start):
    q=[start];s={start}
    while q:
        for n in graph[q.pop()]-s:s.add(n);q.append(n)
    return s
assert len(reachable(ng,entry))==len(nnodes)
assert len(reachable(direct,entry))==len(nnodes)
assert entry in reachable(direct,nnodes[point(-65,-40)])
# Separate parking/park entities from commercial buildable land.
for row in layout['native_objects']:
    for z in layout['commercial_plots']:
        assert not (z['x0']<=row['x']<=z['x1'] and z['y0']<=row['y']<=z['y1']),row
for z in layout['commercial_plots']:
    for a in layout['native_areas']:
        assert not (z['x0']<a['x1'] and z['x1']>a['x0'] and z['y0']<a['y1'] and z['y1']>a['y0']), (z,a)
cells=sum(((z['x1']-z['x0'])//8)*((z['y1']-z['y0'])//8) for z in layout['commercial_plots'])
# Public Small Road is a native base game road prefab; actual zoning on a 40x40 lot remains a game test.
assert cells==84,cells
assert min(x['x'] for x in layout['native_objects'])>=-160 and max(x['x'] for x in layout['native_objects'])<=160
assert min(x['y'] for x in layout['native_objects'])>=-160 and max(x['y'] for x in layout['native_objects'])<=160
stats={k:{a:v for a,v in x.items() if a not in ('path',)} for k,x in geom.items()}
validation=dict(status='offline_native_candidate',game_validation=False,lot=[40,40],size_m=[320,320],mesh=stats,pedestrian_nodes=len(lnodes),pedestrian_edges=len(lanes),reached=len(seen),vehicle_nodes=len(nnodes),vehicle_edges=len(nets),public_road_edges=roadtype.count('Small Road'),parking_road_edges=roadtype.count('Invisible Road Path - 1xOneway'),road_reached=len(reachable(direct,entry)),planned_commercial_cells=cells,commercial_native_objects=0,statue_height_m=31,native_refs=dict(counts),native_objects=len(objects),native_areas=len(areas),parking_bays=136,shops=0,native_CIDs=len(cids))
(P/'Docs'/'native_validation.json').write_text(json.dumps(validation,ensure_ascii=False,indent=2),encoding='utf8')
manifest=[dict(path=f.relative_to(NATIVE).as_posix(),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),bytes=f.stat().st_size) for f in sorted(NATIVE.rglob('*')) if f.is_file()]
(P/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf8')
print('PASS static native refs, footprint, pedestrian reachability; %d unique CIDs, %d files'%(len(cids),len(manifest)),flush=True)
