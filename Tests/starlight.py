"""Run in the repo with python3 Tests/starlight.py. Only reads the two new figure sets."""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from preflight import ROOT, mesh, png, require
for name in ('StarlightChibi', 'StarlightMuse'):
    out=ROOT/'Art'/name
    require(out.is_dir(), 'missing character: '+name)
    require(len(list(out.iterdir()))==18,name+' should have three FBX and 15 PNG')
    meta=json.loads((ROOT/'Docs'/'Starlight'/'geometry.json').read_text('utf8'))[name]
    master=meta['master']
    require(master['triangles']==sum(master['parts'].values())==1000000,'master count')
    require(master['source']==name+'_Master.blend','master name')
    packed=ROOT/'Model'/master['source']
    chunks=sorted((ROOT/'Model'/'StarlightMasters').glob(packed.name+'.[0-9][0-9][0-9]'))
    require(packed.is_file() or chunks, 'missing master source')
    if chunks:
        require(hashlib.sha256(b''.join(f.read_bytes() for f in chunks)).hexdigest()==master['sha256'],'master volumes')
    if packed.is_file():
        require(hashlib.sha256(packed.read_bytes()).hexdigest()==master['sha256'],'master digest')
    rows=master['retopology']
    require(len(rows)==3,'one sample report per LOD')
    for row in rows:
        used=row['chart_samples']+row['projected']
        require(used+row['cage_kept']==row['vertices'] and used>.9*row['vertices'],'master sampling')
    counts=[]
    for level,budget in enumerate((140000,42000,9500)):
        suffix=('_LOD'+str(level)) if level else ''
        key=name+suffix
        data=meta[key]
        bounds=data['fbx_bounds_cm']
        require(abs(bounds[1][0])<.01 and abs(bounds[1][1]-3200)<.01, '32m at ground')
        counts.append(mesh(name,suffix,budget,bounds))
        require(counts[-1]==data['triangles'],'wrong count')
        for channel in ('BaseColor','Normal','ControlMask','MaskMap','Emissive'):
            png(out/(key+'_'+channel+'.png'),512 if level else 2048)
    require(counts[0]>counts[1]>counts[2], 'LOD order')
    png(ROOT/'Menu'/(name+'_Icon.png'),512)
    for ext in ('.blend','.glb'):
        require((ROOT/'Model'/(name+ext)).stat().st_size>1024, 'missing '+ext)
    print(name,'PASS',counts)
