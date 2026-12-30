"""Assemble the GitHub high-master parts into the regular Model directory.
Never replace an unrelated existing file. Each part and final file are verified.
"""
from pathlib import Path
import hashlib,json,os,tempfile
R=Path(__file__).resolve().parents[2]
root=R/'Model'/'StarlightHighParts'
m=json.loads((root/'manifest.json').read_text())
assert m['schema']==1
def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
for name,entry in m['models'].items():
    assert name in ('StarlightChibi_High.blend','StarlightMuse_High.blend')
    dest=root.parent/name
    if dest.exists():
        if dest.stat().st_size==entry['size'] and digest(dest)==entry['sha256']:
            print('MATCH',dest.name);continue
        raise SystemExit(f'Existing nonmatching master retained: {dest}')
    handle, temp=tempfile.mkstemp(dir=dest.parent,prefix=name+'.',suffix='.tmp')
    temp=Path(temp)
    try:
        with os.fdopen(handle,'wb') as out:
            for index, part in enumerate(entry['parts']):
                assert part['file']==name+f'.part{index:03d}'
                p=root/part['file']
                assert p.stat().st_size==part['size'] and digest(p)==part['sha256'],p.name
                out.write(p.read_bytes())
        assert temp.stat().st_size==entry['size'] and digest(temp)==entry['sha256'],name
        # Publish exclusively; never replace a file created during the check.
        os.link(temp,dest)
        print('RESTORED',dest.name,entry['sha256'])
    finally:
        temp.unlink(missing_ok=True)
