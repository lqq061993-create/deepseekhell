from pathlib import Path
import shutil,hashlib,json,re
root=Path(__file__).resolve().parents[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['BlueWhalePavilionPark','WhaleBayCity']:
 shutil.copyfile(root/'Menu'/(name+'_Icon.png'),root/'Native'/name/(name+'_Icon_020.png'))
m=root/'Installer/native.json'
# Only the shipped v0.5.0 manifest can supply previous050. Rebuilding a
# development binary must not authorize its hashes as an upgrade source.
from_050=digest(m)=='1151d6dde94214052ca143bc8f743a7db8d4a082777a87ba1999f304f0b0c8b5'
files=json.loads(m.read_text(encoding='utf8'))
for f in files:
 if f['path'].startswith('ImportedData/'):
  new_h=digest(root/'Native'/f['path'][13:])
  old_h=f.get('after','')
  if from_050 and old_h and old_h!=new_h:
   f['previous050']=old_h
  f['after']=new_h
m.write_text(json.dumps(files,indent=2)+'\n',encoding='utf8',newline='\n')
p=m.with_name('Native.ps1')
p.write_text(re.sub("(?<=Digest \\$manifest\\) -ne ')[^']+",digest(m),p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig',newline='\n')
p=root/'payload.sha256'
rows=[r.split('  ')[1] for r in p.read_text(encoding='utf8').splitlines()]
p.write_text(''.join(digest(root/f)+'  '+f+'\n' for f in rows),encoding='utf8',newline='\n')
print('Manifest updated:',len(files),'entries')
