"""Check the shipped postal assets, independently of the Blender build."""
from pathlib import Path
import hashlib, json, re, struct, sys
from preflight import mesh, png, ROOT
N=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'Native'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
ids={p.read_text().strip():p for p in N.rglob('*.cid')}
assert len(ids)==len(list(N.rglob('*.cid')))
for name in ('WhaleBayPost','WhaleBayPostHD'):
    pref=list((N/name).glob(name+'_'+'?'*32+'.Prefab'))
    assert len(pref)==1, name+' must have one native building'
    obj=json.loads(pref[0].read_text(encoding='utf8').replace('$fstrref:',''))
    assert (obj['name'],obj['m_LotWidth'],obj['m_LotDepth'])==(name,12,10)
    parts={c['name']:c for c in obj['components']['$rcontent']}
    assert not {'Park','Attraction','LeisureProvider','UniqueObject'} & parts.keys()
    assert parts['ServiceObject']['m_Service'].endswith('f1e68be9e9035b9408973131096ac7a8')
    assert parts['UIObject']['m_Group'].endswith('27055373da14b604f989d5e5650bd74f')
    assert parts['PostFacility']['m_PostVanCapacity']==40
    assert parts['PostFacility']['m_MailStorageCapacity']==300000
    assert parts['Workplace']['m_Workplaces']==80
    assert len(list((N/name).glob('*.loc')))==3
    for f in (N/name).glob('*.Prefab'):
        for ref in re.findall(r'(?:CID:|assetdb://global/)([a-f0-9]{32})',f.read_text()):
            assert ref in ids and ids[ref].with_suffix('').is_file(),f
    print(name,'postal prefab OK')
    # Both pedestrian entries reach the front edge. Fleet bends stay outside the hall.
    lanes=parts['ObjectSubLanes']['m_SubLanes']['$rcontent']
    roads=parts['ObjectSubNets']['m_SubNets']['$rcontent']
    assert len(lanes)==11 and len(roads)==7
    for road,edges in enumerate([lanes,roads]):
        pts={};visited=set()
        for e in edges:
            curve=e['m_BezierCurve']
            for i,k in [('x','a'),('y','d')]:
                node=e['m_NodeIndex'][i];pos=tuple(curve[k][a] for a in 'xyz')
                assert pts.setdefault(node,pos)==pos
            if road:
                assert e['m_NetPrefab'].endswith('81c9e0309f4803a4a954aff614f9e944')
                if visited:assert e['m_NodeIndex']['x']==end
                end=e['m_NodeIndex']['y']
                visited.add(end)
                for q in range(101):
                    t=q/100
                    x,z=[sum(curve[k][a]*w for k,w in zip('abcd',[(1-t)**3,3*t*(1-t)**2,3*t*t*(1-t),t**3])) for a in 'xz']
                    assert abs(x)<=48.001 and abs(z)<=40.001 and (abs(x)>=40 or z<=-28)
        assert len([p for p in pts.values() if p[2]==40])==2
        reached={0}
        for _ in pts:
            for e in edges:
                a,b=[e['m_NodeIndex'][q] for q in 'xy']
                if a in reached or b in reached:reached.update([a,b])
        assert reached==set(pts)
    markers=parts['ObjectSubObjects']['m_SubObjects']['$rcontent']
    assert sum(m['m_Object'].endswith('6a9b131729aa90b45882ee0416056815') for m in markers)==2
    assert sum(m['m_Object'].endswith('c30226ded1fc8d64abee5d0bd2554bc4') for m in markers)==4
    counts=[]
    for suffix,budget in zip(['','_LOD1','_LOD2'],[180000,75000,25000] if name.endswith('HD') else [75000,25000,8500]):
        k=name+suffix
        count=mesh(name,suffix,budget,((-4800,4800),(0,2428),(-4000,4000)))
        counts.append(count)
        g=next(N.glob(k+'_'+'?'*32+'.Geometry'))
        data=g.read_bytes()
        nv,ni=struct.unpack_from('<II',data,86)
        assert ni==count*3 and 0<nv<ni
        assert sum(struct.unpack_from('<I',data,i)[0] for i in (78,22,26,30,38))+138==len(data)
        render=next((N/name).glob(k+' Mesh_*.Prefab')).read_text()
        assert g.with_suffix('.Geometry.cid').read_text().strip() in render
        assert f'"m_VertexCount": {nv}' in render and f'"m_IndexCount": {ni}' in render
        if name=='WhaleBayPost':
            for attr in ('BaseColor','MaskMap','Emissive','Normal','ControlMask'):
                png(ROOT/'Art'/name/(k+'_'+attr+'.png'),512 if suffix else 2048)
    assert counts[0]>counts[1]>counts[2]
    png(ROOT/'Menu'/(name+'_Icon.png'),512)
    assert sha(ROOT/'Menu'/(name+'_Icon.png'))==sha(N/name/(name+'_Icon_020.png'))
surface,=N.glob('*.Surface')
for tex in N.glob('*.Texture'):
    ident=tex.with_suffix('.Texture.cid').read_text()
    assert bytes.fromhex(''.join(ident[i:i+2][::-1] for i in range(0,32,2))) in surface.read_bytes()
    assert struct.unpack_from('<HHHHB',tex.read_bytes())==(5,2048,2048,1,12)
manifest=ROOT/'Installer'/'native.json'
rows=json.loads(manifest.read_text())
assert sha(manifest) in (ROOT/'Installer'/'Native.ps1').read_text(encoding='utf-8-sig')
assert len(ids)==28 and len(rows)==56 and len(list(N.glob('*.Texture')))==5
assert {p.relative_to(N).as_posix() for p in N.rglob('*') if p.is_file()}=={r['path'][13:] for r in rows}
for r in rows:
    assert r['path'].startswith('ImportedData/WhaleBayPost')
    assert sha(N/r['path'][13:])==r['after'],r['path']
old={f.read_text().strip() for f in (ROOT.parent/'Native').rglob('*.cid')}
assert not old.intersection(ids)
print('OK: 2 buildings, 6 meshes, 28 unique CIDs, 56 native files and hash list. Offline only.')
