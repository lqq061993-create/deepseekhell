from pathlib import Path
import json, hashlib, zipfile
P=Path(__file__).resolve().parent
N=P/'Native'
m=json.loads((P/'manifest.json').read_text(encoding='utf8'))
assert len(m)==34
for r in m:
    f=N/r['path'];assert f.is_file() and f.stat().st_size==r['bytes'] and hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256']
files=[P/'Install-Cangsun.ps1',P/'manifest.json',P/'README.md']+[P/x for x in ['0-CheckOnly.cmd','1-Install.cmd','2-Status.cmd','3-Restore.cmd']]+[f for f in N.rglob('*') if f.is_file()]+[f for f in (P/'Docs').iterdir() if f.is_file() and f.name!='InstallerQA.txt']
D=P/'Package';D.mkdir(exist_ok=True)
Z=D/'CangsunCastlePark-Windows.zip'
with zipfile.ZipFile(Z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for f in files:z.write(f,f.relative_to(P).as_posix())
with zipfile.ZipFile(Z) as z:
    assert z.testzip() is None
    for r in m:assert hashlib.sha256(z.read('Native/'+r['path'])).hexdigest()==r['sha256']
print('Package validated',Z.name,Z.stat().st_size,hashlib.sha256(Z.read_bytes()).hexdigest())
(D/'SHA256.txt').write_text(hashlib.sha256(Z.read_bytes()).hexdigest()+'  '+Z.name+'\n',encoding='ascii')
