from pathlib import Path
import zipfile,hashlib
root=Path(__file__).resolve().parents[2]
out=root/'Package'
out.mkdir(exist_ok=True)
f=out/'WhaleBayPost-Windows.zip'
files=[*root.glob('*.cmd'),root/'README.md',*sorted((root/'Installer').glob('*'))]
for d in ['Native','Docs']:
    files.extend(p for p in sorted((root/d).rglob('*')) if p.is_file())
with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
    for p in files:
        item=zipfile.ZipInfo('WhaleBayPost/'+p.relative_to(root).as_posix(),(2026,12,31,0,0,0))
        item.compress_type=zipfile.ZIP_DEFLATED
        data=p.read_bytes()
        if p.suffix=='.md':data=data.replace(b'\r\n',b'\n')
        if p.name=='README.md':
            data=b'\n'.join(l for l in data.split(b'\n') if b'Package/WhaleBayPost-Windows.zip' not in l)
        z.writestr(item,data)
with zipfile.ZipFile(f) as z:
    assert z.testzip() is None
    assert sum('/Native/' in t for t in z.namelist())==56
digest=hashlib.sha256(f.read_bytes()).hexdigest()
(out/(f.name+'.sha256')).write_text(digest+'  '+f.name+'\n',encoding='ascii',newline='\n')
print(f.name, f.stat().st_size, digest)
