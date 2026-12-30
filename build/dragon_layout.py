"""Populate DroolingDragonStatue (10x10) pedestrian lanes, walking area, 0-DLC plaza props & source/DragonData.cs
without modifying WhaleBayCity (v0.6.2) or BlueWhalePavilionPark."""
from pathlib import Path
import json, math, re, copy

root = Path(__file__).resolve().parents[1]
native = root / "Native"
guids = json.loads((root / "Network/vanilla.json").read_text(encoding="utf8"))

TREES = {
    "CherryBlossom01", "Bamboo01", "Cypress01", "BirchTree01", "SycamoreMaple01",
    "AppleTree01", "OakTree01", "NA_LondonPlaneTree01", "EU_ChestnutTree01", "StonePine01",
}

def read_prefab(name):
    f = next(f for f in (native / name).glob(name + "_*.Prefab") if " Mesh" not in f.name)
    j = json.loads(f.read_text(encoding="utf8").replace("$fstrref:", ""))
    assert j["name"] == name
    return f, j, {c["name"]: c for c in j["components"]["$rcontent"]}

def write_odin(f, j):
    types, seen, ids = {}, {}, []
    def visit(x, scan):
        if isinstance(x, list):
            for t in x: visit(t, scan)
        elif isinstance(x, dict):
            if "$type" in x:
                v = x["$type"]
                n = int(str(v).split("|")[0])
                if scan:
                    if isinstance(v, str): types[n] = v.split("|")[1]
                else:
                    key = types[n]
                    if key in seen: x["$type"] = seen[key]
                    else:
                        seen[key] = len(seen)
                        x["$type"] = f"{seen[key]}|{key}"
                    if "$id" in x:
                        x["$id"] = len(ids)
                        ids.append(1)
                    if "$rlength" in x:
                        x["$rlength"] = len(x["$rcontent"])
            for t in x.values(): visit(t, scan)
    visit(j, True); visit(j, False)
    s = json.dumps(j, ensure_ascii=False, indent=4)
    f.write_text(re.sub(r'"((?:UnityGUID|CID):[0-9a-f]{32})"', r'$fstrref:"\1"', s) + "\n", encoding="utf8", newline="\n")

_, park, P = read_prefab("BlueWhalePavilionPark")
df, dragon, D = read_prefab("DroolingDragonStatue")
dragon.update(m_LotWidth=10, m_LotDepth=10, m_AccessType=0)

lane_proto = copy.deepcopy(P["ObjectSubLanes"]["m_SubLanes"]["$rcontent"][0])
obj_proto  = copy.deepcopy(P["ObjectSubObjects"]["m_SubObjects"]["$rcontent"][0])
area_comp  = copy.deepcopy(P["ObjectSubAreas"])

dLanes = D["ObjectSubLanes"]["m_SubLanes"]["$rcontent"]
dObjs  = D["ObjectSubObjects"]["m_SubObjects"]["$rcontent"]
dLanes.clear(); dObjs.clear()

dNodes = {}
def xyz(p): return dict(zip("xyz", p))

def dragonPath(*points):
    for a, b in zip(points, points[1:]):
        l = copy.deepcopy(lane_proto)
        l["m_LanePrefab"] = "UnityGUID:" + guids["Invisible Pedestrian Lane 2"]
        l["m_NodeIndex"].update(x=dNodes.setdefault(a, len(dNodes)), y=dNodes.setdefault(b, len(dNodes)))
        l["m_ParentMesh"].update(x=-1, y=-1)
        for k, t in enumerate("abcd"):
            l["m_BezierCurve"][t].update(xyz([round((u*(3-k) + v*k)/3, 6) for u, v in zip(a, b)]))
        dLanes.append(l)

def addObj(name, point, yaw=0):
    o = copy.deepcopy(obj_proto)
    o["m_Object"] = "UnityGUID:" + guids[name]
    o["m_Position"].update(xyz(point))
    o["m_ParentMesh"] = -1 if name == "Pedestrian Access Location" and point[1] == 0 else 0
    o["m_PreserveAge"] = name in TREES
    o["m_Age"] = 0.45 if name in TREES else 0
    v = o["m_Rotation"]["value"]
    v.update(x=0, y=round(math.sin(math.radians(yaw/2)), 8), z=0, w=round(math.cos(math.radians(yaw/2)), 8))
    dObjs.append(o)

def patio(x, z, y):
    addObj("TableCommercial01", (x, y, z), 0)
    addObj("ChairCommercial01", (x - 1.23, y, z), 90)
    addObj("ChairCommercial01", (x + 1.23, y, z), -90)
    addObj("Parasol01", (x, y, z - 1.34), 0)

def loungers(x, z, y):
    for s in (-1, 1):
        addObj("DeckChair01", (x + s*1.23, y, z), s*9)
    addObj("Parasol01", (x, y, z - 1.52), 0)

# Street-frontage Walking Area (X in [-4.2, +4.2], Z in [17.5, 40.0], terrain-relative parent=-1)
dstrip = area_comp["m_SubAreas"]["$rcontent"][0]
dstrip["m_AreaPrefab"] = "UnityGUID:" + guids["Walking Area"]
dstrip["m_ParentMeshes"]["$pcontent"] = [-1, -1, -1, -1]
for q, (x, z) in zip(dstrip["m_NodePositions"]["$rcontent"], [(-4.2, 40), (-4.2, 17.5), (4.2, 17.5), (4.2, 40)]):
    q.update(x=x, y=0.0, z=z)
dcomps = dragon["components"]["$rcontent"]
dcomps[:] = [c for c in dcomps if c["name"] != "ObjectSubAreas"] + [area_comp]

# 360-degree encircling promenade around the r=17m statue pedestal!
def dp(x, z): return (x, 0.11, z)
dragonPath((0, 0, 40), dp(0, 21.5), dp(0, 18.0))
addObj("Pedestrian Access Location", (0, 0, 39.5), 180)
addObj("Pedestrian Spawn Location", dp(0, 18.0), 0)
for s in (-1, 1):
    dragonPath(dp(0, 21.5), dp(s*15.2, 15.2), dp(s*21.5, 0), dp(s*15.2, -15.2), dp(0, -21.5))
    dragonPath(dp(s*21.5, 0), dp(s*31.0, 0))
    dragonPath(dp(s*15.2, 15.2), dp(s*28.5, 24.0))
    addObj("LightpolePark01" if s < 0 else "LightpolePark02", (s*5.5, 0.11, 35.0), 0)
    addObj("LightpolePark01" if s < 0 else "LightpolePark02", (s*5.5, 0.11, 24.0), 0)
    addObj("LightpolePark01" if s < 0 else "LightpolePark02", (s*27.5, 0.11, 14.0), 0)
    addObj("LightpolePark01" if s < 0 else "LightpolePark02", (s*27.5, 0.11, -14.0), 0)
    addObj("LightpolePark01" if s < 0 else "LightpolePark02", (s*14.0, 0.11, -27.5), 0)
    addObj("Flowerbed01" if s < 0 else "Flowerbed02", (s*5.8, 0.11, 29.5), 90)
    addObj("Trashbin01" if s < 0 else "Trashbin02", (s*23.5, 0.11, 9.0), 0)

# Left (X < 0): Oriental Winter Sakura, Bamboo & Rockery Courtyard
addObj("CherryBlossom01", (-34.5, 0.09, 34.0), 35)
addObj("CherryBlossom01", (-35.0, 0.09, 12.0), 115)
addObj("Cypress01",       (-35.0, 0.09, -12.0), 40)
addObj("Bamboo01",        (-34.0, 0.09, -33.5), 75)
addObj("Bamboo01",        (-22.0, 0.09, -35.0), 190)
addObj("CherryBlossom01", (-10.0, 0.09, -35.0), 130)
addObj("SmallFountain01", (-31.0, 0.09, -18.0), 0)
addObj("Boulder01",       (-33.5, 0.09, -26.5), 45)
addObj("Rock04",          (-31.0, 0.09, -28.0), 120)
addObj("Rock01",          (-32.5, 0.09, 28.5), 80)
addObj("Kiosk01",         (-31.0, 0.09, -8.0), 90)
addObj("GardenBench03",   (-28.5, 0.09, 6.5), 90)
addObj("GardenBench01",   (-18.0, 0.09, -29.5), 0)
addObj("GardenBench03",   (-8.0, 0.09, -29.5), 0)
for x, z in [(-35, 21), (-35, 4), (-35, -20), (-15, -35), (-28, -35)]:
    addObj("FlowerBushCity02", (x, 0.09, z), 30)
    addObj("GreenBushCity01",  (x + 1.4, 0.09, z - 0.8), 90)

# Right (X > 0): Sunlit Holiday Cafe & Birch Terrace
addObj("BirchTree01",     (34.5, 0.09, 34.0), 55)
addObj("SycamoreMaple01", (35.0, 0.09, 12.0), 145)
addObj("BirchTree01",     (35.0, 0.09, -12.0), 230)
addObj("SycamoreMaple01", (34.0, 0.09, -33.5), 15)
addObj("AppleTree01",     (22.0, 0.09, -35.0), 95)
addObj("BirchTree01",     (10.0, 0.09, -35.0), 210)
addObj("SmallFountain02", (31.0, 0.09, -18.0), 0)
addObj("Kiosk03",         (31.0, 0.09, -8.0), -90)
patio(29.5, 6.5, 0.09); patio(18.0, -29.5, 0.09)
loungers(30.0, -26.5, 0.09); loungers(31.0, 26.5, 0.09)
addObj("GardenBench04",   (8.0, 0.09, -29.5), 0)
for x, z in [(35, 21), (35, 4), (35, -20), (15, -35), (28, -35)]:
    addObj("Flowerbed02",      (x, 0.09, z), 90)
    addObj("FlowerBushCity03", (x - 1.4, 0.09, z + 0.8), 45)

write_odin(df, dragon)

# Emit standalone partial source/DragonData.cs so source/StationData.cs stays untouched!
lookup = {"UnityGUID:" + v: k for k, v in guids.items()}
def vec_cs(p): return "new float3(" + ",".join(str(p[k]) + "f" for k in "xyz") + ")"
cs = [
    "// Generated by build/dragon_layout.py. Local coordinates are in metres.",
    "using Unity.Mathematics;",
    "using Game.Prefabs;",
    "namespace Dafeiyu.Pavilion",
    "{",
    "    public sealed partial class PavilionSystem",
    "    {",
    f"        private const int DragonCount = {len(dLanes)};",
    "        private ObjectSubLaneInfo[] DragonPaths() => new ObjectSubLaneInfo[] {",
]
for l in dLanes:
    ni, b = l["m_NodeIndex"], l["m_BezierCurve"]
    cs.append(f'            Line({ni["x"]},{ni["y"]},{vec_cs(b["a"])},{vec_cs(b["d"])}),')
cs.append("        };")
cs.append("        private void DragonDetails()\n        {")
for o in dObjs:
    q = o["m_Rotation"]["value"]
    yaw = round(2 * math.degrees(math.atan2(q["y"], q["w"])), 4)
    cs.append(f'            Place("{lookup[o["m_Object"]]}", {vec_cs(o["m_Position"])}, {yaw}f, {o["m_Age"]}f);')
cs.append("        }")
cs.append("        private void DragonFront()\n        {")
cs.append('            Area("Walking Area", ' + ", ".join(vec_cs(p) for p in dstrip["m_NodePositions"]["$rcontent"]) + ");")
cs.append("        }")
cs.extend(["    }", "}"])
(root / "source/DragonData.cs").write_text("\n".join(cs) + "\n", encoding="utf8", newline="\n")
print(f"DroolingDragonStatue layout updated: {len(dLanes)} lanes, {len(dObjs)} objects")
