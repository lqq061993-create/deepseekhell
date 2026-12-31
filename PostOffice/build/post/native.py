"""Compile only the two new assets. Never modify the parent package."""
from pathlib import Path
import re,copy,json,hashlib,struct,subprocess,sys
import numpy as np
from formats import encode_cs2_texture,build_loc,write_with_cid,write_odin,LANG_META
root=Path(__file__).resolve().parents[2]
cache=Path(sys.argv[1]).resolve()
source=root.parent/'Native'
out=root/'Native'
base='WhaleBayPost'
tpl='BlueWhalePavilionPark'
out.mkdir(exist_ok=True)
def identifier(s):
    return hashlib.sha256(('DFY.WhaleBayPost.v1.'+s).encode()).hexdigest()[:32]
def cid(s):return identifier('cid.'+s)
def file(k,ext,folder=out):
    return folder/(k+'_'+identifier(k+'.'+ext)+'.'+ext)
def swizzle(s):return bytes.fromhex(''.join(s[i:i+2][::-1] for i in range(0,32,2)))
def shared_textures():
    surface=bytearray(next(source.glob(tpl+'_[0-9a-f]*.Surface')).read_bytes())
    for slot,field in [('BaseColor','_BaseColorMap'),('MaskMap','_MaskMap'),('Emissive','_EmissiveColorMap'),('ControlMask','_ControlMask'),('Normal','_NormalMap')]:
        k=base+'_'+slot
        data=encode_cs2_texture(root/'Art'/base/(k+'.png'),slot in ('BaseColor','Emissive'))
        value=cid(k+'.Texture')
        write_with_cid(file(k,'Texture'),data,value)
        marker=field.encode()+b'\xff';i=surface.index(marker)+len(marker)
        surface[i:i+16]=swizzle(value)
    write_with_cid(file(base,'Surface'),surface,cid(base+'.Surface'))
def geometry():
    info={}
    for p in sorted(cache.glob(base+'*.npz')):
        k=p.stem
        assert re.fullmatch(base+'(HD)?(_LOD[12])?',k)
        d=np.load(p)
        order=np.arange(len(d['pos'])).reshape(-1,3)[:,[0,2,1]].ravel()
        arrays={a:np.ascontiguousarray(d[a][order]) for a in ('pos','nor','tan','uv')}
        xyz=arrays['pos'];mn=xyz.min(0);mx=xyz.max(0)
        a,b,c=xyz.reshape(-1,3,3).transpose(1,0,2)
        areas=np.linalg.norm(np.cross(b-a,c-a),axis=1)*.5
        assert np.all(areas>0) and np.isfinite(xyz).all(),k
        ni=len(order)
        packed=np.column_stack([v.view('u1').reshape(ni,-1) for v in arrays.values()])
        _,unique,inv=np.unique(packed.view('V24').ravel(),return_index=True,return_inverse=True)
        sort=np.argsort(unique);indices=np.argsort(sort)[inv].astype('<u4')
        unique=unique[sort];nv=len(unique)
        for key,arr in arrays.items():arr[unique].tofile(cache/(k+'.'+key))
        indices.tofile(cache/(k+'.index'))
        h=bytearray(next(source.glob(tpl+'_[a-f0-9]*.Geometry')).read_bytes()[:138])
        assert struct.unpack_from('<HII',h)==(1,1,3)
        struct.pack_into('<7I6f',h,86,nv,ni,1,0,ni,0,nv,*((mn+mx)/2),*((mx-mn)/2))
        (cache/(k+'.header')).write_bytes(h)
        path=file(k,'Geometry')
        info[k]=dict(path=str(path),verts=nv,indices=ni,tris=ni//3,area=float(areas.sum()),min=mn.tolist(),max=mx.tolist())
        path.with_name(path.name+'.cid').write_text(cid(k+'.Geometry'),encoding='ascii')
    assert len(info)==6
    meta=cache/'geometry.json';meta.write_text(json.dumps(info))
    subprocess.run(['node',str(Path(__file__).with_name('encode.mjs')),str(meta),str(cache),str(cache)],check=True)
    return info
def mesh(name,suffix,g):
    k=name+suffix
    text=next((source/tpl).glob(tpl+suffix+' Mesh_*.Prefab')).read_text(encoding='utf8')
    text=text.replace(tpl+suffix+' Mesh',k+' Mesh')
    refs=([cid(name+'_LOD1 Mesh.Prefab'),cid(name+'_LOD2 Mesh.Prefab')] if not suffix else [])+[cid(k+'.Geometry'),cid(base+'.Surface')]
    assert len(re.findall('CID:[a-f0-9]{32}',text))==len(refs)
    text=re.sub('CID:[a-f0-9]{32}',lambda m:'CID:'+refs.pop(0),text)
    for prop,num in [('m_SurfaceArea',round(g['area'],3)),('m_VertexCount',g['verts']),('m_IndexCount',g['indices'])]:
        text=re.sub('"'+prop+'": [-+0-9.eE]+','"'+prop+'": '+str(num),text)
    for point in ('min','max'):
        for axis,value in zip('xyz',g[point]):
            text=re.sub('("'+point+'": [{][^}]*?"'+axis+'": )[-0-9.eE+]+',lambda m:m[1]+str(round(value,4)),text)
    write_with_cid(file(k+' Mesh','Prefab',out/name),text.encode(),cid(k+' Mesh.Prefab'))
def component(n,typ,**props):
    return {'$id':0,'$type':str(n)+'|Game.Prefabs.'+typ+', Game','name':typ,'active':True,**props}
def prefab(name):
    j=json.loads(next((source/tpl).glob(tpl+'_'+'?'*32+'.Prefab')).read_text(encoding='utf8').replace('$fstrref:',''))
    j.update(name=name,m_LotWidth=12,m_LotDepth=10,m_AccessType=7)
    j['m_Meshes']['$rcontent'][0]['m_Mesh']='CID:'+cid(name+' Mesh.Prefab')
    c={v['name']:v for v in j['components']['$rcontent']}
    keep='ServiceConsumption ServiceObject PlaceableObject ServiceCoverage CityServiceBuilding UIObject ObjectSubLanes ObjectSubObjects'.split()
    j['components']['$rcontent']=[c[k] for k in keep]
    c['ServiceConsumption'].update(m_Upkeep=52000,m_ElectricityConsumption=1250,m_WaterConsumption=1800,m_GarbageAccumulation=250)
    c['ServiceObject']['m_Service']='UnityGUID:f1e68be9e9035b9408973131096ac7a8'
    c['UIObject'].update(m_Group='UnityGUID:27055373da14b604f989d5e5650bd74f',m_Icon='assetdb://global/'+cid(name+'.png'),m_Priority=115+int(name.endswith('HD')))
    c['PlaceableObject'].update(m_ConstructionCost=620000,m_XPReward=650)
    c['ServiceCoverage'].update(m_Range=3200,m_Capacity=30000,m_Magnitude=2)
    j['components']['$rcontent'].extend([
        component(90,'PostFacility',m_PostVanCapacity=40,m_PostTruckCapacity=0,m_MailStorageCapacity=300000,m_MailBoxCapacity=1500,m_SortingRate=0),
        component(91,'Workplace',m_Workplaces=80,m_Complexity=1,m_EveningShiftProbability=.25,m_NightShiftProbability=.2)])
    # Use the park's native vector/Bezier declarations, with all new points.
    lanes=c['ObjectSubLanes']['m_SubLanes']['$rcontent']
    objs=c['ObjectSubObjects']['m_SubObjects']['$rcontent']
    l0=copy.deepcopy(lanes[0]);obj0=copy.deepcopy(objs[0])
    lanes.clear();objs.clear()
    nets=[]
    j['components']['$rcontent'].append(component(92,'ObjectSubNets',m_InvertWhen=0,m_SubNets={'$id':0,'$type':'93|Game.Prefabs.ObjectSubNetInfo[], Game','$rlength':0,'$rcontent':nets}))
    def link(a,b,pts,road=False):
        line=copy.deepcopy(l0)
        if road:
            line['$type']='94|Game.Prefabs.ObjectSubNetInfo, Game'
            del line['m_LanePrefab']
            line['m_NetPrefab']='UnityGUID:81c9e0309f4803a4a954aff614f9e944'
            line['m_Upgrades']=None
        else:line['m_LanePrefab']='UnityGUID:4de9caa6b56ecda4fb7f1bc5e90bb96e'
        line['m_NodeIndex'].update(x=a,y=b)
        line['m_ParentMesh'].update(x=-1,y=-1)
        if len(pts)==2:
            pts=[tuple((x*(3-t)+y*t)/3 for x,y in zip(pts[0],pts[1])) for t in range(4)]
        for key,(x,y,z) in zip('abcd',pts):line['m_BezierCurve'][key].update(x=round(x,5),y=round(y,5),z=round(z,5))
        (nets if road else lanes).append(line)
    def place(guid,x,y,z,qy,qw,parent):
        obj=copy.deepcopy(obj0)
        obj.update(m_Object='UnityGUID:'+guid,m_ParentMesh=parent,m_GroupIndex=-1,m_Probability=100)
        obj['m_Position'].update(x=x,y=y,z=z)
        obj['m_Rotation']['value'].update(x=0,y=qy,z=0,w=qw)
        objs.append(obj)
    # Native +Z = street. The two wings and centre share a clear pedestrian cross aisle.
    for s,i in [(-1,0),(1,6)]:
        x=s*8
        v=[(x,0,40),(x,.115,28),(x,.14,23),(x,.2,20.5),(s*21,.115,28),(s*21,.566,19.52)]
        for u,t in [(0,1),(1,2),(2,3),(1,4),(4,5)]:link(i+u,i+t,[v[u],v[t]])
        place('d69b0d6310cb4f5469934fd93238e54b',x,0,39.5,1,0,-1)
        for u in [3,5]:place('c30226ded1fc8d64abee5d0bd2554bc4',*v[u],0,1,0)
    link(1,7,[(-8,.115,28),(8,.115,28)])
    # Dedicated dispatch loop; through-traffic stays clear of loading dock bumpers.
    route=[(-43.4,0,40),(-43.4,.05,-25),(-35.4,.05,-33),(-15,.05,-33),(15,.05,-33),(35.4,.05,-33),(43.4,.05,-25),(43.4,0,40)]
    bends={1:[(-43.4,.05,-29.4183),(-39.8183,.05,-33)],5:[(39.8183,.05,-33),(43.4,.05,-29.4183)]}
    for i in range(len(route)-1):
        link(i,i+1,[route[i],*bends.get(i,[]),route[i+1]],True)
    # PostOffice01 uses a -90 degree local yaw on its +X through segment.
    # Keep both markers on straight runs and six metres clear of the joins.
    for x in (-21,21):
        place('6a9b131729aa90b45882ee0416056815',x,.05,-33,-.70710678,.70710678,-1)
    bp=file(name,'Prefab',out/name)
    write_odin(bp,j,cid(name+'.Prefab'))
    icon=(root/'Menu'/(name+'_Icon.png')).read_bytes()
    write_with_cid(out/name/(name+'_Icon_020.png'),icon,cid(name+'.png'))
    hd=name.endswith('HD')
    labels=[
        ('鲸湾邮政中心 · 大型邮局'+('（高模版）' if hd else '（流畅版）'),'12×10 格。醒狮迎春中庭，两翼设寄递柜台和自助取件柜。可容纳 40 辆投递车，储存 30 万件邮件。正面临街，后场通行请保持平整。'),
        ('鯨灣郵政中心 · 大型郵局'+('（高模版）' if hd else '（流暢版）'),'12×10 格。醒獅迎春中庭，兩翼設寄遞櫃檯和自助取件櫃。可容納 40 輛投遞車，儲存 30 萬件郵件。正面臨街，請預留平坦用地。'),
        ('Whale Bay Central Post Office ('+('HD' if hd else 'Lite')+')','12 × 10 cells. A New Year lion overlooks the atrium between eight service counters and parcel lockers. Capacity for 40 postal vans and 300,000 mail items. Place on a level road.')]
    for (loc,lang,display),(title,desc) in zip(LANG_META,labels):
        write_with_cid(bp.with_name(bp.stem+'_'+loc+'.loc'),build_loc(name,lang,loc,display,title,desc),cid(name+loc))
if __name__=='__main__':
    shared_textures()
    info=geometry()
    for name in [base,base+'HD']:
        for suffix in ('','_LOD1','_LOD2'):mesh(name,suffix,info[name+suffix])
        prefab(name)
    print('Compiled postal assets:',len(list(out.rglob('*.cid'))))
