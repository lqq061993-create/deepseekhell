"""Remove absolute authoring paths without shifting FBX binary node offsets."""
import re,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
for f in (root/'Art').glob('*/*.fbx'):
    raw=f.read_bytes()
    for p in [root/'Model'/'WhaleBayPost.blend',*(root/'Art'/'WhaleBayPost').glob('*.png')]:
        rel=Path(os.path.relpath(p,f.parent)).as_posix().encode()
        for v in (str(p),p.as_posix(),str(f.parent/p.name),(f.parent/p.name).as_posix()):
            src=v.encode('utf-8')
            if src not in raw:continue
            d=len(src)-len(rel)
            assert d>=2
            alt=(b'.//' if d%2 else b'')+b'./'*((d-3*(d%2))//2)+rel
            assert len(alt)==len(src)
            raw=raw.replace(src,alt)
    assert not re.search(rb'(?i)[a-z]:[\\/]Users[\\/]',raw),f
    f.write_bytes(raw)
