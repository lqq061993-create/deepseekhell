"""Offline checks for the original FBX, PNG, lot layout, and installer files. Python 3.9+."""
import math, struct, re, sys, zlib, hashlib
from pathlib import Path
from array import array

ROOT = Path(__file__).resolve().parents[1]
ASSETS = [
    ("BlueWhalePavilionPark",   (40000,  12000,  500),  ((-3200, 3200), (0, 4000), (-3200, 3200)), True),
    ("BlueWhalePavilionParkHD", (60000,  18000,  500),  ((-3200, 3200), (0, 4000), (-3200, 3200)), False),
    ("WhaleBayCity",            (480000, 75000,  25000),((-20000, 20000), (0, 15446), (-30400, 30400)), True),
    ("WhaleBayCityHD",          (1250000, 480000, 75000),((-20000, 20000), (0, 15446), (-30400, 30400)), False),
    ("DroolingDragonStatue",    (65000,  18000,  3000), ((-4000, 4000), (0, 4600), (-4000, 4000)), True),
    ("DroolingDragonStatueHD",  (155000, 40000,  5500), ((-4000, 4000), (0, 4600), (-4000, 4000)), False),
]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def parse_fbx(path):
    data = path.read_bytes()
    require(data.startswith(b"Kaydara FBX Binary  \0\x1a\0"), "FBX magic")
    def unpack(fmt, at):
        return struct.unpack_from("<" + fmt, data, at)
    require(unpack("I", 23)[0] == 7400, "Expected FBX 7.4")
    def read_node(pos):
        end, count, size, length = unpack("IIIB", pos)
        pos += 13
        name = data[pos:pos + length].decode()
        pos += length
        stop = pos + size
        props, children = [], []
        for _ in range(count):
            t = chr(data[pos])
            pos += 1
            if t in "dfbilc":
                n, enc, amount = unpack("III", pos)
                pos += 12
                a = data[pos:pos+amount]
                a = zlib.decompress(a) if enc == 1 else a
                vals = array({"l":"q", "b":"B", "c":"B"}.get(t, t))
                vals.frombytes(a)
                if sys.byteorder == "big": vals.byteswap()
                require(len(vals) == n, "FBX array length")
                pos += amount
                props.append(vals)
            elif t in "SR":
                size, = unpack("I", pos)
                props.append(data[pos+4:pos+4+size])
                pos += size+4
            else:
                fmt = {"Y":"h", "C":"B", "I":"i", "F":"f", "D":"d", "L":"q"}[t]
                props.append(unpack(fmt, pos)[0])
                pos += struct.calcsize("<"+fmt)
        require(pos == stop, "Bad FBX property size")
        while pos < end-13:
            child, pos = read_node(pos)
            children.append(child)
        require(end > stop - 1 and end <= len(data), "Bad FBX block")
        return (name, props, children), end
    top=[]; pos=27
    while unpack("I",pos)[0]:
        item,pos=read_node(pos)
        top.append(item)
    return ("ROOT",[],top)

def many(node,k):
    return [c for c in node[2] if c[0]==k]
def one(node,k):
    result=many(node,k)
    require(len(result)==1,"Expected one "+k)
    return result[0]
def properties(node):
    return {p[1][0]:p[1][4:] for p in many(one(node,"Properties70"),"P")}

def mesh(name,suffix,budget,bounds):
    key=name+suffix
    top=parse_fbx(ROOT/"Art"/name/(key+".fbx"))
    props=properties(one(top,"GlobalSettings"))
    require(props[b"UnitScaleFactor"]==[1.0] and props[b"UpAxis"]==[1], "Y up, centimetres required")
    objects=one(top,"Objects")
    for kind, expected in [("Geometry", key), ("Model",key), ("Material",name)]:
        item=one(objects,kind)
        require(item[1][1].split(b"\0")[0].decode()==expected,kind+" name")
    model=properties(one(objects,"Model"))
    for k,default in ((b"Lcl Scaling",[1]*3),(b"Lcl Translation",[0]*3),(b"Lcl Rotation",[0]*3)):
        require(all(abs(x-y)<1e-5 for x,y in zip(model.get(k,default),default)),"non-baked "+str(k))
    geom=one(objects,"Geometry")
    vertices=one(geom,"Vertices")[1][0]
    faces=one(geom,"PolygonVertexIndex")[1][0]
    uv=one(geom,"LayerElementUV")
    points=one(uv,"UV")[1][0]
    indices=one(uv,"UVIndex")[1][0]
    require(len(indices)==len(faces) and all(math.isfinite(x) and 0<=x<=1 for x in points),"bad UV")
    require(min(indices)>=0 and max(indices)<len(points)//2, "UV bounds")
    require(all(math.isfinite(x) for x in vertices), "nonfinite vertex")
    if name in ("WhaleBayCity", "WhaleBayCityHD"):
        height = 15445.98 if suffix == "_LOD2" else 15445.99
        bounds = (bounds[0], (0, height), bounds[2])
    for axis, (low, high) in enumerate(bounds):
        require(abs(min(vertices[axis::3])-low)<.05 and abs(max(vertices[axis::3])-high)<.05, "raw FBX cm bounds "+name+suffix)
    require(len(faces)%3==0 and len(faces)//3<=budget and len(faces)>0, "mesh budget")
    for j in range(0,len(faces),3):
        a,b,c=faces[j:j+3]
        require(a>=0 and b>=0 and c<0 and max(a,b,~c)<len(vertices)//3,"not a triangle")
        p,q,r=(vertices[3*t:3*t+3] for t in (a,b,~c))
        u=[q[i]-p[i] for i in range(3)];v=[r[i]-p[i] for i in range(3)]
        require(max(abs(u[i]*v[i-1]-v[i]*u[i-1]) for i in range(3))>1e-10,"zero-area triangle")
        (a,b),(c,d),(e,f)=[points[2*t:2*t+2] for t in indices[j:j+3]]
        require(abs((c-a)*(f-b)-(d-b)*(e-a))>1e-12,"zero-area UV")
    print(key,len(faces)//3,"triangles, geometry and UV OK")
    return len(faces)//3

def png(path,side):
    blob=path.read_bytes()
    require(blob[:8]==b"\x89PNG\r\n\x1a\n","not PNG")
    require(struct.unpack_from(">IIBB",blob,16)==(side,side,8,6),"PNG resolution or RGBA mismatch")
    offset=8
    while offset<len(blob):
        n=struct.unpack_from(">I",blob,offset)[0]
        require(zlib.crc32(blob[offset+4:offset+n+8]) == struct.unpack_from(">I",blob,offset+n+8)[0], "PNG CRC")
        offset+=12+n
    require(offset==len(blob) and blob[-8:-4]==b"IEND","truncated PNG")

def check():
    for name, budgets, bounds, has_tex in ASSETS:
        art = ROOT / "Art" / name
        expected_files = 18 if has_tex else 3
        require(len(list(art.iterdir()))==expected_files, f"Unexpected files in art directory {name} ({len(list(art.iterdir()))} vs {expected_files})")
        near=mesh(name,"",budgets[0],bounds); mid=mesh(name,"_LOD1",budgets[1],bounds); far=mesh(name,"_LOD2",budgets[2],bounds)
        require(near>mid>far,"LOD order "+name)
        if has_tex:
            for suffix in ["BaseColor","ControlMask","MaskMap","Emissive","Normal"]:
                for lod,size in [("",2048),("_LOD1",512),("_LOD2",512)]:
                    png(art/(name+lod+"_"+suffix+".png"),size)
        png(ROOT/"Menu"/(name+"_Icon.png"),512)
    print("45 shared textures + 6 x icon 512 RGBA + 18 FBXs OK")
    src=(ROOT/"source/Mod.cs").read_text(encoding="utf8")
    for token in ['pavilion.LotW = 8','bay.LotW = 50','bay.LotD = 76','dragon.LotW = 10','dragon.LotD = 10','bay.Lanes = BayPaths.Links.Length / 2','GameMode.Editor','AssetDatabase.user','p.asset.Save(force:true)','registry.TryGetEntity','attraction.m_Attractiveness=75','attraction.m_Attractiveness=120','service.m_Upkeep=40000','price.m_ConstructionCost=800000','price.m_ConstructionCost=1200000']:
        require(token in src,token)
    source=(ROOT/'source/StationData.cs').read_text(encoding='utf8').split('PavilionPaths()')[1].split('};')[0]
    points={}
    edges=[]
    for line in source.splitlines():
        if 'Line(' not in line:continue
        a,b=map(int,re.search(r'Line\((\d+),(\d+),',line).groups())
        edges.append((a,b))
        for k,p in zip((a,b),re.findall(r'new float3\(([-.\d]+)f,([-.\d]+)f,([-.\d]+)f\)',line)):
            pt=tuple(map(float,p))
            require(points.setdefault(k,pt)==pt,'park joint')
    require(len(edges)==18 and points[0]==(0,0,32) and points[2][2]==9.2,'entry/door')
    for a,b in edges:
        for i in range(101):
            x,_,z=[(p*(100-i)+q*i)/100 for p,q in zip(points[a],points[b])]
            require(abs(x)<=32 and -32<=z<=32,"route outside lot")
            require(abs(x)<=3.2 or abs(x)>=26 or z<14.45,"pool envelope crossed")
    print("18 park paths connect to the lot edge without crossing pool envelopes (plan only)")
    rows=(ROOT/"payload.sha256").read_text().splitlines()
    require(len(rows)==74,"wrong payload count")
    for row in rows:
        sha, sub=row.split("  ")
        require(hashlib.sha256((ROOT/sub).read_bytes()).hexdigest()==sha, "hash mismatch "+sub)
    print("payload verified; no game runtime simulated")
if __name__=="__main__":check()
