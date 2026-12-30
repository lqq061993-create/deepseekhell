from pathlib import Path
import shutil,hashlib,json,re
root=Path(__file__).resolve().parents[1]
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
for name in ['BlueWhalePavilionPark','BlueWhalePavilionParkHD','WhaleBayCity','WhaleBayCityHD','DroolingDragonStatue','DroolingDragonStatueHD']:
 shutil.copyfile(root/'Menu'/(name+'_Icon.png'),root/'Native'/name/(name+'_Icon_020.png'))
m=root/'Installer/native.json'
from_050=digest(m)=='1151d6dde94214052ca143bc8f743a7db8d4a082777a87ba1999f304f0b0c8b5'
from_060=digest(m)=='54a0f4df1bf7277c0125b0ef050231c3c034481a7abdfceda619c4221b4143b0'
from_062=digest(m)=='504bd18e21b0171b6053d94ddcc474a0839aeabd4fcb24796e7ea61dcc44c748'
from_063=digest(m)=='78bc5f62294d5f02937f7647b1665c67611534dd9d538113f4f5f19fdb31e50a'
from_064=digest(m)=='5e610efd72a06c521230aa4a22b4befeda7607ee6f58e5c71319753f9248676d'
from_070=digest(m)=='45dd4ec82b410a8dc015961da34aa8080465b19513705fb823694785a1a7f3d1'
from_080=digest(m)=='983b8ec9d1d4ca7cb95ec35a3d090a988f40a87da0cefa695738397170dd942c'
from_090=digest(m)=='c6b44d5b5206bca3492a85bd0bea019b5ad73751c26a60ae279c2900b62e0fcf'
files=json.loads(m.read_text(encoding='utf8'))
existing_paths={f['path'] for f in files}
for f in files:
 if f['path'].startswith('ImportedData/'):
  new_h=digest(root/'Native'/f['path'][13:])
  old_h=f.get('after','')
  if from_050 and old_h and old_h!=new_h:
   f['previous050']=old_h
  if from_060 and old_h and old_h!=new_h:
   f['previous060']=old_h
  if from_062 and old_h and old_h!=new_h:
   f['previous062']=old_h
  if from_063 and old_h and old_h!=new_h:
   f['previous063']=old_h
  if from_064 and old_h and old_h!=new_h:
   f['previous064']=old_h
  if from_070 and old_h and old_h!=new_h:
   f['previous070']=old_h
  if from_080 and old_h and old_h!=new_h:
   f['previous080']=old_h
  if from_090 and old_h and old_h!=new_h:
   f['previous090']=old_h
  f['after']=new_h
for nf in sorted((root/'Native').rglob('*')):
 if not nf.is_file(): continue
 rel='ImportedData/'+nf.relative_to(root/'Native').as_posix()
 if rel not in existing_paths:
  files.append({'path':rel,'before':'','after':digest(nf)})
  existing_paths.add(rel)
m.write_text(json.dumps(files,indent=2)+'\n',encoding='utf8',newline='\n')
p=m.with_name('Native.ps1')
p.write_text(re.sub("(?<=Digest \\$manifest\\) -ne ')[^']+",digest(m),p.read_text(encoding='utf-8-sig')),encoding='utf-8-sig',newline='\n')
p=root/'payload.sha256'
rows=[r.split('  ')[1] for r in p.read_text(encoding='utf8').splitlines()]
row_set=set(rows)
for nf in sorted((root/'Art/DroolingDragonStatue').glob('*')):
 rel='Art/DroolingDragonStatue/'+nf.name
 if rel not in row_set:
  rows.append(rel);row_set.add(rel)
for hd_b in ('BlueWhalePavilionParkHD', 'WhaleBayCityHD', 'DroolingDragonStatueHD'):
 for nf in sorted((root/'Art'/hd_b).glob('*.fbx')):
  rel=f'Art/{hd_b}/{nf.name}'
  if rel not in row_set:
   rows.append(rel);row_set.add(rel)
 for extra in (f'Menu/{hd_b}_Icon.png',):
  if extra not in row_set:
   rows.append(extra);row_set.add(extra)
for extra in ('Menu/DroolingDragonStatue_Icon.png', 'source/DragonData.cs'):
 if extra not in row_set:
  rows.append(extra);row_set.add(extra)
p.write_text(''.join(digest(root/f)+'  '+f+'\n' for f in rows),encoding='utf8',newline='\n')
print('Manifest updated:',len(files),'entries; payload:',len(rows),'rows')
