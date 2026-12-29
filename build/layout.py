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
 obj_comp=copy.deepcopy(C['ObjectSubObjects'])
 obj_comp['$type']='30|Game.Prefabs.ObjectSubObjects, Game'
 obj_comp['m_SubObjects']['$type']='31|Game.Prefabs.ObjectSubObjectInfo[], Game'
 park['components']['$rcontent'].append(obj_comp);P[obj_comp['name']]=obj_comp
pObjs=content(P,'SubObjects')
for item in [nets,objs,areas,pObjs]:item.clear()
lane='Invisible Pedestrian Lane 2'
parkLanes=content(P,'SubLanes')
prototype=copy.deepcopy(parkLanes[0]);parkLanes.clear()
parkNodes={}
def xyz(p):return dict(zip('xyz',p))
def vec(p):return {'$type':15,**xyz(p)}
def parkPath(*points):
 for a,b in zip(points,points[1:]):
  l=copy.deepcopy(prototype)
  l['m_LanePrefab']='UnityGUID:'+guids[lane]
  l['m_NodeIndex'].update(x=parkNodes.setdefault(a,len(parkNodes)),y=parkNodes.setdefault(b,len(parkNodes)))
  l['m_ParentMesh'].update(x=-1,y=-1)
  for k,t in enumerate('abcd'):
   l['m_BezierCurve'][t].update(xyz([round((u*(3-k)+v*k)/3,6) for u,v in zip(a,b)]))
  parkLanes.append(l)

def obj(name,point,yaw=0,pavilion=False):
 o=copy.deepcopy(origObj)
 o['m_Object']='UnityGUID:'+guids[name]
 o['m_Position']=vec(point)
 # Ground-facing street access locations follow terrain (-1); deck/platform objects attach to mesh 0.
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
 else:
  n['m_ParentMesh'].update(x=0,y=0)
 nets.append(n)

def rectangle(name,x0,x1,y,z0,z1,parent=0):
 a=copy.deepcopy(origArea);a['m_AreaPrefab']='UnityGUID:'+guids[name]
 # Game adds its own closing point. Match the winding of built-in station areas.
 del a['m_NodePositions']['$rcontent'][4:]
 a['m_ParentMeshes'].update({'$plength':4,'$pcontent':[parent]*4})
 for p,(x,z) in zip(a['m_NodePositions']['$rcontent'],[(x0,z1),(x0,z0),(x1,z0),(x1,z1)]):
  p.update(x=x,y=y,z=z)
 areas.append(a)

# ---- 1. Horizontally staggered alternating L2 (+12m) & L3 (+24m) rail + L1 tram + B1/B2 metro ----
tracks=[];trackNodes=0
# mode, axis, island center, track elevation, platform elevation, start, end
# Alternating South->North: L2 (z=-208), L3 (z=-232), L2 (z=-256), L3 (z=-280)
islands=[('rail','EW',-y,12,12.87,-96,96) for y in (208,256)]
islands+=[('rail','EW',-y,24,24.87,-96,96) for y in (232,280)]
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

# ---- 2. L2 (+12m) Elevated Highway + L1 (0m) Bus Transitway connected via Left (West, Game X=+184) Road to Left Bus Terminal ----
roads=[]
road_nodes={}
def road_chain(lvl_tag,prefab,axis,*pts):
 global trackNodes
 for p in pts:
  if p not in road_nodes:
   road_nodes[p]=trackNodes
   trackNodes+=1
 for a,b in zip(pts,pts[1:]):
  line(prefab,a,b,road_nodes[a],road_nodes[b])
 roads.append((lvl_tag,prefab,axis,*pts[0],*pts[-1]))

# 2a. L2 (+12m) Elevated Bidirectional Highway at z=-188
road_chain('L2','Small Road','EW',(-200,12,-188),(-96,12,-188),(96,12,-188),(200,12,-188))
rectangle('Hangaround Area',-140,140,12.14,-179.5,-176.5)

# 2b. L1 (0m) Ground Bus Transitway at z=-188 (Double Public Transport Lane) + 2 integrated bus stops
road_chain('L1_EW','Double Public Transport Lane','EW',(-200,0,-188),(-96,0,-188),(40,0,-188),(184,0,-188),(200,0,-188))
rectangle('Hangaround Area',-140,140,.27,-181.0,-176.0)
for bx in (-20,20):
 obj('Integrated Bus Stop',(bx,0,-184.5),180)
 obj('Pedestrian Spawn Location',(bx,.27,-179.5),180)

# 2c. West/Left-side Bus Connector (Game X=+184) branching south from (184,0,-188), dipping to y=-7.5m under tram (z=62), into Left Bus Terminal!
road_chain('L1_WEST','Double Public Transport Lane','NS',
 (184,0,-188),(184,0,-96),(184,0,4),(184,-7.5,44),(184,-7.5,80),(184,0,120),(184,0,168))
road_chain('L1_FEED','Double Public Transport Lane','EW',
 (184,0,168),(100,0,168),(88,0,168),(76,0,168),(64,0,168))
for idx,bx in enumerate((100,88,76,64)):
 road_chain(f'L1_BAY{idx+1}','Double Public Transport Lane','NS',(bx,0,168),(bx,0,236),(bx,0,304))

# 2d. Three Left-side Bus Terminal waiting islands (Game X = +94, +82, +70) with Integrated Bus Stops & Hangaround Areas!
for ix in (94,82,70):
 rectangle('Hangaround Area',ix-2.0,ix+2.0,.39,180,276)
 obj('Integrated Bus Stop',(ix-2.5,0,224),-90)
 obj('Pedestrian Spawn Location',(ix,.39,226),-90)

table('roads','level,prefab,axis,x0,y0,z0,x1,y1,z1',roads)
trackEdges=len(nets)

# ---- 3. 100% Connected Pedestrian Graph (ALL slopes <= 25%: horiz >= 4.0 * |dy|) ----
nodes={};links=[];seen_edges=set();access=set()
def chain(kind,*points):
 for point in points:
  nodes.setdefault(point,len(nodes))
 for a,b in zip(points,points[1:]):
  assert a!=b,('zero edge',a)
  horiz=math.hypot(a[0]-b[0],a[2]-b[2])
  dy=abs(a[1]-b[1])
  assert horiz>=4.0*dy-1e-6,('slope > 25%',kind,a,b,round(dy/max(horiz,1e-9),3))
  u,v=nodes[a],nodes[b]
  edge=(min(u,v),max(u,v))
  if edge in seen_edges:continue
  seen_edges.add(edge)
  line('Invisible Pedestrian Path',a,b,trackNodes+u,trackNodes+v)
  links.append((u,v,kind))

def ground(x,z):return (x,.18,z)
# Street frontage at grade (y=0, terrain-relative) -> forecourt entry -> main hall & transfer wings.
chain('walk',(0,0,304),(0,0,260),(0,0,180))
obj('Pedestrian Access Location',(0,0,303.5),180)
for s in (-1,1):
 x=s*60
 chain('walk',(0,0,180),ground(24*s,173),ground(35*s,160),ground(x,160),ground(x,152))
 chain('walk',ground(35*s,160),ground(35*s,128),ground(24*s,117),ground(7*s,112))
 # Gentle stairs into the central palace hall (slope <= 17%)
 chain('stairs',ground(7*s,112),(14*s,1.42,108),(7*s,2.65,106),(0,2.65,104))
 # Gentle switchback ramp from ground (0.18m) up to 23m main skywalk in open canyon X=+-60 (all legs <= 24.8%)
 chain('escalator',ground(x,152),(x,11.59,106),(s*66,11.59,106),(s*66,17.30,130),(x,17.30,130),(x,23,106))
 # Main skywalk at 23m (X=+-60), gentle 22.5% crystal ramp up to 32m Dedicated L3 Concourse (X=+-60, z=-174..-280)
 chain('skywalk',*((x,23,z) for z in (106,62,34,-16,-28,-103,-134)))
 chain('skywalk',(x,23,-134),(x,32,-174),(x,32,-232),(x,32,-280))
 chain('skywalk',(x,23,106),(s*66,23,106))
 chain('skywalk',(x,23,34),(s*66,23,34))
 chain('skywalk',(x,23,-28),(66.8*s,23,-28))
 # Gentle 3-flight switchback from 23m transfer tower up to 64.57m upper palace galleries (slope 19.2%)
 chain('stairs',(s*66,23,106),(s*63,36.86,34),(s*66,50.71,106),(s*66,64.57,34))
 chain('skywalk',(s*66,64.57,34),(s*66,64.57,106),(s*121,64.57,106),(s*121,65.21,34),(s*66,64.57,34),(0,65.21,34))
 chain('skywalk',(s*66,64.57,106),(0,63.39,106))
 # Rear palace staircase down from 64.57m -> 23m -> 0.27m (all flights <= 23.7%, preserving key landings)
 chain('stairs',(s*66,64.57,34),(s*45,63.42,0),(s*45,63.42,-6),(s*42,63.42,-6),
       (s*1.5,54.0,-6),(s*1.5,52.0,-16),(s*42,42.6,-16),(s*42,40.6,-6),
       (s*1.5,31.2,-6),(s*1.5,29.2,-16),(s*42,23,-16),(s*45,23,-16))
 chain('skywalk',(s*45,23,-16),(s*54,23,-16),(x,23,-16))
 chain('stairs',(s*45,23,-16),(s*45,23,-6),(s*42,23,-6),(s*12,16.2,-6),
       (s*12,14.0,-16),(s*42,7.2,-16),(s*42,5.0,-26),(s*22,.27,-26),(s*42,.27,-28))
 # Gentle descent from 23m skywalk at X=+-66.8 into garden promenade (slope 23.7%)
 chain('escalator',(66.8*s,23,-28),(66.8*s,.27,-124))
 chain('walk',(66.8*s,.27,-124),(62*s,.27,-124),(62*s,.27,-103))

 # Dedicated L3 Concourse (X=+-60, y=32) -> Staggered L3 Rail Platforms (z=-232, -280, y=24.87; slope 22.3%)
 for rz in (-232,-280):
  chain('skywalk',(x,32,rz),(56*s,32,rz))
  chain('escalator',(56*s,32,rz),(24*s,24.87,rz))
  chain('platform',(24*s,24.87,rz),(0,24.87,rz))
  access.add((24*s,24.87,rz))

 # Dedicated L2 Concourse (X=+-38, y=17.6): gentle access from Moon Garden (slope 24.4%) -> Staggered L2 Rail Platforms (z=-208, -256, y=12.87; slope 21.0%)
 chain('escalator',(38*s,.27,-103),(38*s,17.6,-174))
 chain('skywalk',(38*s,17.6,-174),(38*s,17.6,-178),(38*s,17.6,-208),(38*s,17.6,-256))
 for rz in (-208,-256):
  chain('skywalk',(38*s,17.6,rz),(34.5*s,17.6,rz))
  chain('escalator',(34.5*s,17.6,rz),(12*s,12.87,rz))
  chain('platform',(12*s,12.87,rz),(0,12.87,rz))
  access.add((12*s,12.87,rz))

 # L2 (+12.14m) Elevated Highway drop-off concourse connected to Dedicated L2 Concourse & Ground (slopes 21.0% & 22.8%)
 chain('escalator',(38*s,17.6,-178),(64*s,12.14,-178))
 chain('walk',(64*s,12.14,-178),(0,12.14,-178))
 chain('walk',(64*s,12.14,-178),(130*s,12.14,-178))
 chain('escalator',(130*s,12.14,-178),(78*s,.27,-178))
 access.add((64*s,12.14,-178))

 # L1 (0.27m) Bus Transitway concourse access along z=-178
 access.add((20*s,.27,-178))

 # Gentle 2-leg switchback from 23m skywalk down to L1 tram platform (z=62, y=0.33, slope <= 24.4%)
 chain('skywalk',(x,23,62),(55.5*s,23,62))
 chain('escalator',(55.5*s,23,62),(s*4,11.6,64),(s*4,10.6,59.5),(55.5*s,.33,59.5),(s*4,.33,62))
 access.add((s*4,.33,62))
 # Ground-level garden & forecourt loops
 chain('walk',(121*s,.27,-28),(121*s,.27,0),(121*s,.27,26))
 chain('walk',ground(x,160),ground(s*70,160),ground(s*82,160),ground(s*94,160),ground(s*121,160),ground(s*121,119))
 chain('walk',(156*s,.27,-28),(156*s,.27,-103),(156*s,.27,-178))
 for z in [-28,-103,-178]:
  row=[0,20,38,62,78,102,156] if z==-178 else ([0,42,62,102,121,156] if z==-28 else [0,38,62,102,156])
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
# Left-side Bus Terminal islands (Game X = +70, +82, +94): full walkway + Pedestrian Access inside Hangaround Area!
for x in (70,82,94):
 chain('crossing',ground(x,160),ground(x,172),(x,.39,184),(x,.39,228),(x,.39,268))
 access.add((x,.39,228))
chain('walk',ground(-94,160),ground(-90,194))
chain('walk',ground(-121,160),ground(-132,194))
# Gentle switchback stairs down to B1 (-11.13m) & B2 (-23.13m) metro platforms (all legs <= 23.1%)
for x in [-90,-132]:
 chain('walk',ground(x,194),ground(x,258))
 for z in [194,258]:
  chain('stairs',ground(x,z),(x+26,-5.48,z),(x+26,-6.18,z-4),(x,-11.13,z-4),(x,-11.13,z))
  chain('stairs',(x,-11.13,z),(x,-17.13,z-26),(x+3.5,-17.83,z-26),(x+3.5,-23.13,z-2),(x,-23.13,z-2))
  access.update([(x,-11.13,z),(x,-23.13,z-2)])
 chain('platform',(x,-23.13,192),(x,-23.13,256))
for z in [194,258]:chain('platform',(-132,-11.13,z),(-90,-11.13,z))

# ONLY place Pedestrian Access Location inside verified platform / concourse Hangaround Areas
# (plus the terrain-relative frontage access above). Never place orphan Access markers on dead ends!
for p in sorted(access):obj('Pedestrian Access Location',p)
def ident(i):return 'South' if i==0 else 'N'+str(i)
table('walking_nodes','ID,x,y,z',[(ident(i),*p) for p,i in nodes.items()])
table('walking_links','from,to,type',[(ident(i),ident(j),k) for i,j,k in links])

# Terrain-relative street-frontage Walking Area for WhaleBayCity and BlueWhalePavilionPark.
rectangle('Walking Area',-6,6,0,180,304,parent=-1)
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

# ---- 4. Native CS2 Landscaping: Symmetric Exterior Silhouette, Rich Contrasting Left vs Right ----
def patio(x,z,y,park=False):
 def put(n,dx,dz,a=0):obj(n,(x+dx,y,z+dz),a,park)
 put('TableCommercial01',0,0)
 put('ChairCommercial01',-1.23,0,90);put('ChairCommercial01',1.23,0,-90)
 put('Parasol01',0,-1.34)
def loungers(x,z,y,park=False):
 for s in (-1,1):obj('DeckChair01',(x+s*1.23,y,z),s*9,park)
 obj('Parasol01',(x,y,z-1.52),0,park)

# === BlueWhalePavilionPark (8x8): Fixed Pedestrian Loop + Symmetric Exterior / Left-Right Distinct Gardens ===
def pp(x,z):return (x,.08,z)
parkPath((0,0,32),pp(0,12.7),pp(0,9.2))
obj('Pedestrian Access Location',(0,0,31.5),180,True)
obj('Pedestrian Spawn Location',pp(0,9.2),0,True)
for s in (-1,1):
 parkPath(pp(0,12.7),pp(s*26,12.7),pp(s*22,4.65),pp(s*22,-9),
          pp(s*22,-22.7),pp(s*14,-22.7),pp(s*6.2,-22.7),pp(0,-22.7))
 parkPath(pp(s*26,12.7),pp(s*28,18.6))
 # Symmetric outer lighting, entrance flowerbeds, and corner anchor positions
 obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*3.8,.08,28.5),0,True)
 obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*3.8,.08,15.5),0,True)
 obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*27.5,.08,0),0,True)
 obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*16,.08,-28.5),0,True)
 obj('Flowerbed01' if s<0 else 'Flowerbed02',(s*3.6,.08,22.0),90,True)
 obj('Trashbin01' if s<0 else 'Trashbin02',(s*19.5,.08,11.0),0,True)
# Left side (x < 0): Oriental Bamboo, Cherry Blossom & Rockery Tea Garden
obj('CherryBlossom01',(-28.5,.08,28.0),35,True)
obj('CherryBlossom01',(-28.5,.08,8.5),115,True)
obj('Bamboo01',(-28.5,.08,-2.0),20,True)
obj('Bamboo01',(-28.5,.08,-16.0),140,True)
obj('Bamboo01',(-27.5,.08,-27.5),75,True)
obj('Bamboo01',(-19.0,.08,-28.5),210,True)
obj('SmallFountain01',(-26.2,.08,-14.8),0,True)
obj('Boulder01',(-27.5,.08,-21.2),45,True)
obj('Rock04',(-25.8,.08,-22.2),120,True)
obj('Rock01',(-27.0,.08,23.5),80,True)
obj('Kiosk01',(-25,.07,-9),90,True)
obj('GardenBench03',(-25.0,.07,4.65),90,True)
obj('GardenBench01',(-14.0,.07,-25.67),0,True)
obj('GardenBench03',(-6.2,.07,-25.7),0,True)
for x,z in [(-28,15),(-28,2),(-28,-11),(-11,-28),(-24,-28)]:
 obj('FlowerBushCity02',(x,.08,z),30,True)
 obj('GreenBushCity01',(x+1.3,.08,z-.8),90,True)
# Right side (x > 0): Modern Whale-Bay Sunlit Flower & Cafe Terrace
obj('BirchTree01',(28.5,.08,28.0),55,True)
obj('SycamoreMaple01',(28.5,.08,8.5),145,True)
obj('BirchTree01',(28.5,.08,-16.0),230,True)
obj('SycamoreMaple01',(27.5,.08,-27.5),15,True)
obj('AppleTree01',(19.0,.08,-28.5),95,True)
obj('SmallFountain02',(26.2,.08,-14.8),0,True)
obj('Kiosk03',(25,.07,-9),-90,True)
patio(25,4.65,.07,True);patio(14,-25.67,.07,True)
loungers(25,-23.77,.07,True);loungers(27.6,21.62,.07,True)
obj('GardenBench04',(6.2,.07,-25.7),0,True)
for x,z in [(28,15),(28,2),(28,-11),(11,-28),(24,-28)]:
 obj('Flowerbed02',(x,.08,z),90,True)
 obj('FlowerBushCity03',(x-1.2,.08,z+.8),45,True)

# === WhaleBayCity (50x76): Lush Symmetric Exterior + Contrasting Left/Right Interiors ===
for s in (-1,1):
 # Central arrival avenue flanking lounges, cafes, kiosks, maples, flowerbeds & park lamps
 for z in (207,232,257,282):
  if s>0:loungers(s*26,z,.14)
  else:patio(s*26,z,.14)
  obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*15.5,.14,z),0)
 obj('SmallFountain01' if s<0 else 'SmallFountain02',(s*26,.14,219.5),0)
 obj('SmallFountain01' if s<0 else 'SmallFountain02',(s*26,.14,269.5),0)
 obj('Kiosk01' if s<0 else 'Kiosk03',(s*26,.14,186),-90*s)
 obj('Trashbin01' if s<0 else 'Trashbin02',(s*16,.14,195),0)
 for x in [18,30]:patio(s*x,191,.14)
 for z in [-49,-84,-121,-156]:
  for x in (21,35):obj('Flowerbed02' if s>0 else 'Flowerbed01',(s*x,.41,z))
  obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*40,.14,z),0)
 for z in [-59,-85,-122,-150]:
  if s>0:
   loungers(s*147,z,.14)
   patio(s*45,z,.14)
  else:
   obj('GardenBench03',(s*147,.14,z),90)
   obj('Rock04',(s*149,.14,z+3),45)
   patio(s*45,z,.14)
 for z in [-94,-112]:obj('Kiosk01' if s<0 else 'Kiosk03',(s*81,.14,z),0 if z<-100 else 180)
 for x in (15,32,70,88,117,134):
  for z in [-35,-171]:
   obj('GardenBench03' if s<0 else 'GardenBench02',(s*x,.14,z),0 if z<-100 else 180)
  for z in [-33,-173]:
   if x in (32,88,134):obj('LightpolePark01' if s<0 else 'LightpolePark02',(s*x,.14,z),0)

# Four themed Moon Gardens with disjoint Grass/Pavement surfaces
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

# Front arrival maple avenue & flowerbeds
for s in (-1,1):
 for z in (191,210,229,248,267,286):
  obj('SycamoreMaple01',(s*35,.14,z),z*9%360)
  for k in (-1,1):
   obj('Flowerbed01',(s*35,.14,z+5*k),90)
   obj('FlowerBushCity02' if s<0 else 'FlowerBushCity03',(s*38,.14,z+4*k),s*k*50)
 for z in (202,224,245,272,291):
  obj('Flowerbed02',(s*18.9,.14,z),90)

# Outer side garden promenades (x in [+-176, +-188], z in [-164, -40]) — eliminating all barren side strips!
# Strictly >= 14m clear of x=+-156 and z=-28/-103/-178 pedestrian paths!
for side in (-1,1):
 for idx,z in enumerate((-42,-58,-74,-88,-118,-134,-150,-164)):
  if side<0:
   # East outer promenade: Bamboo, Cherry Blossom, Cypress & Rockery Zen Walk
   t=('Bamboo01','CherryBlossom01','Cypress01','SycamoreMaple01')[idx%4]
   obj(t,(side*178,.14,z),(idx*47)%360)
   obj('Bamboo01' if idx%2==0 else 'CherryBlossom01',(side*188,.14,z+4),(idx*63)%360)
   obj('LightpolePark01',(side*171,.14,z),0)
   obj('GardenBench03',(side*172,.14,z+6),90)
   if idx%2==0:
    obj('Boulder01',(side*183,.14,z-4),(idx*55)%360)
    obj('Rock04',(side*181,.14,z-2),30)
   obj('FlowerBushCity02',(side*174,.14,z-3),20)
   obj('GreenBushCity01',(side*184,.14,z+3),70)
   if idx in (1,5):obj('Trashbin01',(side*171,.14,z+8),0)
  else:
   # West outer promenade: Birch, Oak, Plane Tree & Modern Cafe Flower Walk (strictly >= 10m clear of Game X=+184 bus connector!)
   t=('BirchTree01','OakTree01','NA_LondonPlaneTree01','EU_ChestnutTree01')[idx%4]
   obj(t,(side*172,.14,z),(idx*53)%360)
   obj('BirchTree01' if idx%2==0 else 'AppleTree01',(side*195,.14,z+4),(idx*71)%360)
   obj('LightpolePark02',(side*175,.14,z),0)
   if idx%2==0:patio(side*170,z+6,.14)
   else:obj('GardenBench04',(side*170,.14,z+6),-90)
   obj('Flowerbed01' if idx%2==0 else 'Flowerbed02',(side*176,.14,z-4),90)
   obj('FlowerBushCity03',(side*173,.14,z-3),45)
   obj('FlowerBushCity01',(side*193,.14,z+3),110)
   if idx in (1,5):obj('Trashbin02',(side*175,.14,z+8),0)
 # Outer forecourt green strips outside the symmetric flanking cloisters (z=184..278, >= 16m south of z=168 bus feed!)
 for idx,z in enumerate((186,204,224,244,264,278)):
  t=('CherryBlossom01' if idx%2==0 else 'Bamboo01') if side<0 else ('BirchTree01' if idx%2==0 else 'OakTree01')
  obj(t,(side*188,.14,z),(idx*67)%360)
  obj('FlowerBushCity02' if side<0 else 'FlowerBushCity03',(side*184,.14,z+5),30)
  obj('LightpolePark01' if side<0 else 'LightpolePark02',(side*183,.14,z-5),0)

# Flower baskets synced with station.py (moved rear row from z=-171 to z=-157 to clear Y=165 cloister & L1/L2 road!)
for side in (-1,1):
 for x,z in [(side*165,-v) for v in (38,54,70,86,118,134,150,162)]+[(side*v,-19) for v in (74,96,138,154)]+[(side*v,-157) for v in (20,39,75,94,114,134,154)]:
  obj('FlowerBushCity02',(x,.98,z))
  obj('FlowerBushCity03',(x+1,.91,z+.35))
  obj('GreenBushCity01',(x-1,.91,z-.25))
  obj('Rock04',(x+1.8,.14,z-1.45),42)
  obj('Rock01',(x-1.65,.14,z+1.6),114)

# East Metro Garden (x in [-156..-66], z in [178..286]): four distinct gates + lush framing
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
 obj('LightpolePark01',(x+12*s,.15,z+v*14),0)
 obj('GardenBench01',(x+12*s,.15,z-v*12),90*s)

# West Bus/Parking Forecourt framing accents (strictly clear of bus lanes x=60..104 & parking stalls)
for z in (186,214,242,270):
 obj('LightpolePark03',(56,.14,z),0)
 obj('FlowerBushCity03',(56,.14,z+5),25)
 obj('LightpolePark03',(159,.14,z),0)
 obj('Flowerbed01',(159,.14,z+6),90)

# Share one RenderPrefab per upstream FBX. Keep the original shell at index 0.
meshes=bay['m_Meshes']['$rcontent']
del meshes[1:]
for tag,x,y,z,angle in placements():
 m=copy.deepcopy(meshes[0]);m['m_Mesh']='CID:'+asset_id('WhaleBayCity'+tag+' Mesh.Prefab')
 m['m_Position']=vec((x,y,z))
 m['m_Rotation']['value'].update(y=round(math.sin(math.radians(angle/2)),8),w=round(math.cos(math.radians(angle/2)),8))
 meshes.append(m)

write(bf,bay);write(pf,park)
print(len(nodes),'nodes',len(links),'links',len(objs),'station objects',len(pObjs),'pavilion objects',len(areas),'station areas')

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
