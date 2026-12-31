"""Merge the two numbered Blender files. Python 3.9+, no third-party dependencies."""
from pathlib import Path
import hashlib,json

def verified_bytes(directory,name,digest):
    source=directory.parent/name
    if source.exists():
        if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:
            raise FileExistsError(f'{name} 已存在且内容不同。请先另存本地修改。')
        return None
    volumes=sorted(directory.glob(name+'.[0-9][0-9][0-9]'))
    if not volumes or [p.name for p in volumes]!=[f'{name}.{j+1:03d}' for j in range(len(volumes))]:
        raise ValueError(f'{name} 缺少分卷。')
    data=b''.join(v.read_bytes() for v in volumes)
    if hashlib.sha256(data).hexdigest()!=digest:
        raise ValueError(f'{name} 分卷不完整或内容与校验值不符。')
    return data

def restore(directory):
    info=json.loads((directory.parents[1]/'Docs'/'Starlight'/'geometry.json').read_text(encoding='utf-8'))
    jobs={}
    for key in ['StarlightChibi','StarlightMuse']:
        name=key+'_Master.blend'
        jobs[name]=verified_bytes(directory,name,info[key]['master']['sha256'])
    for name,content in jobs.items():
        if content is not None:
            with (directory.parent/name).open('xb') as stream:
                stream.write(content)
        print('OK',name)
if __name__=='__main__':restore(Path(__file__).resolve().parent)
