from pathlib import Path
import shutil,hashlib,json,re
root=Path(__file__).resolve().parents[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['BlueWhalePavilionPark','WhaleBayCity']:
 shutil.copyfile(root/'Menu'/(name+'_Icon.png'),root/'Native'/name/(name+'_Icon_020.png'))
m=root/'Installer/native.json'
files=json.loads(m.read_text(encoding='utf8'))
for f in files:
 if f['path'].startswith('ImportedData/'):
  new_h=digest(root/'Native'/f['path'][13:])
  old_h=f.get('after','')
  if old_h and old_h!=new_h and 'previous040' not in f:
   f['previous040']=old_h
  f['after']=new_h
m.write_text(json.dumps(files,indent=2)+'\n',encoding='utf8',newline='\n')
p=m.with_name('Native.ps1')
p.write_text(re.sub("(?<=Digest \\$manifest\\) -ne ')[^']+",digest(m),p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig',newline='\n')
p=root/'payload.sha256'
rows=[r.split('  ')[1] for r in p.read_text(encoding='utf8').splitlines()]
p.write_text(''.join(digest(root/f)+'  '+f+'\n' for f in rows),encoding='utf8',newline='\n')
print('Manifest updated:',len(files),'entries')
