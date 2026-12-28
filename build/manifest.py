from pathlib import Path
import shutil,hashlib,json,re
root=Path(__file__).resolve().parents[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['BlueWhalePavilionPark','WhaleBayCity']:
 shutil.copyfile(root/'Menu'/(name+'_Icon.png'),root/'Native'/name/(name+'_Icon_020.png'))
m=root/'Installer/native.json'
files=json.loads(m.read_text())
for f in files:
 if f['path'].startswith('ImportedData/'):
  f['after']=digest(root/'Native'/f['path'][13:])
m.write_text(json.dumps(files,indent=2)+'\n',newline='\n')
p=m.with_name('Native.ps1')
p.write_text(re.sub("(?<=Digest \\$manifest\\) -ne ')[^']+",digest(m),p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig',newline='\n')
p=root/'payload.sha256'
rows=[r.split('  ')[1] for r in p.read_text().splitlines()]
p.write_text(''.join(digest(root/f)+'  '+f+'\n' for f in rows),newline='\n')
