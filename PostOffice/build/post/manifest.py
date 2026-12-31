"""Create an allowlist for this package only and pin its exact bytes in Native.ps1."""
from pathlib import Path
import hashlib,re,json
root=Path(__file__).resolve().parents[2]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
previous=json.loads((root/'build/post/b7e6952.json').read_bytes())
files=[]
for p in sorted((root/'Native').rglob('*')):
    if not p.is_file():continue
    assert p.name.startswith('WhaleBayPost') and not p.is_symlink()
    key='ImportedData/'+p.relative_to(root/'Native').as_posix()
    after=digest(p)
    if key.endswith('.cid'):assert previous[key]==after
    files.append(dict(path=key,before=previous[key] if previous[key]!=after else '',after=after))
assert len(files)==56
m=root/'Installer'/'native.json'
m.write_bytes((json.dumps(files,indent=2)+'\n').encode())
p=m.with_name('Native.ps1')
s=p.read_text(encoding='utf-8-sig')
s,n=re.subn(r"(?<=Digest \$manifest\) -ne ')[0-9a-f]{64}",digest(m),s)
assert n==1
p.write_bytes(s.encode('utf-8-sig'))
print('Manifest',digest(m),len(files),'files')
