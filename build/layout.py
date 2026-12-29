from pathlib import Path
import json,math,csv,re,copy
root=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(root/'SourceModel'))
from garden_assets import placements,asset_id
from gardens import dress,TREES
native=root/'Native'
network=root/'Network'
guids=json.loads((network/'vanilla.json').read_text(encoding='utf8'))
def table(name,fields,rows):
 with (network/(name+'.csv')).open('w',newline='',encoding='utf8') as f:
  w=csv.writer(f,lineterminator='\n')
  w.writerow(fields.split(','));w.writerows(rows)
def read(name):
 f=next(f for f in (native/name).glob(name+'_*.Prefab') if ' Mesh' not in f.name)
 j=json.loads(f.read_text(encoding='utf8').replace('$fstrref:',''))
 assert j['name']==name
 return f,j,{c['name']:c for c in j['components']['$rcontent']}
def write(f,j):
 # Reassign Odin reference and type IDs in depth-first order after changing list lengths.
 types={};seen={};ids=[]
 def visit(x,scan):
  if isinstance(x,list):
   for t in x:visit(t,scan)
  elif isinstance(x,dict):
   if '$type' in x:
    v=x['$type']
    n=int(str(v).split('|')[0])
    if scan:
     if isinstance(v,str):types[n]=v.split('|')[1]
    else:
     key=types[n]
     if key in seen:x['$type']=seen[key]
     else:
      seen[key]=len(seen);x['$type']=str(seen[key])+'|'+key
     if '$id' in x:x['$id']=len(ids);ids.append(1)
     if '$rlength' in x:x['$rlength']=len(x['$rcontent'])
   for t in x.values():visit(t,scan)
 visit(j,True);visit(j,False)
 s=json.dumps(j,ensure_ascii=False,indent=4)
 f.write_text(re.sub(r'"((?:UnityGUID|CID):[0-9a-f]{32})"',r'$fstrref:"\1"',s),encoding='utf8',newline='\n')
bf,bay,C=read('WhaleBayCity')
pf,park,P=read('BlueWhalePavilionPark')
bay.update(m_LotWidth=50,m_LotDepth=76)
def content(c,key):return c['Object'+key]['m_'+key]['$rcontent']
nets=content(C,'SubNets');objs=content(C,'SubObjects');areas=content(C,'SubAreas')
origNet=copy.deepcopy(nets[0]);origObj=copy.deepcopy(objs[0]);origArea=copy.deepcopy(areas[0])
if 'ObjectSubObjects' not in P:
 obj=copy.deepcopy(C['ObjectSubObjects'])
 obj['$type']='30|Game.Prefabs.ObjectSubObjects, Game'
 obj['m_SubObjects']['$type']='31|Game.Prefabs.ObjectSubObjectInfo[], Game'
 park['components']['$rcontent'].append(obj);P[obj['name']]=obj
pObjs=content(P,'SubObjects')
for item in [nets,objs,areas,pObjs]:item.clear()
lane='Invisible Pedestrian Lane 2'
parkLanes=content(P,'SubLanes')
prototype=copy.deepcopy(parkLanes[0]);parkLanes.clear()
parkNodes={}
def parkPath(*points):
 for a,b in zip(points,points[1:]):
  l=copy.deepcopy(prototype)
  l['m_LanePrefab']='UnityGUID:'+guids[lane]
  l['m_NodeIndex'].update(x=parkNodes.setdefault(a,len(parkNodes)),y=parkNodes.setdefault(b,len(parkNodes)))
  for k,t in enumerate('abcd'):
   l['m_BezierCurve'][t].update(xyz([round((u*(3-k)+v*k)/3,6) for u,v in zip(a,b)]))
  parkLanes.append(l)

def xyz(p):return dict(zip('xyz',p))
def vec(p):return {'$type':15,**xyz(p)}
def obj(name,point,yaw=0,pavilion=False):
 o=copy.deepcopy(origObj)
 o['m_Object']='UnityGUID:'+guids[name]
 o['m_Position']=vec(point)
 # Ground-facing access locations in the stock park and train station follow terrain.
 o['m_ParentMesh']=-1 if name=='Pedestrian Access Location' and point[1]==0 else 0
 o['m_PreserveAge']=name in TREES
 o['m_Age']=.45 if name in TREES else 0
 v=o['m_Rotation']['value']
 v.update(x=0,y=round(math.sin(math.radians(yaw/2)),8),z=0,w=round(math.cos(math.radians(yaw/2)),8))
 if pavilion:
  o['$type']='132|Game.Prefabs.ObjectSubObjectInfo, Game' if not pObjs else 132
  o['m_Position']['$type']=19
  o['m_Rotation']['$type']='24|Unity.Mathematics.quaternion, Unity.Mathematics';v['$type']='25|Unity.Mathematics.float4, Unity.Mathematics'
 (pObjs if pavilion else objs).append(o)
def line(name,start,end,i,j):
 n=copy.deepcopy(origNet)
 n['m_NetPrefab']='UnityGUID:'+guids[name]
 for k,t in enumerate('abcd'):
  n['m_BezierCurve'][t].update(xyz([round((a*(3-k)+b*k)/3,6) for a,b in zip(start,end)]))
 n['m_NodeIndex'].update(x=i,y=j)
 if name=='Invisible Pedestrian Path':
  n['m_ParentMesh'].update(x=-1 if start[1]==0 else 0,y=-1 if end[1]==0 else 0)
 nets.append(n)
def rectangle(name,x0,x1,y,z0,z1):
 a=copy.deepcopy(origArea);a['m_AreaPrefab']='UnityGUID:'+guids[name]
 # Game adds its own closing point. Match the winding of built-in station areas.
 del a['m_NodePositions']['$rcontent'][4:]
 a['m_ParentMeshes'].update({'$plength':4,'$pcontent':[0]*4})
 for p,(x,z) in zip(a['m_NodePositions']['$rcontent'],[(x0,z1),(x0,z0),(x1,z0),(x1,z1)]):
  p.update(x=x,y=y,z=z)
 areas.append(a)
tracks=[];trackNodes=0
# mode, axis, island center, track elevation, platform elevation, start, end
islands=[('rail','EW',-y,12,12.87,-96,96) for y in (202,228,254,280)]
islands+=[('tram','EW',62,0,.33,-56,56)]
islands+=[('metro','EW',z,-12,-11.13,-156,-28) for z in (194,258)]
islands+=[('metro','NS',x,-24,-23.13,152,296) for x in (-90,-132)]
for k,(mode,axis,center,h,deck,lo,hi) in enumerate(islands):
 ns=axis=='NS'
 def coord(side,along,y):return (side,y,along) if ns else (along,y,side)
 rect=(center-4.5,center+4.5,deck,lo,hi) if ns else (lo,hi,deck,center-4.5,center+4.5)
 rectangle('Hangaround Area',*rect)
 for side in (-1,1):
  lateral=center-side*6
  end=304 if ns else 200
  a=coord(lateral,-end,h);b=coord(lateral,end,h)
  if mode=='tram' and side==1:a,b=b,a
  mid=(lo+hi)/2
  tracks.append((str(k+1)+('a' if side<0 else 'b'),mode,axis,*a,*b,*coord(lateral,lo,h),*coord(lateral,hi,h),*coord(lateral,mid,h),hi-lo))
  name,stop={'rail':('Twoway Train Track','Integrated Passenger Train Stop'),'metro':('Twoway Subway Track','Integrated Subway Stop - Middle'),'tram':('Oneway Tram Track','Integrated Tram Stop')}[mode]
  # Keep through tracks continuous and avoid putting a joint under a stop.
  cuts={'rail':[-96,96],'tram':[-64,64],'metro':[-150,0,144] if ns else [-168,-16,96]}[mode]
  if a>b:cuts.reverse()
  run=[a,*[coord(lateral,c,h) for c in cuts],b]
  for start,finish in zip(run,run[1:]):
   line(name,start,finish,trackNodes,trackNodes+1)
   trackNodes+=1
  trackNodes+=1
  t=lateral+side*(2.5 if mode=='rail' else 1.5)
  yaw=(90 if side<0 else -90) if ns else (0 if side<0 else 180)
  obj(stop,coord(t,mid,h+(1 if mode=='metro' else 0 if mode=='tram' else -.2)),yaw)
  obj('Pedestrian Spawn Location',coord(center-side*2.9,mid+side*1.8,deck),yaw)
table('tracks','ID,mode,axis,x0,y0,z0,x1,y1,z1,stopStartX,stopStartY,stopStartZ,stopEndX,stopEndY,stopEndZ,stopX,stopY,stopZ,length_m',tracks)
trackEdges=len(nets)
nodes={};links=[];access=set()
def chain(kind,*points):
 for point in points:
  nodes.setdefault(point,len(nodes))
 for a,b in zip(points,points[1:]):
  assert math.hypot(a[0]-b[0],a[2]-b[2])>=1.99*abs(a[1]-b[1]) and a!=b
  line('Invisible Pedestrian Path',a,b,trackNodes+nodes[a],trackNodes+nodes[b])
  links.append((nodes[a],nodes[b],kind))
def ground(x,z):return (x,.18,z)
chain('walk',(0,0,304),ground(0,260),ground(0,180))
obj('Pedestrian Access Location',(0,0,303.5),180)
for s in (-1,1):
 x=s*54
 chain('walk',ground(0,180),ground(24*s,173),ground(35*s,160),ground(x,160),ground(x,152))
 chain('walk',ground(35*s,160),ground(35*s,128),ground(24*s,117),ground(7*s,112))
 chain('stairs',ground(7*s,112),(7*s,2.65,106),(0,2.65,104))
 chain('escalator',ground(x,152),(x,23,106))
 chain('skywalk',*((x,23,z) for z in (106,62,34,-16,-28,-103,-178,-202,-228,-254,-280)))
 chain('skywalk',(x,23,106),(s*66,23,106))
 chain('skywalk',(x,23,34),(s*66,23,34))
 chain('skywalk',(x,23,-28),(62*s,23,-28))
 # The stair landings at each transfer tower lead into the upper palace galleries.
 chain('stairs',(s*66,23,106),(s*63,43.7,62),(s*66,64.57,106))
 chain('skywalk',(s*66,64.57,106),(s*121,64.57,106),(s*121,65.21,34),(s*66,64.57,34),(0,65.21,34))
 chain('skywalk',(s*66,64.57,106),(0,63.39,106))
 chain('skywalk',(s*66,64.57,34),(s*66,64.57,106))
 # Rear palace stairs, in the same order as the four flights in station.py.
 chain('stairs',(s*66,64.57,34),(s*45,63.42,0),(s*45,63.42,-6),(s*42,63.42,-6),
       (s*1.5,43.21,-6),(s*1.5,43.21,-16),(s*42,23,-16),(s*45,23,-16))
 chain('skywalk',(s*45,23,-16),(s*54,23,-16))
 chain('stairs',(s*45,23,-16),(s*45,23,-6),(s*42,23,-6),(s*18,11.635,-6),
       (s*18,11.635,-16),(s*42,.27,-16),(s*45,.27,-16),(s*45,.27,-22),(s*42,.27,-28))
 chain('escalator',(62*s,23,-28),(62*s,.24,-74))
 chain('walk',(62*s,.24,-74),(62*s,.27,-103))
 for y in (202,228,254,280):
  chain('skywalk',(x,23,-y),(49.5*s,23,-y))
  chain('escalator',(49.5*s,23,-y),(28*s,12.87,-y))
  chain('platform',(28*s,12.87,-y),(0,12.87,-y))
  access.add((28*s,12.87,-y))
 chain('skywalk',(x,23,62),(49.5*s,23,62))
 chain('escalator',(49.5*s,23,62),(s*4,.33,62))
 access.add((s*4,.33,62))
 chain('walk',(121*s,.27,-28),(121*s,.27,0),(121*s,.27,26))
 chain('walk',ground(x,160),ground(s*70,160),ground(s*82,160),ground(s*94,160),ground(s*121,160),ground(s*121,119))
 chain('walk',(156*s,.27,-28),(156*s,.27,-103),(156*s,.27,-178))
 for z in [-28,-103,-178]:
  row=[0,62,102,156] if z!=-28 else [0,42,62,102,121,156]
  chain('walk',*((u*s,.27,z) for u in row))
 for z in [-66,-140]:
  cx=102*s
  top=(cx,.43,z+10);bottom=(cx,.43,z-10)
  chain('walk',(cx,.27,-28 if z==-66 else -103),top)
  chain('walk',bottom,(cx,.27,-103 if z==-66 else -178))
  for k in (-1,1):
   u=cx+k*11
   chain('walk',top,(u,.43,z+10),(u,.43,z),(u,.43,z-10),bottom)
chain('skywalk',(0,63.39,106),(0,65.21,34))
chain('walk',(0,.27,-28),(0,.27,-103),(0,.27,-178))
chain('platform',(-4,.33,62),(4,.33,62))
for x in (70,82,94):
 chain('crossing',ground(x,160),ground(x,172),(x-1,.39,203),(x-1,.39,243))
chain('walk',ground(-94,160),ground(-90,194))
chain('walk',ground(-121,160),ground(-132,194))
for x in [-90,-132]:
 chain('walk',ground(x,194),ground(x,258))
 for z in [194,258]:
  chain('stairs',ground(x,z),(x+24,-11.13,z),(x,-23.13,z-16))
  access.update([(x+24,-11.13,z),(x,-23.13,z-16)])
 chain('platform',(x,-23.13,178),(x,-23.13,242))
for z in [194,258]:chain('platform',(-108,-11.13,z),(-66,-11.13,z))
degree=[0]*len(nodes)
for i,j,_ in links:degree[i]+=1;degree[j]+=1
for p,i in nodes.items():
 if degree[i]==1 and i:access.add(p)
for p in sorted(access):obj('Pedestrian Access Location',p)
def ident(i):return 'South' if i==0 else 'N'+str(i)
table('walking_nodes','ID,x,y,z',[(ident(i),*p) for p,i in nodes.items()])
table('walking_links','from,to,type',[(ident(i),ident(j),k) for i,j,k in links])
# No blanket Walking Area across the sculpture pool, tram or flower gardens.
# Like the native frontage, the street-facing side sits at grade and is
# terrain-relative. The pavilion strip fits between its two whale pools.
rectangle('Walking Area',-4,4,0,181,304)
areas[-1]['m_ParentMeshes']['$pcontent']=[-1]*4
front=copy.deepcopy(C['ObjectSubAreas'])
front['$type']='50|Game.Prefabs.ObjectSubAreas, Game'
group=front['m_SubAreas']
group['$type']='51|Game.Prefabs.ObjectSubAreaInfo[], Game'
strip=group['$rcontent'][-1]
group['$rcontent']=[strip]
strip['$type']='52|Game.Prefabs.ObjectSubAreaInfo, Game'
strip['m_NodePositions']['$type']='53|Unity.Mathematics.float3[], Unity.Mathematics'
strip['m_ParentMeshes']['$type']='54|System.Int32[], mscorlib'
for q,(x,z) in zip(strip['m_NodePositions']['$rcontent'],[(-2.6,32),(-2.6,9.2),(2.6,9.2),(2.6,32)]):
 q.update({'$type':19,'x':x,'z':z})
components=park['components']['$rcontent']
components[:]=[c for c in components if c['name']!='ObjectSubAreas']+[front]
def patio(x,z,y,park=False):
 def put(n,dx,dz,a=0):obj(n,(x+dx,y,z+dz),a,park)
 put('TableCommercial01',0,0)
 put('ChairCommercial01',-1.23,0,90);put('ChairCommercial01',1.23,0,-90)
 put('Parasol01',0,-1.34)
def loungers(x,z,y,park=False):
 for s in (-1,1):obj('DeckChair01',(x+s*1.23,y,z),s*9,park)
 obj('Parasol01',(x,y,z-1.52),0,park)
# A continuous perimeter walk, two pool-side branches and the front door.
def pp(x,z):return (x,.08,z)
parkPath((0,0,32),pp(0,12.7),pp(0,9.2))
obj('Pedestrian Access Location',(0,0,31.5),180,True)
obj('Pedestrian Spawn Location',pp(0,9.2),0,True)
for s in (-1,1):
 parkPath(pp(0,12.7),pp(s*26,12.7),pp(s*22,4.65),pp(s*22,-9),
          pp(s*22,-22.7),pp(s*14,-22.7),pp(s*6.2,-22.7),pp(0,-22.7))
 parkPath(pp(s*26,12.7),pp(s*28,18.6))
 obj('Pedestrian Access Location',pp(s*28,18.6),0,True)
 obj('Kiosk01',(s*25,.07,-9),-90*s,True)
 patio(s*25,4.65,.07,True);patio(s*14,-25.67,.07,True)
 loungers(s*25,-23.77,.07,True);loungers(s*27.6,21.62,.07,True)
 obj('GardenBench03',(s*6.2,.07,-25.7),0,True)
 for z in (207,232,257,282):loungers(s*26,z,.14)
 obj('Kiosk01',(s*26,.14,186),-90*s)
 for x in [18,30]:patio(s*x,191,.14)
 for z in [-49,-84,-121,-156]:
  for x in (21,35):obj('Flowerbed02',(s*x,.41,z))
 for z in [-59,-85,-122,-150]:
  loungers(s*147,z,.14)
  patio(s*45,z,.14)
 for z in [-94,-112]:obj('Kiosk01',(s*81,.14,z),0 if z<-100 else 180)
 for x in (15,32,70,88,117,134):
  for z in [-35,-171]:obj('GardenBench03',(s*x,.14,z),0 if z<-100 else 180)
# Actual game sub-areas, kept disjoint so their rendering order is immaterial.
for x in (-102,102):
 for z in (-66,-140):
  def tile(type,a,b,c,d):rectangle(type+' Surface 01',x+a,x+b,.42,z+c,z+d)
  tile('Grass',-9,9,-8,8)
  for k in (-1,1):
   def span(a,b):return sorted((a*k,b*k))
   tile('Grass',*span(13,35),-25,25)
   tile('Pavement',*span(9,13),-8,8)
   tile('Pavement',-13,13,*span(8,12))
   tile('Pavement',-2,2,*span(12,25))
   for l in (-1,1):
    tile('Grass',*span(2,13),*sorted((12*l,25*l)))
  dress(obj,x,z)
for s in (-1,1):
 for z in (191,210,229,248,267,286):
  obj('SycamoreMaple01',(s*35,.14,z),z*9%360)
  for k in (-1,1):
   obj('Flowerbed01',(s*35,.14,z+5*k),90)
   obj('FlowerBushCity02',(s*38,.14,z+4*k),s*k*50)
 for z in (202,224,245,272,291):
  obj('Flowerbed02',(s*18.9,.14,z),90)
# Flower baskets outside the roof line. Rock and plant assets are native.
for side in (-1,1):
 for x,z in [(side*165,-v) for v in (38,54,70,86,118,134,150,166)]+[(side*v,-19) for v in (74,96,138,154)]+[(side*v,-185) for v in (20,39,75,94,114,134,154)]:
  obj('FlowerBushCity02',(x,.98,z))
  obj('FlowerBushCity03',(x+1,.91,z+.35))
  obj('GreenBushCity01',(x-1,.91,z-.25))
  obj('Rock04',(x+1.8,.14,z-1.45),42)
  obj('Rock01',(x-1.65,.14,z+1.6),114)
# Keep the four approach axes and the octagonal centre clear.
for i,(x,z,t) in enumerate([(-90,258,'CherryBlossom01'),(-132,258,'Cypress01'),(-90,194,'BirchTree01'),(-132,194,'AppleTree01')]):
 s=1 if x==-90 else -1
 v=1 if z==258 else -1
 for dx in [-11,11]:
  obj(t,(x+dx,.62,z+(24 if v>0 else -15)),33*(dx+11))
 for dx in [-8,8]:
  obj('Flowerbed01',(x+dx,.62,z+(24 if v>0 else -15)))
 for dz in [-15,-6,7,15]:
  obj(t,(x+16*s,.15,z+dz),dz*19)
 for dz in [-11,0,11]:
  obj('Flowerbed02',(x+13*s,.15,z+dz),90)
  obj('FlowerBushCity02',(x+16*s,.15,z+dz),30*i)
 for dx in [10,14,18]:
  obj('FlowerBushCity03',(x-dx*s,.15,z+v*8),i*57)
# Share one RenderPrefab per upstream FBX. Keep the original shell at index 0.
meshes=bay['m_Meshes']['$rcontent']
del meshes[1:]
for tag,x,y,z,angle in placements():
 m=copy.deepcopy(meshes[0]);m['m_Mesh']='CID:'+asset_id('WhaleBayCity'+tag+' Mesh.Prefab')
 m['m_Position']=vec((x,y,z))
 m['m_Rotation']['value'].update(y=round(math.sin(math.radians(angle/2)),8),w=round(math.cos(math.radians(angle/2)),8))
 meshes.append(m)

write(bf,bay);write(pf,park)
print(len(nodes),'nodes',len(links),'links',len(objs),'station objects',len(pObjs),'pavilion objects')

# Maintain the optional editor importer and the prebuilt assets from one layout.
lookup={'UnityGUID:'+v:k for k,v in guids.items()}
def vector(p):return 'new float3('+','.join(str(p[k])+'f' for k in 'xyz')+')'
cs=['// Generated by build/layout.py. Local coordinates are in metres.',
    'using Unity.Mathematics;','using Game.Prefabs;','namespace Dafeiyu.Pavilion','{',
    '    public sealed partial class PavilionSystem','    {']
def method(name,rows):
 cs.append('        private void '+name+'()\n        {')
 cs.extend('            '+r+';' for r in rows)
 cs.append('        }')
def placement(o):
 q=o['m_Rotation']['value']
 yaw=round(2*math.degrees(math.atan2(q['y'],q['w'])),4)
 return f'Place("{lookup[o["m_Object"]]}", {vector(o["m_Position"])}, {yaw}f, {o["m_Age"]}f)'
cs.append(f'        private const int PavilionCount = {len(parkLanes)};')
cs.append('        private ObjectSubLaneInfo[] PavilionPaths() => new ObjectSubLaneInfo[] {')
for l in parkLanes:
 i=l['m_NodeIndex'];b=l['m_BezierCurve']
 cs.append(f'            Line({i["x"]},{i["y"]},{vector(b["a"])},{vector(b["d"])}),')
cs.append('        };')
method('PavilionDetails',map(placement,pObjs))
method('StationDetails',map(placement,objs))
cs.extend([f'        private const int TrackEdges = {trackEdges};',f'        private const int TrackNodes = {trackNodes};'])
method('TrackLayout',[f'Track("{lookup[n["m_NetPrefab"]]}", {vector(n["m_BezierCurve"]["a"])}, {vector(n["m_BezierCurve"]["d"])}, {n["m_NodeIndex"]["x"]}, {n["m_NodeIndex"]["y"]})' for n in nets[:trackEdges]])
method('PavilionFront',["Area(\"Walking Area\", "+', '.join(map(vector,strip['m_NodePositions']['$rcontent']))+')'])
method('PlatformLayout',[f'Area("{lookup[a["m_AreaPrefab"]]}", '+', '.join(map(vector,a['m_NodePositions']['$rcontent'][:4]))+')' for a in areas])
cs.extend(['    }','}'])
(root/'source/StationData.cs').write_text('\n'.join(cs)+'\n',encoding='utf8',newline='\n')
